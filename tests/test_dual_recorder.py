"""SIMULATED adapters only. No camera enumeration or network permitted."""
import json
from pathlib import Path
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4
from types import SimpleNamespace
from io import StringIO
from contextlib import redirect_stdout

from scripts import dual_recorder as d


class DualRecorderTests(unittest.TestCase):
    def setUp(self):
        guard = patch('socket.socket', side_effect=AssertionError('No network'))
        guard.start(); self.addCleanup(guard.stop)
        self.root = d.ROOT / '.runtime/dual_recording/offline-tests' / ('SIMULATED-' + uuid4().hex)
        self.root.mkdir(parents=True)
        self.reference = self.root / 'reference.json'
        self.reference.write_text('{}')
        self.config = SimpleNamespace(calibration=str(self.reference), manifest=str(self.reference), serial='SIMULATED')
        self.cal = dict(setup_id='SIMULATED', calibration_id='SIMULATED')
        self.closed = False
        self.called = threading.Event()

    def source(self, config, manifest, stop, session_id):
        try:
            i = 0
            while not stop.is_set():
                yield dict(frame_id=str(i), timestamp_s=i*.03, raw_camera_ticks=100+i,
                    camera_block_id=i+1, host_acquisition_monotonic_ns=time.perf_counter_ns(),
                    clock_id='SIMULATED-camera', tick_frequency_hz=1000, skipped_blocks=0), \
                    d.c.np.zeros((960,1280,3), dtype=d.c.np.uint8)
                i += 1
                stop.wait(.03)
        finally:
            self.closed = True

    def sample(self, reader, clock):
        self.assertEqual(reader.config.device, 'D400')
        self.assertEqual(reader.config.word_count, 2)
        self.assertEqual(reader.config.timeout_seconds, .5)
        self.called.set()
        now = d.host_seconds()
        return dict(request_start=now, request_end=now+.001, clock_id=clock,
                    raw_position_signed32=-10000, position_mm=-1, validity=False,
                    encoder_epoch=None, host_request_fresh=True, read_result='VALID_READ_RESPONSE')

    def run_record(self, **kwargs):
        return d.record(self.config, dict(camera_settings={}), self.cal, self.root/'record',
                        source=kwargs.get('source', self.source),
                        sample_reader=kwargs.get('sample_reader', self.sample),
                        marker=lambda: 'OPERATOR_END_RECORDING' if self.called.is_set() else None)

    def test_record_hash_pixels_clocks_cleanup(self):
        result = self.run_record()
        self.assertEqual(result['status'], 'OPERATOR_STOPPED')
        self.assertTrue(self.closed)
        self.assertEqual(result['samples'], 1)
        out = self.root/'record'
        hashes = json.loads((out/'hashes.json').read_text())
        for name, expected in hashes.items():
            self.assertEqual(d.c.digest(out/name), expected)
        row = json.loads((out/'frames.jsonl').read_text().splitlines()[0])
        self.assertIsNone(row['encoder_at_capture'])
        self.assertNotEqual(row['clock_id'], row['host_clock_id'])
        image = d.c.cv2.imread(str(out/row['path']), d.c.cv2.IMREAD_UNCHANGED)
        self.assertEqual(image.shape, (960,1280))
        self.assertFalse(result['machine_ready'])

    def test_camera_failure_never_reads_plc(self):
        def fail(*args):
            raise RuntimeError('CAMERA_BUSY')
            yield
        result = self.run_record(source=fail)
        self.assertEqual(result['status'], 'INCOMPLETE')
        self.assertFalse(self.called.is_set())

    def test_mc_failure_stops_camera(self):
        def fail(reader, clock):
            row = self.sample(reader, clock)
            row['read_result'] = 'TIMEOUT'
            return row
        result = self.run_record(sample_reader=fail)
        self.assertEqual(result['status'], 'INCOMPLETE')
        self.assertTrue(self.closed)

    def test_existing_encoder_lock_preserved(self):
        path = self.root/'diagnostic.lock'
        path.write_text('other')
        with self.assertRaises(FileExistsError):
            with d.encoder_owner(path, 'new'):
                self.fail('must not enter')
        self.assertEqual(path.read_text(), 'other')

    def test_owner_cleanup_on_exception(self):
        path = self.root/'diagnostic.lock'
        with self.assertRaises(RuntimeError):
            with d.encoder_owner(path, 'new'):
                raise RuntimeError('stop')
        self.assertFalse(path.exists())

    def test_live_requires_confirmation(self):
        with self.assertRaises(SystemExit):
            d.main(['--live','--manifest','unused','--calibration','unused',
                    '--setup-id','unused','--serial','unused'])

    def test_full_bounded_simulated_window_no_polling_bursts(self):
        result = d.record(self.config, dict(camera_settings={}), self.cal, self.root/'full',
                          source=self.source, sample_reader=self.sample, marker=lambda: None)
        self.assertEqual(result['status'], 'COMPLETE')
        self.assertLessEqual(result['samples'], 20)
        self.assertGreaterEqual(result['samples'], 18)
        rows = [json.loads(line) for line in (self.root/'full/samples.jsonl').read_text().splitlines()]
        self.assertTrue(all(b['request_start']-a['request_start'] >= .499
                            for a,b in zip(rows, rows[1:])))
        self.assertTrue(all(r['request_start'] < result['recording_start_monotonic']+9.5 for r in rows))
        self.assertTrue(self.closed)
        self.assertEqual(result['event_marker_status'], 'MISSING_EVENT_MARKERS')

    def test_windows_single_key_no_enter(self):
        for key, expected in [('R','OPERATOR_RUN_MARK'),('s','OPERATOR_STOP_MARK'),('\r',None)]:
            with patch('msvcrt.kbhit', return_value=True), patch('msvcrt.getwch', return_value=key):
                self.assertEqual(d.terminal_marker(), expected)
        with patch('msvcrt.kbhit', return_value=False), patch('msvcrt.getwch') as get:
            self.assertIsNone(d.terminal_marker())
            get.assert_not_called()

    def test_scheduler_rechecks_early_wake_and_cancel(self):
        from unittest.mock import Mock
        stop = Mock()
        stop.is_set.return_value = False
        stop.wait.return_value = False
        with patch.object(d, 'host_seconds', side_effect=[0., .2, .5]):
            self.assertFalse(d.wait_until(stop, .5))
        self.assertEqual([c.args[0] for c in stop.wait.call_args_list], [.5,.3])
        stop.wait.return_value = True
        with patch.object(d, 'host_seconds', return_value=0):
            self.assertTrue(d.wait_until(stop, .5))

    def test_high_resolution_shared_clock_threads(self):
        results = []
        def worker():
            results.append([time.perf_counter_ns() for _ in range(1000)])
        before = time.perf_counter_ns()
        threads = [threading.Thread(target=worker) for _ in range(2)]
        for t in threads: t.start()
        for t in threads: t.join()
        after = time.perf_counter_ns()
        self.assertTrue(time.get_clock_info('perf_counter').monotonic)
        self.assertTrue(all(before <= a[0] <= a[-1] <= after for a in results))
        self.assertTrue(all(all(x<=y for x,y in zip(a,a[1:])) for a in results))
        self.assertNotEqual(d.CLOCK_REVISION, 'HOST_SESSION')

    def test_markers_saved_acknowledged_and_closed(self):
        events = iter(['OPERATOR_RUN_MARK','OPERATOR_STOP_MARK','OPERATOR_END_RECORDING'])
        output = StringIO()
        with redirect_stdout(output):
            result = d.record(self.config, dict(camera_settings={}), self.cal, self.root/'marked',
                source=self.source, sample_reader=self.sample, marker=lambda: next(events))
        rows = [json.loads(s) for s in (self.root/'marked/operator-events.jsonl').read_text().splitlines()]
        self.assertEqual(result['event_marker_status'], 'RUN_STOP_MARKERS_RECORDED')
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(r['host_clock_id']==result['host_clock_id'] for r in rows))
        self.assertIn('DA LUU OPERATOR_RUN_MARK', output.getvalue())
        self.assertIn('DA LUU OPERATOR_STOP_MARK', output.getvalue())
        self.assertIn('RECORDING ENDED', output.getvalue())
        self.assertIn('KHONG Enter', output.getvalue())


if __name__ == '__main__':
    unittest.main()
