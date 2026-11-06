import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import unittest
from uuid import uuid4
import time
import threading
from unittest.mock import patch

from vision.canonical_runtime import CanonicalRuntime
from core.atomic_status import AtomicPublishError
from backend.integration_status import load_integration_status


class ManualPLCWorker:
    def __init__(self):
        self.revision, self.value = 0, None
        self.started = self.closed = False

    def start(self):
        self.started = True

    def latest(self):
        return self.revision, self.value

    def push(self, value):
        self.revision += 1
        self.value = value

    def close(self):
        self.closed = True


def plc_value(status='CONNECTED'):
    values = dict(auto_state=[0], motion_handshake_state=[0], mailbox_ack=[0]*16,
                  epoch_lease=[0]*4, bridge_sequence_counter=[0]*3)
    if status != 'CONNECTED':
        values = {key: None for key in values}
    return dict(status=status, source='REAL_PLC_MC_READ', read_at_utc='2026-10-30T00:00:00Z',
                completed_at_utc='2026-10-30T00:00:00.010Z', values=values,
                rows=[dict(end_code='0x0000')]*5 if status == 'CONNECTED' else [],
                valid_responses=5 if status == 'CONNECTED' else 0, expected_responses=5,
                rtt_ms=dict(min=1.0, median=1.2, max=2.0) if status == 'CONNECTED' else None,
                readiness='NOT_READY_ZERO_EPOCH_LEASE' if status == 'CONNECTED' else 'UNAVAILABLE',
                write_performed=False)


def live_frames():
    root = Path('.runtime/phase09b_live_observations/run-20261029T055358685286Z')
    paths = list(root.rglob('frames.jsonl'))
    if len(paths) != 1:
        raise unittest.SkipTest('Verified Phase09B.2 frame log is unavailable')
    return [json.loads(line) for line in paths[0].read_text(encoding='utf-8').splitlines()]


