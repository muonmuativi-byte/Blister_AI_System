"""Mock-camera unit tests only: never acquire hardware or create real tracking evidence."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np
from vision.capture_sequence import main, record, select_camera
from vision.tracking_offline import load_sequence


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)/'capture'
        self.cal = dict(setup_id='MOCK_SETUP', calibration_id='MOCK_CAL', image_size_px=[1280, 960], source='REAL', lens=None)
        self.sdk = SimpleNamespace(GrabStrategy_OneByOne=1, TimeoutHandling_ThrowException=2)
        self.image = np.zeros((960, 1280), dtype=np.uint8)
        self.camera = Mock()
        for key, value in dict(Width=1280, Height=960, OffsetX=0, OffsetY=0, PixelFormat='Mono8',
                               AcquisitionMode='Continuous', TriggerSelector='FrameStart', TriggerMode='Off',
                               ExposureTimeAbs=5000, GainRaw=0, GevTimestampTickFrequency=125000000).items():
            getattr(self.camera, key).GetValue.return_value = value
        self.camera.IsGrabbing.return_value = False
        self.grabs = []

    def setup_frames(self, total=40, *, ticks=None, blocks=None, shape=None, failure=None):
        self.camera.IsGrabbing.side_effect = [True]*total + [False, False]
        for i in range(total):
            grab = Mock()
            grab.GrabSucceeded.return_value = True
            grab.GetTimeStamp.return_value = (1000000000+i*1250000) if ticks is None else ticks[i]
            grab.GetBlockID.return_value = i+1 if blocks is None else blocks[i]
            grab.Array = self.image if shape is None else np.zeros(shape, dtype=np.uint8)
            self.grabs.append(grab)
        self.camera.RetrieveResult.side_effect = self.grabs if failure is None else failure

    def run_record(self, ready=lambda message: None):
        return record(self.camera, self.sdk, count=40, out=self.out, calibration=self.cal,
                      calibration_sha256='MOCK', serial='MOCK', ready=ready)

    def test_original_bmps_and_hardware_clock_manifest_replay_compatible(self):
        self.setup_frames()
        self.assertEqual(self.run_record(), 0)
        data = load_sequence(self.out/'sequence.json', 'MOCK_SETUP', 'MOCK_CAL')
        self.assertEqual(len(list(self.out.glob('*.bmp'))), 40)
        self.assertEqual(data['frames'][1]['timestamp_s'], .01)
        self.assertEqual(data['frames'][1]['raw_camera_ticks'], 1001250000)
        self.assertGreater(data['frames'][0]['host_acquisition_monotonic_ns'], 0)
        self.assertEqual(data['time_source'], 'CAPTURE_TIME')
        self.assertFalse(data['machine_ready'])
        self.assertEqual(data['block_continuity'], 'CONSECUTIVE')
        self.assertTrue((self.out/'timestamps.csv').is_file())
        for g in self.grabs:
            g.Release.assert_called_once()
        self.camera.Close.assert_called_once()

    def test_ctrl_c_preserves_partial_without_success_manifest_and_closes(self):
        self.setup_frames(total=2)
        self.camera.RetrieveResult.side_effect = [self.grabs[0], KeyboardInterrupt()]
        self.camera.IsGrabbing.side_effect = None
        self.camera.IsGrabbing.return_value = True  # Interrupt does not stop SDK acquisition itself.
        self.assertEqual(self.run_record(), 130)
        self.assertFalse((self.out/'sequence.json').exists())
        data = json.loads((self.out/'capture-incomplete.json').read_text())
        self.assertEqual(data['recorded_frames'], 1)
        self.assertEqual(data['error'], 'OPERATOR_CANCELLED')
        self.camera.StopGrabbing.assert_called_once()
        self.camera.Close.assert_called_once()

    def test_missing_timestamp_and_block_gap_stop_fail_closed(self):
        for index, (ticks, blocks) in enumerate([([0, 1], [1, 2]), ([100, 100], [1, 2]), ([100, 200], [1, 3])]):
            with self.subTest(ticks=ticks, blocks=blocks):
                self.out = Path(self.tmp.name)/str(index)
                self.grabs = []
                self.setup_frames(total=2, ticks=ticks, blocks=blocks)
                self.assertEqual(self.run_record(), 1)
                self.assertFalse((self.out/'sequence.json').exists())
                self.assertIn('INCOMPLETE', (self.out/'capture-incomplete.json').read_text())

    def test_wrong_size_and_missing_tick_frequency_do_not_start_acquisition(self):
        self.camera.Width.GetValue.return_value = 640
        self.assertEqual(self.run_record(), 1)
        self.camera.StartGrabbingMax.assert_not_called()
        self.camera.Close.assert_called_once()
        self.out = Path(self.tmp.name)/'missing-clock'
        self.camera.Width.GetValue.return_value = 1280
        self.camera.GevTimestampTickFrequency.GetValue.side_effect = RuntimeError('unavailable')
        self.assertEqual(self.run_record(), 1)
        self.camera.StartGrabbingMax.assert_not_called()

    def test_open_error_and_timeout_close_camera_without_success(self):
        self.camera.Open.side_effect = RuntimeError('camera busy')
        self.assertEqual(self.run_record(), 1)
        self.camera.StartGrabbingMax.assert_not_called()
        self.camera.Close.assert_called_once()
        self.out = Path(self.tmp.name)/'timeout'
        self.camera.Open.side_effect = None
        self.setup_frames(total=1, failure=RuntimeError('timeout'))
        self.camera.IsGrabbing.side_effect = None
        self.camera.IsGrabbing.return_value = True
        self.assertEqual(self.run_record(), 1)
        self.camera.StopGrabbing.assert_called_once()
        self.assertFalse((self.out/'sequence.json').exists())

    def test_invalid_frame_releases_grab_and_no_overwrite(self):
        self.setup_frames(total=1, shape=(480, 640))
        self.assertEqual(self.run_record(), 1)
        self.grabs[0].Release.assert_called_once()
        with self.assertRaises(FileExistsError):
            self.run_record()

    def test_busy_camera_rejected_before_create_open_and_no_default_reconfigure(self):
        sdk = Mock()
        factory = sdk.TlFactory.GetInstance.return_value
        info = Mock(); info.GetSerialNumber.return_value = '123'
        factory.EnumerateDevices.return_value = [info]
        factory.IsDeviceAccessible.return_value = False
        with self.assertRaisesRegex(RuntimeError, 'Camera dang bi chiem'):
            select_camera(sdk, '123')
        factory.CreateDevice.assert_not_called()
        factory.IsDeviceAccessible.return_value = True
        cam = select_camera(sdk, '123')
        cam.Open.assert_not_called()
        cam.RegisterConfiguration.assert_called_once_with(None, sdk.RegistrationMode_ReplaceAll, sdk.Cleanup_None)
        with self.assertRaises(ValueError):
            select_camera(sdk, 'wrong')

    def test_help_and_cancel_never_import_sdk_or_access_camera(self):
        with patch.dict('sys.modules', {'pypylon': None}), self.assertRaises(SystemExit) as exc:
            main(['--help'])
        self.assertEqual(exc.exception.code, 0)
        with patch('vision.capture_sequence.c.load_model', return_value=self.cal), \
                patch('builtins.input', side_effect=['MOCK', 'NO']), patch.dict('sys.modules', {'pypylon': None}):
            self.assertEqual(main(['--calibration', 'unused', '--setup-id', 'MOCK_SETUP',
                                   '--output-root', str(self.out)]), 130)


if __name__ == '__main__':
    unittest.main()
