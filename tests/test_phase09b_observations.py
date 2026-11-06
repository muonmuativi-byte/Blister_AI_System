"""Hardware-free runner/export tests. Synthetic data never implies LIVE acceptance."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

from test_job_observation import fixture
from scripts.phase09b_observations import export_frames, main, run_session


class ExportTests(unittest.TestCase):
    def setUp(self):
        root = Path('.runtime/phase09b_runner_tests');root.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.out=self.root/'out';self.out.mkdir()
        self.frames=self.root/'frames.jsonl'

    def save(self, rows):
        self.frames.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')

    def test_all_frames_not_preview_and_dedup(self):
        s=fixture();s.update(inference_ms=12,host_acquisition_age_ms=15,acquisition_skipped_blocks=2)
        self.save([s,s])
        with patch('socket.socket',side_effect=AssertionError('no PLC/network')):
            r=export_frames(self.frames,self.out)
        self.assertEqual((r['frames'],r['unique_objects'],r['duplicate_frames_ignored']),(1,2,1))
        self.assertEqual(r['skipped_blocks'],2)
        self.assertEqual(r['inference_ms_max'],12)
        self.assertEqual(r['jobs_created'],0)
        o=json.loads((self.out/'observations.jsonl').read_text())
        self.assertEqual(o['evidence'],dict(file='detections.jsonl',line=1))
        self.assertEqual(json.loads((self.out/'detections.jsonl').read_text()),s)

    def test_incomplete_tail_fails_with_partial_evidence(self):
        self.save([fixture()])
        with self.frames.open('a') as f:f.write('{')
        r=export_frames(self.frames,self.out)
        self.assertEqual(r['state'],'ERROR');self.assertEqual(r['frames'],1)
        self.assertFalse(json.loads((self.out/'validity_report.json').read_text())['eligible_for_motion'])

    def test_capacity_failure_no_silent_eviction(self):
        self.save([fixture()]);r=export_frames(self.frames,self.out,max_objects=1)
        self.assertEqual(r['state'],'ERROR');self.assertEqual(r['frames'],0)

    def test_source_error_never_complete(self):
        self.save([fixture()]);r=export_frames(self.frames,self.out,session_status=dict(state='ERROR'))
        self.assertEqual(r['state'],'SOURCE_ERROR')

    def test_empty_file_not_live_success(self):
        self.save([]);self.assertEqual(export_frames(self.frames,self.out)['state'],'NO_FRAMES')

    def test_export_cancel_preserves_source_and_marks_cancelled(self):
        self.save([fixture()]);original=self.frames.read_bytes()
        with patch('scripts.phase09b_observations.VisionObservationAdapter.consume',side_effect=KeyboardInterrupt):
            r=export_frames(self.frames,self.out)
        self.assertEqual(r['state'],'CANCELLED')
        self.assertEqual(self.frames.read_bytes(),original)

    def test_default_dryrun_and_missing_confirmation_no_camera(self):
        with patch('socket.socket',side_effect=AssertionError('no network')):
            self.assertEqual(main([]),0)
            with self.assertRaises(SystemExit):main(['--live'])
            with self.assertRaises(SystemExit):main(['--replay','--confirm-camera-free'])

    def test_completed_session_export_uses_full_history(self):
        self.save([fixture()])
        session=Mock();session.busy=False
        session.status.return_value=dict(state='COMPLETED',output=str(self.root))
        session.take_latest.return_value=None
        r=run_session(SimpleNamespace(source='REPLAY REAL'),self.out,seconds=1,session=session)
        session.start.assert_called_once()
        self.assertEqual(r['frames'],1)

    def test_second_owner_cannot_start_session(self):
        from vision.standalone import single_owner
        with single_owner('D:/Blister_AI_System/.runtime/vision_standalone/owner.lock'):
            with patch('scripts.phase09b_observations.configuration',side_effect=AssertionError('must not load')):
                self.assertEqual(main(['--replay','--output-root',str(self.out)]),1)

    def test_live_duration_stops_single_injected_worker(self):
        self.save([fixture()])
        root=self.root
        class FakeSession:
            busy=False
            stops=0
            def start(self, config): self.busy=True
            def status(self): return dict(state='RUNNING' if self.busy else 'STOPPED',output=str(root))
            def stop(self): self.stops+=1;self.busy=False
            def take_latest(self): return None
        session=FakeSession()
        with patch('scripts.phase09b_observations.time.monotonic',side_effect=[0.,1.,3.]), \
                patch('scripts.phase09b_observations.time.sleep'):
            r=run_session(SimpleNamespace(source='BASLER LIVE'),self.out,seconds=1,session=session)
        self.assertEqual(session.stops,1)
        self.assertEqual(r['state'],'COMPLETE')

    def test_camera_open_error_has_no_false_export(self):
        session=Mock();session.busy=False
        session.status.return_value=dict(state='ERROR',output=None,message='camera busy')
        with self.assertRaises(RuntimeError):
            run_session(SimpleNamespace(source='BASLER LIVE'),self.out,seconds=1,session=session)
        self.assertFalse((self.out/'observations.jsonl').exists())


if __name__=='__main__':unittest.main()