class CanonicalRuntimeTests(unittest.TestCase):
    def test_preview_is_skipped_under_queue_pressure_without_dropping_snapshot(self):
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, capacity=8, plc_polling=False)
        pipeline = {'camera': {}}
        snapshot = {'processing_timestamp_utc': '2026-11-05T00:00:00Z'}
        # The backpressure decision happens before importing OpenCV or touching
        # the frame. Only the supervisory preview is omitted; submit/consumer
        # ownership and the bounded snapshot queue remain unchanged.
        with patch.object(runtime.queue, 'qsize',
                          return_value=runtime._preview_backpressure_depth):
            runtime._publish_preview(pipeline, snapshot, object(), [])
        self.assertEqual(runtime._preview_backpressure_skips, 1)
        self.assertNotIn('preview', pipeline['camera'])
        self.assertEqual(runtime.capacity, 8)
        self.assertEqual(runtime._overflow, 0)
        runtime.close()

    def test_preview_is_encoded_by_canonical_worker_contract_without_camera_owner(self):
        try:
            import numpy as np
            import cv2  # noqa: F401
        except ImportError:
            self.skipTest('OpenCV belongs to the approved Vision environment')
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, plc_polling=False)
        pipeline = {'camera': {}}
        snapshot = {'processing_timestamp_utc': '2026-10-30T00:00:00Z', 'detections': []}
        runtime._publish_preview(pipeline, snapshot, np.zeros((960, 1280, 3), dtype=np.uint8), [])
        metadata = pipeline['camera']['preview']
        self.assertEqual((metadata['width_px'], metadata['height_px']), (1280, 960))
        self.assertTrue((folder/'previews'/metadata['file_name']).is_file())
        self.assertEqual(metadata['detections'], [])
        runtime.close()

    def test_runtime_reports_publish_failure_and_recovers_without_sticky_error(self):
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, plc_polling=False)
        real_publish = runtime._publisher.publish
        calls = 0
        def flaky(value, *, context=None):
            nonlocal calls
            calls += 1
            if calls == 1: raise AtomicPublishError('temporary sharing violation')
            return real_publish(value, context=context)
        with patch.object(runtime._publisher, 'publish', side_effect=flaky):
            self.assertFalse(runtime._publish('WAITING_FOR_VISION'))
            self.assertEqual(runtime.latest()['state'], 'ERROR')
            self.assertEqual(runtime.latest()['status_publisher']['health'], 'ERROR')
            self.assertTrue(runtime._publish('WAITING_FOR_VISION'))
        self.assertEqual(runtime.latest()['state'], 'WAITING_FOR_VISION')
        self.assertEqual(runtime.latest()['status_publisher']['health'], 'HEALTHY')
        self.assertIsNone(runtime.latest()['error'])
        runtime.close()

    def test_real_plc_worker_updates_authoritative_status_and_disconnect(self):
        worker = ManualPLCWorker()
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, plc_worker=worker,
                                   plc_stale_after_seconds=1)
        self.assertTrue(worker.started)
        worker.push(plc_value())
        deadline = time.monotonic()+2
        while (runtime.latest() is None or runtime.latest()['plc']['status'] != 'CONNECTED') and time.monotonic() < deadline:
            time.sleep(.02)
        status = runtime.latest()
        self.assertEqual(status['source'], 'SYSTEM_INTEGRATION')
        self.assertEqual(status['plc']['status'], 'CONNECTED')
        self.assertEqual(status['plc']['mailbox_ack_state'], 'ALL_ZERO_UNVERIFIED')
        self.assertEqual(status['plc']['response_count'], 5)
        self.assertEqual(status['plc']['readiness'], 'NOT_READY_ZERO_EPOCH_LEASE')
        worker.push(plc_value('DISCONNECTED'))
        deadline = time.monotonic()+2
        while runtime.latest()['plc']['status'] != 'DISCONNECTED' and time.monotonic() < deadline:
            time.sleep(.02)
        self.assertEqual(runtime.latest()['plc']['status'], 'DISCONNECTED')
        self.assertTrue(all(value is None for value in runtime.latest()['plc']['values'].values()))
        runtime.close()
        self.assertTrue(worker.closed)

    def test_real_replay_path_deduplicates_and_remains_blocked(self):
        frames = live_frames()
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        try:
            runtime = CanonicalRuntime(runtime_root=folder, capacity=len(frames)+2,
                                       plc_polling=False)
            for frame in frames:
                self.assertTrue(runtime.submit(frame))
            runtime.session_end({'state': 'COMPLETED'})
            runtime.close()
            status = runtime.latest()
            self.assertEqual(status['schema_version'], 'canonical-runtime/v1')
            self.assertEqual(status['source'], 'REAL_LIVE')
            self.assertEqual(status['gateway']['candidate_count'], 1)
            self.assertEqual(status['gateway']['queue_depth'], 0)
            self.assertEqual(status['quality_recipe']['approval_status'], 'PROPOSED')
            self.assertFalse(status['quality_recipe']['production_allowed'])
            self.assertEqual(status['final_inspection']['gate_status'],
                             'DISABLED_NO_APPROVED_GEOMETRY')
            self.assertEqual(status['final_inspection']['finalized_count'],1)
            self.assertFalse(status['final_inspection']['production_allowed'])
            self.assertEqual(status['plc']['status'], 'DISABLED')
            self.assertEqual(status['plc']['auto_executor']['contract_version'], 'v3')
            self.assertEqual(status['plc']['auto_executor']['telemetry_status'], 'NOT_AVAILABLE')
            self.assertEqual(status['plc']['auto_executor']['production_dispatch'], 'BLOCKED')
            self.assertFalse(status['safety']['plc_write_performed'])
            self.assertFalse(status['safety']['motion_command_created'])
            self.assertEqual(status['camera']['pick_target']['mode'], 'READ_ONLY_PREVIEW')
            self.assertFalse(status['camera']['pick_target']['target_valid'])
            self.assertFalse(status['camera']['pick_target']['eligible_for_motion'])
            self.assertFalse(status['camera']['pick_target']['plc_write_enabled'])
            motion = status['gateway']['motion_job']
            self.assertEqual(motion['schema_version'], 'motion-job-shadow/v1')
            self.assertEqual(motion['lifecycle_state'], 'REJECTED')
            self.assertEqual(motion['integration_state'], 'WAITING_FOR_PLC_EXECUTOR')
            self.assertIn('PLC_EXECUTOR_CONTRACT_NOT_APPROVED', motion['validation']['reasons'])
            self.assertFalse(motion['plc_write_performed'])
            self.assertFalse(motion['motion_command_created'])
            sessions = list((folder/'sessions').iterdir())
            self.assertEqual(len(sessions), 1)
            candidates = (sessions[0]/'job_candidates.jsonl').read_text(encoding='utf-8').splitlines()
            qualities = (sessions[0]/'quality_results.jsonl').read_text(encoding='utf-8').splitlines()
            self.assertEqual((len(candidates), len(qualities)), (1, 1))
            quality = json.loads(qualities[0])
            self.assertEqual(quality['quality_label'], 'UNKNOWN')
            self.assertFalse(quality['quality_valid'])
            self.assertTrue(quality['immutable'])
            self.assertIn(quality['finalization']['trigger'],
                          ('EXPIRED_UNDECIDED','SESSION_ENDED_UNDECIDED'))
            self.assertIsNotNone(quality['finalization']['dedup_key'])
            generated = datetime.fromisoformat(status['generated_at_utc'].replace('Z', '+00:00'))
            web = load_integration_status(folder/'active_status.json',
                                          now=generated+timedelta(seconds=1))
            self.assertEqual(web['status'], 'FRESH')
            self.assertEqual(web['integration']['schema_version'], 'canonical-runtime/v1')
        finally:
            # Runtime artifacts are intentionally retained for audit; use a unique root per test.
            pass

    def test_queue_overflow_rejects_newest_without_blocking(self):
        runtime = CanonicalRuntime(runtime_root=Path('.runtime/canonical_runtime/tests')/uuid4().hex,
                                   capacity=1, plc_polling=False)
        # Stop worker consumption momentarily by taking its queue lock through a burst.
        accepted = [runtime.submit({'x': n}) for n in range(100)]
        runtime.close()
        self.assertIn(False, accepted)
        self.assertGreater(runtime.latest()['transport']['overflow_count'], 0)
        self.assertEqual(runtime.latest()['transport']['overflow_policy'], 'REJECT_NEWEST_FAIL_CLOSED')

    def test_q1_fast_consumer_persists_bounded_stage_timing(self):
        frames = live_frames()[:6]
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, capacity=10, plc_polling=False)
        for frame in frames:
            self.assertTrue(runtime.submit(frame))
        runtime.session_end({'state': 'COMPLETED'})
        runtime.close()
        sessions = list((folder/'sessions').iterdir())
        self.assertEqual(len(sessions), 1)
        timing = json.loads((sessions[0]/'timing_diagnostics.json').read_text(encoding='utf-8'))
        self.assertEqual(timing['schema_version'], 'canonical-timing/v1')
        for name in ('QUEUE_WAIT', 'QUALITY_PROCESSING', 'PREVIEW_JPEG',
                     'STATUS_PUBLICATION', 'JSONL_WRITE', 'TOTAL_CONSUMER_PROCESSING'):
            self.assertGreater(timing['stages'][name]['count'], 0, name)
            self.assertIsNotNone(timing['stages'][name]['average_ms'])
            self.assertIsNotNone(timing['stages'][name]['p95_ms'])
        self.assertLessEqual(timing['stages']['QUEUE_WAIT']['sample_count'], 256)
        atomic = timing['atomic_publication']
        self.assertGreater(atomic['GLOBAL_ACTIVE_STATUS']['publications'], 0)
        self.assertGreater(atomic['SESSION_LATEST_STATUS']['publications'], 0)
        self.assertEqual(atomic['GLOBAL_ACTIVE_STATUS']['publisher_identity'],
                         'CANONICAL_GLOBAL_STATUS')
        self.assertEqual(atomic['SESSION_LATEST_STATUS']['publisher_identity'],
                         'CANONICAL_SESSION_STATUS')
        for path_type in ('GLOBAL_ACTIVE_STATUS', 'SESSION_LATEST_STATUS'):
            for stage in ('JSON_SERIALIZATION', 'TEMP_FILE_CREATE', 'TEMP_FILE_WRITE',
                          'FLUSH', 'FSYNC', 'ATOMIC_REPLACE', 'RETRY_WAIT',
                          'TOTAL_ATOMIC_PUBLICATION'):
                self.assertGreater(atomic[path_type]['stages'][stage]['count'], 0)
            self.assertGreater(atomic[path_type]['publication_reasons']['PER_FRAME_ROUTINE'], 0)
            self.assertGreater(atomic[path_type]['publication_reasons']['TERMINAL_STATUS'], 0)
        status = runtime.latest()
        self.assertEqual(status['transport']['overflow_count'], 0)
        self.assertFalse(status['safety']['plc_write_performed'])
        self.assertFalse(status['safety']['motion_command_created'])
        self.assertFalse(status['quality_recipe']['production_allowed'])

    def test_q1_slow_consumer_2_5s_preserves_overflow_evidence_and_error(self):
        frames = live_frames()[:4]
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, capacity=1, plc_polling=False,
                                   slow_stage_threshold_ms=100)
        self.assertTrue(runtime.submit(frames[0]))
        deadline = time.monotonic()+3
        while (runtime.latest() is None or runtime.latest().get('camera', {}).get('frame_id') != frames[0]['frame_id']):
            if time.monotonic() > deadline: self.fail('fast baseline frame was not consumed')
            time.sleep(.01)
        original = runtime._consume
        entered = threading.Event()
        def slow(snapshot, preview=None):
            entered.set(); time.sleep(2.5); return original(snapshot, preview)
        runtime._consume = slow
        self.assertTrue(runtime.submit(frames[1]))
        self.assertTrue(entered.wait(2))
        self.assertTrue(runtime.submit(frames[2]))
        rejected = [runtime.submit(frames[3]) for _ in range(20)]
        self.assertIn(False, rejected)
        runtime.close()
        status = runtime.latest()
        self.assertEqual(status['error'], 'SNAPSHOT_QUEUE_OVERFLOW_NEWEST_REJECTED')
        detail = status['error_detail']
        self.assertEqual(detail['code'], status['error'])
        self.assertIn('newest snapshot was rejected', detail['message'])
        evidence = detail['evidence']
        self.assertEqual(evidence['runtime_session_id'], runtime.runtime_session_id)
        self.assertEqual(evidence['vision_session_id'], frames[3]['vision_session_id'])
        self.assertEqual(evidence['frame_id'], frames[3]['frame_id'])
        self.assertEqual((evidence['queue_capacity'], evidence['queue_depth']), (1, 1))
        self.assertGreater(evidence['overflow_count'], 0)
        self.assertEqual(evidence['consumer_stage']['stage'], 'TOTAL_CONSUMER_PROCESSING')
        self.assertEqual(evidence['latest_successful_processing']['frame_id'], frames[0]['frame_id'])
        sessions = list((folder/'sessions').iterdir())
        persisted = json.loads((sessions[0]/'timing_diagnostics.json').read_text(encoding='utf-8'))
        summary = json.loads((sessions[0]/'integration_summary.json').read_text(encoding='utf-8'))
        self.assertEqual(summary['error']['code'], 'SNAPSHOT_QUEUE_OVERFLOW_NEWEST_REJECTED')
        self.assertEqual(summary['error']['evidence']['frame_id'], frames[3]['frame_id'])
        self.assertGreaterEqual(persisted['stages']['TOTAL_CONSUMER_PROCESSING']['max_ms'], 2500)
        self.assertTrue(persisted['slow_events'])
        self.assertEqual(status['state'], 'ERROR')
        self.assertFalse(status['gateway']['dispatch_enabled'])
        self.assertFalse(status['safety']['plc_write_performed'])
        self.assertFalse(status['safety']['motion_command_created'])

    def test_q2a_slow_fsync_is_attributed_to_both_atomic_status_paths(self):
        frame = live_frames()[0]
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, capacity=4, plc_polling=False,
                                   slow_stage_threshold_ms=20)
        real_fsync = os.fsync
        def slow_fsync(fd):
            time.sleep(.03)
            return real_fsync(fd)
        with patch('core.atomic_status.os.fsync', side_effect=slow_fsync):
            self.assertTrue(runtime.submit(frame))
            runtime.session_end({'state': 'COMPLETED'})
            runtime.close()
        session = next((folder/'sessions').iterdir())
        timing = json.loads((session/'timing_diagnostics.json').read_text(encoding='utf-8'))
        atomic = timing['atomic_publication']
        for path_type, identity in (
                ('GLOBAL_ACTIVE_STATUS', 'CANONICAL_GLOBAL_STATUS'),
                ('SESSION_LATEST_STATUS', 'CANONICAL_SESSION_STATUS')):
            path = atomic[path_type]
            self.assertEqual(path['publisher_identity'], identity)
            self.assertGreater(path['publications'], 0)
            self.assertEqual(path['failures'], 0)
            self.assertGreaterEqual(path['stages']['FSYNC']['max_ms'], 25)
            self.assertGreaterEqual(path['stages']['TOTAL_ATOMIC_PUBLICATION']['max_ms'], 25)
            fsync_events = [event for event in path['slow_events']
                            if event['stage'] == 'FSYNC']
            self.assertTrue(fsync_events)
            self.assertEqual(fsync_events[-1]['runtime_session_id'], runtime.runtime_session_id)
            self.assertEqual(fsync_events[-1]['vision_session_id'], frame['vision_session_id'])
            self.assertEqual(fsync_events[-1]['frame_id'], frame['frame_id'])
        status = runtime.latest()
        self.assertFalse(status['safety']['plc_write_performed'])
        self.assertFalse(status['safety']['motion_command_created'])
        self.assertFalse(status['gateway']['dispatch_enabled'])

    def test_q2a_running_publication_cannot_overwrite_sticky_root_error(self):
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, plc_polling=False)
        with runtime._lock:
            runtime._error = 'SNAPSHOT_QUEUE_OVERFLOW_NEWEST_REJECTED'
            runtime._error_detail = dict(
                code='SNAPSHOT_QUEUE_OVERFLOW_NEWEST_REJECTED',
                message='preserved root error',
                evidence=dict(runtime_session_id=runtime.runtime_session_id))
        self.assertTrue(runtime._publish('RUNNING', publication_reason='PER_FRAME_ROUTINE'))
        status = runtime.latest()
        self.assertEqual(status['state'], 'ERROR')
        self.assertEqual(status['error_detail']['message'], 'preserved root error')
        self.assertEqual(status['error_detail']['evidence']['runtime_session_id'],
                         runtime.runtime_session_id)
        runtime.close()

    def test_q2a_windows_retry_evidence_is_persisted_for_global_path_only(self):
        frame = live_frames()[0]
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, capacity=4, plc_polling=False)
        real_replace = os.replace
        failed = False
        def sharing_once(source, destination):
            nonlocal failed
            if Path(destination) == folder/'active_status.json' and not failed:
                failed = True
                error = PermissionError('sharing'); error.winerror = 32
                raise error
            return real_replace(source, destination)
        with patch('core.atomic_status.os.replace', side_effect=sharing_once):
            self.assertTrue(runtime.submit(frame))
            runtime.session_end({'state': 'COMPLETED'})
            runtime.close()
        session = next((folder/'sessions').iterdir())
        timing = json.loads((session/'timing_diagnostics.json').read_text(encoding='utf-8'))
        global_path = timing['atomic_publication']['GLOBAL_ACTIVE_STATUS']
        session_path = timing['atomic_publication']['SESSION_LATEST_STATUS']
        self.assertEqual(global_path['total_retries'], 1)
        self.assertEqual(global_path['publications_with_retry'], 1)
        self.assertEqual(global_path['errors'][0]['winerror'], 32)
        self.assertEqual(global_path['errors'][0]['runtime_session_id'],
                         runtime.runtime_session_id)
        self.assertEqual(global_path['errors'][0]['vision_session_id'],
                         frame['vision_session_id'])
        self.assertEqual(session_path['total_retries'], 0)
        self.assertEqual(session_path['errors'], [])

    def test_one_job_slow_status_fsync_is_coalesced_without_losing_snapshots(self):
        frames = live_frames()[:15]
        folder = Path('.runtime/canonical_runtime/tests')/uuid4().hex
        runtime = CanonicalRuntime(runtime_root=folder, capacity=8, plc_polling=False,
                                   routine_publish_interval_seconds=.5)
        real_fsync = os.fsync
        def slow_fsync(fd):
            time.sleep(.12)
            return real_fsync(fd)
        with patch('core.atomic_status.os.fsync', side_effect=slow_fsync):
            accepted = []
            for frame in frames:
                accepted.append(runtime.submit(frame))
                time.sleep(.1)
            runtime.session_end({'state': 'COMPLETED'})
            runtime.close()
        self.assertTrue(all(accepted))
        status = runtime.latest()
        self.assertEqual(status['transport']['overflow_count'], 0)
        self.assertGreater(status['transport']['routine_publications_skipped'], 0)
        self.assertEqual(status['camera']['processed_frames'], len(frames))
        session = next((folder/'sessions').iterdir())
        timing = json.loads((session/'timing_diagnostics.json').read_text(encoding='utf-8'))
        per_frame = timing['atomic_publication']['GLOBAL_ACTIVE_STATUS'][
            'publication_reasons'].get('PER_FRAME_ROUTINE', 0)
        self.assertGreater(per_frame, 0)
        self.assertLess(per_frame, len(frames))
        self.assertFalse(status['safety']['plc_write_performed'])
        self.assertFalse(status['safety']['motion_command_created'])


if __name__ == '__main__':
    unittest.main()
