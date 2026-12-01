"""Synthetic/mocked adapter tests; these never open Basler or prove hardware validity."""
from dataclasses import replace
import csv
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np
from vision.calibration import core as c
from vision.standalone import run_headless_basler_live, single_owner
from vision.standalone_session import SessionConfig, VisionSession, live_frames, verified_manifest


class StandaloneTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        grid = c.grid(15, 9, cell_width_mm=6, cell_height_mm=7)
        self.cal = c.fit_plane(grid*10+[200, 200], grid, (1280, 960), "REAL", "MOCK", "MOCK", None)
        c.write_json(self.root/"plane.json", self.cal)
        (self.root/"best.pt").write_bytes(b"MOCK MODEL - NOT REAL YOLO")
        frames = []
        for i in range(3):
            frame = np.full((960, 1280, 3), i, np.uint8)
            path = self.root/f"{i}.bmp"
            path.write_bytes(c.cv2.imencode('.bmp', frame)[1].tobytes())
            frames.append(dict(frame_id=str(i), frame_index=i, path=path.name, timestamp_s=i*.01,
                               raw_camera_ticks=1000000+i*10000, camera_block_id=i+1, sha256=c.digest(path)))
        self.manifest = dict(source="REAL_BASLER_ACQUISITION", capture_status="COMPLETE", error=None,
                             setup_id="MOCK", calibration_id=self.cal["calibration_id"],
                             image_size_px=[1280, 960], setup_operator_confirmed=True,
                             sequence_operator_confirmed=True, timestamp_unit="seconds", time_source="CAPTURE_TIME",
                             clock_id="MOCK CLOCK", time_description="MOCK camera only; not physical evidence",
                             tick_frequency_hz=1000000, camera_serial="MOCK",
                             camera_settings={"Width": 1280, "Height": 960},
                             calibration_sha256=c.digest(self.root/"plane.json"), frames=frames)
        self.save_manifest()
        with (self.root/"timestamps.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=frames[0].keys())
            writer.writeheader(); writer.writerows(frames)
        self.config = SessionConfig("REPLAY REAL", str(self.root/"sequence.json"), str(self.root/"best.pt"),
                                    str(self.root/"plane.json"), "MOCK", str(self.root/"out"), "MOCK", False)
        self.camera = Mock()
        self.camera.Width.GetValue.return_value = 1280
        self.camera.Height.GetValue.return_value = 960
        self.camera.GevTimestampTickFrequency.GetValue.return_value = 1000000
        self.camera.IsGrabbing.return_value = True
        self.sdk = SimpleNamespace(GrabStrategy_LatestImageOnly=1, TimeoutHandling_ThrowException=2,
                                   TimeoutException=type('MockSDKTimeout', (RuntimeError,), {}))

    def save_manifest(self):
        (self.root/"sequence.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def test_headless_launcher_stop_file_requests_graceful_session_stop(self):
        stop_path = self.root/'launcher.stop'; stop_path.write_text('session', encoding='utf-8')
        runtime = SimpleNamespace(close=Mock())

        class FakeSession:
            def __init__(self, snapshot_sink=None):
                self.busy=True; self.thread=None; self.stop_calls=0
            def start(self, config): self.config=config
            def status(self):
                return {'state':'STOPPED' if not self.busy else 'STARTING',
                        'message':'mock startup'}
            def stop(self): self.stop_calls += 1; self.busy=False

        fake = FakeSession()
        with patch('vision.standalone.VisionSession', return_value=fake), \
             patch('vision.canonical_runtime.CanonicalRuntime', return_value=runtime), \
             patch('vision.standalone.single_owner', single_owner):
            # Use a real isolated owner lock; no camera/model/PLC adapter is called.
            with patch('vision.standalone.RUNTIME', self.root/'headless-runtime'):
                self.assertEqual(run_headless_basler_live(stop_request_path=stop_path), 0)
        self.assertGreaterEqual(fake.stop_calls, 1)
        runtime.close.assert_called_once()

    def test_injected_arrival_clock_preserves_camera_ticks(self):
        self.camera.RetrieveResult.return_value = self.grab(12345,1)
        config = replace(self.config, live_confirmed=True)
        stream = live_frames(config,self.manifest,threading.Event(),'MOCK',sdk=self.sdk,
            camera_factory=lambda sdk,serial:self.camera,host_clock_ns=lambda:987654321)
        item, _ = next(stream)
        self.assertEqual(item['host_acquisition_monotonic_ns'],987654321)
        self.assertEqual(item['raw_camera_ticks'],12345)
        self.assertIsNone(item['host_clock_id'])
        self.assertEqual(item['host_clock_name'], 'CALLER_SUPPLIED')
        stream.close()
        self.camera.Close.assert_called_once()

    def fake_model(self, path):
        def predict(**kwargs):
            frame = kwargs["source"]
            x = 500+float(frame[0, 0, 0])*10
            xyxy = np.array([x, 400, x+100, 500])
            box = SimpleNamespace(cls=[0], conf=[.9], xyxy=[SimpleNamespace(cpu=lambda: SimpleNamespace(numpy=lambda: xyxy))])
            return [SimpleNamespace(orig_img=frame, orig_shape=(960, 1280), names={0: "Blister"}, boxes=[box])]
        return SimpleNamespace(names={0: "Blister"}, task="detect", predict=predict)

    def finish(self, session):
        session.thread.join(15)
        self.assertFalse(session.busy)
        return session.status()

    def grab(self, ticks=100, block=1):
        grab = Mock()
        grab.GrabSucceeded.return_value = True
        grab.GetTimeStamp.return_value = ticks
        grab.GetBlockID.return_value = block
        grab.Array = np.zeros((960, 1280), np.uint8)
        return grab

    def live(self, stop=None, confirmed=True):
        return live_frames(replace(self.config, source="BASLER LIVE", live_confirmed=confirmed), self.manifest,
                           stop or threading.Event(), "MOCK", sdk=self.sdk,
                           camera_factory=lambda sdk, serial: self.camera)

    def test_replay_uses_same_mapping_tracking_guards_and_bounded_latest_slot(self):
        session = VisionSession(model_factory=self.fake_model)
        with patch.dict('sys.modules', {'pypylon': None}), patch('socket.socket.connect', side_effect=AssertionError("No network")):
            session.start(self.config)
            status = self.finish(session)
        self.assertEqual(status["state"], "COMPLETED", status)
        frames = [json.loads(line) for line in (Path(status["output"])/"frames.jsonl").read_text().splitlines()]
        self.assertEqual(len(frames), 3)
        self.assertEqual([s["timestamp_s"] for s in frames], [0, .01, .02])
        for snap in frames:
            self.assertEqual(snap['active_tracks'][0]['track_id'], 'T00001')
            self.assertFalse(snap['machine_ready'])
            self.assertFalse(snap['calibration_valid'])
            self.assertEqual(snap['quality_status'], 'NOT_EVALUATED')
        self.assertEqual(session.take_latest()[1]['frame_id'], '2')
        self.assertIsNone(session.take_latest())  # No backlog, all history still on disk.

    def test_second_start_rejected_and_stop_during_model_load(self):
        entered, release = threading.Event(), threading.Event()
        def model(path):
            entered.set(); release.wait(10)
            return self.fake_model(path)
        session = VisionSession(model_factory=model)
        session.start(self.config)
        self.assertTrue(entered.wait(10))
        with self.assertRaises(RuntimeError):
            session.start(self.config)
        session.stop(); release.set()
        self.assertEqual(self.finish(session)['state'], 'STOPPED')
        self.assertIsNone(session.take_latest())

    def test_wrong_model_and_missing_local_model_fail_without_camera(self):
        factory = Mock(return_value=SimpleNamespace(names={0: "OK"}))
        session = VisionSession(model_factory=factory)
        session.start(self.config)
        self.assertEqual(self.finish(session)['state'], 'ERROR')
        session.start(replace(self.config, model=str(self.root/'missing.pt')))
        self.assertIn('Local best.pt missing', self.finish(session)['message'])
        self.assertEqual(factory.call_count, 1)

    def test_manifest_hash_and_camera_clock_mismatch_rejected(self):
        verified_manifest(self.config, self.cal)
        for key, value in [('sha256', 'wrong'), ('timestamp_s', .011), ('camera_block_id', 5)]:
            original = self.manifest['frames'][1][key]
            self.manifest['frames'][1][key] = value
            self.save_manifest()
            with self.assertRaises(ValueError):
                verified_manifest(self.config, self.cal)
            self.manifest['frames'][1][key] = original

    def test_simulated_or_wrong_calibration_cannot_be_labeled_real(self):
        for key, value in [('time_source', 'SIMULATED_TIME'), ('calibration_sha256', 'wrong'), ('capture_status', 'INCOMPLETE')]:
            original = self.manifest[key]
            self.manifest[key] = value; self.save_manifest()
            with self.assertRaises(ValueError):
                verified_manifest(self.config, self.cal)
            self.manifest[key] = original

    def test_live_requires_confirmation_and_stop_before_open(self):
        with self.assertRaises(ValueError):
            next(self.live(confirmed=False))
        stop = threading.Event(); stop.set()
        self.assertEqual(list(self.live(stop)), [])
        self.camera.Open.assert_not_called()
        session = VisionSession()
        with self.assertRaises(ValueError):
            session.start(replace(self.config, source='BASLER LIVE'))
        self.assertIsNone(session.thread)

    def test_live_releases_grab_before_yield_and_camera_on_close(self):
        grab = self.grab()
        self.camera.RetrieveResult.return_value = grab
        stream = self.live()
        item, frame = next(stream)
        self.assertEqual(item['timestamp_s'], 0)
        self.assertIsNone(item['capture_fps'])
        self.assertEqual(frame.shape, (960, 1280, 3))
        grab.Release.assert_called_once()
        stream.close()
        self.camera.StopGrabbing.assert_called_once()
        self.camera.Close.assert_called_once()
        self.camera.StartGrabbing.assert_called_once_with(self.sdk.GrabStrategy_LatestImageOnly)

    def test_live_settings_mismatch_open_error_and_timeout_close(self):
        for mode in ('settings', 'open', 'timeout'):
            with self.subTest(mode=mode):
                self.camera.reset_mock()
                self.camera.Width.GetValue.return_value = 640 if mode == 'settings' else 1280
                self.camera.Open.side_effect = RuntimeError('busy') if mode == 'open' else None
                self.camera.RetrieveResult.side_effect = RuntimeError('timeout')
                with self.assertRaises((ValueError, RuntimeError)):
                    next(self.live())
                self.camera.Close.assert_called_once()

    def test_live_nonmonotonic_clock_and_bad_frame_release_then_close(self):
        for mode in ('clock', 'shape'):
            with self.subTest(mode=mode):
                self.camera.reset_mock()
                first, second = self.grab(), self.grab()
                if mode == 'shape':
                    second.Array = np.zeros((480, 640), np.uint8)
                    second.GetTimeStamp.return_value = 200
                    second.GetBlockID.return_value = 2
                self.camera.RetrieveResult.side_effect = [first, second]
                stream = self.live(); next(stream)
                with self.assertRaises(ValueError):
                    next(stream)
                second.Release.assert_called_once()
                self.camera.Close.assert_called_once()

    def test_live_skipped_blocks_are_explicit_not_fake_capture_fps(self):
        self.camera.RetrieveResult.side_effect = [self.grab(1000000, 1), self.grab(1200000, 7)]
        stream = self.live(); next(stream)
        item, _ = next(stream)
        self.assertEqual(item['capture_fps'], 30)
        self.assertEqual(item['skipped_blocks'], 5)
        self.assertEqual(item['timestamp_s'], .2)
        stream.close()

    def test_single_launcher_lock_releases_and_rejects_duplicate(self):
        path = self.root/'owner.lock'
        with single_owner(path):
            with self.assertRaises(RuntimeError):
                with single_owner(path):
                    self.fail('duplicate owner allowed')
        with single_owner(path):
            pass

    def test_stop_during_retrieve_timeout_is_clean_cancellation(self):
        stop = threading.Event()
        def waiting(*args):
            stop.set()  # Operator Stop arrives while RetrieveResult is waiting.
            raise self.sdk.TimeoutException('500 ms without frame')
        self.camera.RetrieveResult.side_effect = waiting
        self.assertEqual(list(self.live(stop)), [])
        self.camera.StopGrabbing.assert_called_once()
        self.camera.Close.assert_called_once()

    def test_timeout_without_stop_remains_error_and_releases_camera(self):
        self.camera.RetrieveResult.side_effect = self.sdk.TimeoutException('500 ms without frame')
        with self.assertRaisesRegex(RuntimeError, '500'):
            next(self.live())
        self.camera.Close.assert_called_once()

    def test_live_stop_during_inference_and_restart_have_one_owner(self):
        entered, release = threading.Event(), threading.Event()
        grab = self.grab()
        self.camera.RetrieveResult.return_value = grab
        def factory(path):
            model = self.fake_model(path)
            predict = model.predict
            def slow_predict(**kwargs):
                self.assertGreater(grab.Release.call_count, 0)
                entered.set()
                if not release.wait(5):
                    raise TimeoutError('test synchronization')
                return predict(**kwargs)
            return SimpleNamespace(names=model.names, task="detect", predict=slow_predict)
        def source(config, manifest, stop, session_id):
            return live_frames(config, manifest, stop, session_id, sdk=self.sdk,
                               camera_factory=lambda sdk, serial: self.camera)
        session = VisionSession(model_factory=factory, live_source=source)
        config = replace(self.config, source='BASLER LIVE', live_confirmed=True)
        try:
            for run in range(2):
                entered.clear(); release.clear()
                session.start(config)
                self.assertTrue(entered.wait(5))
                self.assertEqual(self.camera.Open.call_count, run+1)
                self.assertEqual(self.camera.Close.call_count, run)
                self.assertEqual(session.status()['state'], 'STARTING')  # No first result yet.
                with self.assertRaises(RuntimeError):
                    session.start(config)
                session.stop()
                self.assertEqual(session.status()['state'], 'STOPPING')
                release.set()
                result = self.finish(session)
                self.assertEqual(result['state'], 'STOPPED', result)
                self.assertEqual(self.camera.Close.call_count, run+1)
                self.assertIsNone(session.take_latest())  # Do not publish a cancelled inference.
        finally:
            session.stop(); release.set()
            if session.thread:
                session.thread.join(6)

    def test_live_disconnect_and_inference_error_cleanup_through_session(self):
        config = replace(self.config, source='BASLER LIVE', live_confirmed=True)
        def source(config, manifest, stop, session_id):
            return live_frames(config, manifest, stop, session_id, sdk=self.sdk,
                               camera_factory=lambda sdk, serial: self.camera)
        for mode in ('disconnect', 'inference'):
            with self.subTest(mode=mode):
                self.camera.reset_mock()
                grab = self.grab()
                self.camera.RetrieveResult.side_effect = [grab, RuntimeError('camera disconnected')]
                model = self.fake_model('mock')
                if mode == 'inference':
                    model.predict = Mock(side_effect=RuntimeError('inference failed'))
                session = VisionSession(model_factory=lambda path: model, live_source=source)
                session.start(config)
                result = self.finish(session)
                self.assertEqual(result['state'], 'ERROR', result)
                self.assertIn('disconnected' if mode == 'disconnect' else 'inference failed', result['message'])
                if mode == 'disconnect':
                    saved = json.loads((Path(result['output'])/'frames.jsonl').read_text().splitlines()[0])
                    self.assertEqual(saved['host_processing_clock_id'], saved['acquisition']['host_clock_id'])
                    self.assertIsNotNone(saved['host_processing_clock_id'])
                    self.assertGreaterEqual(saved['host_processing_end_monotonic_ns'], saved['acquisition']['host_acquisition_monotonic_ns'])
                    self.assertIn('warmup_complete_before', saved['predict_diagnostics'])
                    from vision.observation_timing import assess_timing
                    self.assertNotEqual(assess_timing(saved)['status'], 'TIMING_UNKNOWN')
                self.camera.StopGrabbing.assert_called_once()
                self.camera.Close.assert_called_once()
                grab.Release.assert_called_once()

    def test_cleanup_failure_is_not_reported_as_clean_stop(self):
        self.camera.RetrieveResult.return_value = self.grab()
        self.camera.Close.side_effect = RuntimeError('Close failed')
        stream = self.live(); next(stream)
        with self.assertRaisesRegex(RuntimeError, 'Close failed'):
            stream.close()

    def test_reset_multiple_tracks_new_generation_and_history_preserved(self):
        def model_factory(path):
            model = self.fake_model(path)
            predict = model.predict
            def multiple(**kwargs):
                result = predict(**kwargs)[0]
                boxes = []
                for x in (250, 550, 850):
                    xy = np.array([x, 350, x+80, 450])
                    boxes.append(SimpleNamespace(cls=[0], conf=[.9], xyxy=[
                        SimpleNamespace(cpu=lambda a=xy: SimpleNamespace(numpy=lambda: a))]))
                result.boxes = boxes
                return [result]
            model.predict = multiple
            return model
        session = VisionSession(model_factory=model_factory)
        session.start(self.config)
        old = self.finish(session)
        previous = session.take_latest()[1]
        self.assertEqual(len(previous['active_tracks']), 3)
        original = {p: p.read_bytes() for p in Path(old['output']).iterdir()}
        reset = session.reset_tracking(self.root/'reset-events')
        self.assertEqual(reset['totals']['new_tracks'], 0)
        self.assertEqual(reset['active_tracks'], [])
        self.assertIsNone(session.take_latest())
        session.start(self.config)
        new = self.finish(session)
        current = session.take_latest()[1]
        self.assertEqual(current['active_tracks'][0]['track_id'], 'T00001')
        self.assertEqual(current['tracking_generation'], reset['tracking_generation'])
        self.assertNotEqual(current['tracking_generation'], previous['tracking_generation'])
        self.assertNotEqual(new['output'], old['output'])
        self.assertEqual(reset['previous_output'], old['output'])
        self.assertEqual(len(list((self.root/'reset-events').glob('*.json'))), 1)
        for p, content in original.items():
            self.assertEqual(p.read_bytes(), content)
        self.assertFalse(current['machine_ready'])
        self.assertFalse(current['calibration_valid'])
        self.assertEqual(current['quality_status'], 'NOT_EVALUATED')

    def test_reset_stopped_session_does_not_open_camera_or_start_worker(self):
        def factory(path):
            session.stop()
            return self.fake_model(path)
        session = VisionSession(model_factory=factory)
        session.start(self.config)
        self.assertEqual(self.finish(session)['state'], 'STOPPED')
        old_thread = session.thread
        event = session.reset_tracking(self.root/'resets')
        self.assertEqual(event['last_track_number'], 0)
        self.assertIs(session.thread, old_thread)
        self.assertFalse(session.busy)
        self.camera.Open.assert_not_called()

    def test_reset_rejected_during_start_and_stop_and_failure_is_atomic(self):
        entered, release = threading.Event(), threading.Event()
        def factory(path):
            entered.set(); release.wait(5)
            return self.fake_model(path)
        session = VisionSession(model_factory=factory)
        session.start(self.config)
        try:
            self.assertTrue(entered.wait(5))
            for stopping in (False, True):
                if stopping:
                    session.stop()
                with self.assertRaises(RuntimeError):
                    session.reset_tracking(self.root/'resets')
                self.assertFalse((self.root/'resets').exists())
        finally:
            release.set(); self.finish(session)
        before = session.status()
        with patch('vision.standalone_session.c.write_json', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                session.reset_tracking(self.root/'resets')
        self.assertEqual(before, session.status())

    def test_reset_button_clears_gui_and_view_switch_does_not_reset(self):
        import tkinter as tk
        from vision.standalone import VisionApp
        session = VisionSession(model_factory=self.fake_model)
        session.start(self.config); self.finish(session)
        generation = session.status()['tracking_generation']
        root = tk.Tk(); root.withdraw()
        try:
            app = VisionApp(root, session=session)
            app.poll()
            self.assertTrue(app.table.get_children())
            app.toggle_view(); app.toggle_view()
            self.assertEqual(session.status()['tracking_generation'], generation)
            with patch('vision.standalone.RUNTIME', self.root):
                app.reset_button.invoke()
            self.assertFalse(app.table.get_children())
            self.assertIsNone(app.last_packet)
            self.assertIn('New 0000', app.metrics.get())
            self.assertNotEqual(session.status()['tracking_generation'], generation)
        finally:
            for callback in root.tk.call('after', 'info'):
                root.after_cancel(callback)
            root.destroy()

    def test_gui_auto_live_starts_same_injected_session_once(self):
        import tkinter as tk
        from vision.standalone import VisionApp

        class FakeSession:
            busy = False
            thread = None
            def __init__(self):
                self.configs = []
                self.stop_calls = 0
            def start(self, config):
                self.configs.append(config)
                self.busy = True
            def stop(self):
                self.stop_calls += 1
                self.busy = False
            def take_latest(self):
                return None
            def status(self):
                return {'state':'IDLE', 'message':'mock', 'model_info':None,
                        'output':None, 'tracking_generation':0}

        root = tk.Tk(); root.withdraw()
        session = FakeSession()
        try:
            app = VisionApp(root, session=session)
            app.auto_start_live()
            self.assertEqual(len(session.configs), 1)
            self.assertEqual(session.configs[0].source, 'BASLER LIVE')
            self.assertTrue(session.configs[0].live_confirmed)
            self.assertIs(app.session, session)
            app.close(reason='TEST_LAUNCHER_STOP')
            self.assertEqual(session.stop_calls, 1)
            self.assertTrue(app.closing)
        finally:
            for callback in root.tk.call('after', 'info'):
                root.after_cancel(callback)
            root.destroy()

    def test_vision_entrypoint_routes_manual_gui_gui_auto_live_and_headless(self):
        import run_vision as vision_entry
        with patch.object(vision_entry, 'gui_main', return_value=10) as gui, \
             patch.object(vision_entry, 'run_headless_basler_live', return_value=20) as headless:
            self.assertEqual(vision_entry.main([]), 10)
            gui.assert_called_once_with()
            headless.assert_not_called()

        with patch.object(vision_entry, 'gui_main', return_value=11) as gui:
            self.assertEqual(vision_entry.main([
                '--gui-auto-live', '--basler-live', '--camera-released-confirmed',
                '--launcher-stop-file', 'stop.flag']), 11)
            gui.assert_called_once_with(auto_start_live=True, stop_request_path='stop.flag')

        with patch.object(vision_entry, 'run_headless_basler_live', return_value=12) as headless:
            self.assertEqual(vision_entry.main([
                '--headless', '--basler-live', '--camera-released-confirmed']), 12)
            headless.assert_called_once_with(stop_request_path=None)

    def test_live_gige_uint16_block_id_rollover_allowed_while_midrange_drop_fails(self):
        self.camera.RetrieveResult.side_effect = [
            self.grab(1000000, 65531),
            self.grab(1033000, 1),
            self.grab(1066000, 2),
        ]
        stream = self.live()
        first, _ = next(stream)
        self.assertGreater(first['capture_wall_ns'], 0)
        wrapped, _ = next(stream)
        self.assertEqual(wrapped['skipped_blocks'], 4)
        self.assertGreaterEqual(wrapped['capture_wall_ns'], first['capture_wall_ns'])
        after_wrap, _ = next(stream)
        self.assertEqual(after_wrap['skipped_blocks'], 0)
        stream.close()

        self.camera.reset_mock()
        bad_drop = self.grab(1033000, 50)
        self.camera.RetrieveResult.side_effect = [self.grab(1000000, 100), bad_drop]
        stream = self.live()
        next(stream)
        with self.assertRaises(ValueError):
            next(stream)
        bad_drop.Release.assert_called_once()
        self.camera.Close.assert_called_once()

    def test_live_transient_incomplete_grabs_recover_up_to_limit(self):
        bad1, bad2 = self.grab(1020000, 2), self.grab(1040000, 3)
        bad1.GrabSucceeded.return_value = False
        bad2.GrabSucceeded.return_value = False
        self.camera.RetrieveResult.side_effect = [
            self.grab(1000000, 1),
            bad1,
            bad2,
            self.grab(1100000, 4),
        ]
        stream = self.live()
        first, _ = next(stream)
        recovered, _ = next(stream)
        self.assertGreater(recovered['timestamp_s'], first['timestamp_s'])
        bad1.Release.assert_called_once()
        bad2.Release.assert_called_once()
        self.camera.Close.assert_not_called()
        stream.close()

        self.camera.reset_mock()
        too_many_bad = []
        for idx in range(6):
            bad = self.grab(1100000 + idx * 10000, 10 + idx)
            bad.GrabSucceeded.return_value = False
            too_many_bad.append(bad)
        self.camera.RetrieveResult.side_effect = too_many_bad
        stream = self.live()
        with self.assertRaises(RuntimeError):
            next(stream)
        self.camera.Close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
