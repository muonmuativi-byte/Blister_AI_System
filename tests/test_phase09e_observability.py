import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import uuid4

from backend.integration_status import load_integration_status
from gateway.plc.mc_udp import MCReadError
from scripts.phase09e_observability import Coordinator, READ_ALLOWLIST, ReadOnlyPLCWorker, read_plc


class FakeReader:
    def __init__(self, config):
        self.config = config

    def read_once(self):
        return dict(status='VALID_READ_RESPONSE', end_code='0x0000',
                    words=[0] * self.config.word_count,
                    sender={'ip': '192.168.0.10', 'port': 5040})


class FailedReader(FakeReader):
    def read_once(self):
        if self.config.device == 'D270':
            raise MCReadError('timeout', kind='TIMEOUT')
        return super().read_once()


class Phase09ETests(unittest.TestCase):
    def output(self):
        return Path('.runtime/phase09e/tests') / uuid4().hex

    def test_plc_read_uses_exact_allowlist_and_zero_epoch_is_not_ready(self):
        result = read_plc(reader_factory=FakeReader)
        self.assertEqual(result['status'], 'CONNECTED')
        self.assertEqual(result['valid_responses'], 6)
        self.assertEqual([(r['device'], r['word_count']) for r in result['rows']],
                         [(f'D{address}', count) for _, address, count in READ_ALLOWLIST])
        self.assertEqual(result['readiness'], 'NOT_READY_ZERO_EPOCH_LEASE')
        self.assertFalse(result['write_performed'])
        self.assertEqual(result['axis4_encoder']['raw_count_signed32'], 0)
        self.assertEqual(result['axis4_encoder']['source_device'], 'D400-D401')
        self.assertIsNone(result['axis4_encoder']['encoder_epoch'])

    def test_any_plc_failure_clears_all_current_values(self):
        result = read_plc(reader_factory=FailedReader)
        self.assertEqual(result['status'], 'DISCONNECTED')
        self.assertEqual(result['valid_responses'], 5)
        self.assertTrue(all(value is None for value in result['values'].values()))
        self.assertEqual(result['readiness'], 'UNAVAILABLE')
        self.assertIsNone(result['axis4_encoder'])

    def test_same_read_owner_publishes_coherent_executor_readback(self):
        snapshot = dict(coherent=True, epoch=12, lease=34,
            bridge_words=[0, 0, 0, 0, 0, 0, 0],
            executor=dict(snapshot_valid=True, build_id=20261105,
                          contract_version=3, executor_state=0,
                          executor_state_label='IDLE', telemetry_status='AVAILABLE',
                          reason_codes=['WRITE_AUTHORITY_NOT_EVALUATED']))
        with patch('scripts.phase09e_observability.read_reconciliation_snapshot',
                   return_value=snapshot):
            result = read_plc(reader_factory=FakeReader,
                              reconciliation_exchange_factory=lambda: object())
        self.assertTrue(result['live_new_ranges_read'])
        self.assertEqual(result['auto_executor']['build_id'], 20261105)
        self.assertEqual(result['auto_executor']['executor_state_label'], 'IDLE')
        self.assertEqual(result['executor_contract_evidence'], 'LIVE_SNAPSHOT_VERIFIED')
        self.assertEqual(result['readiness'], 'UNVERIFIED_AUTHORITY_GATES')
        self.assertFalse(result['write_performed'])

    def test_single_plc_worker_has_latest_slot_and_bounded_close(self):
        import time
        worker = ReadOnlyPLCWorker(.5, FakeReader)
        worker.start()
        deadline = time.monotonic() + 1
        revision, value = 0, None
        while revision == 0 and time.monotonic() < deadline:
            time.sleep(.01)
            revision, value = worker.latest()
        worker.close()
        self.assertEqual(revision, 1)
        self.assertEqual(value['status'], 'CONNECTED')

    def test_plc_read_worker_has_one_os_owner(self):
        owner = self.output()/'plc-owner.lock'
        first = ReadOnlyPLCWorker(.5, FakeReader, owner_path=owner)
        second = ReadOnlyPLCWorker(.5, FakeReader, owner_path=owner)
        first.start()
        try:
            with self.assertRaisesRegex(RuntimeError, 'already owned'):
                second.start()
        finally:
            first.close()
        third = ReadOnlyPLCWorker(.5, FakeReader, owner_path=owner)
        third.start(); third.close()

    def test_real_live_frames_deduplicate_one_uid_and_never_queue(self):
        frames = Path('.runtime/phase09b_live_observations/run-20261029T055358685286Z/vision/run-20261029T055358691798Z/frames.jsonl')
        if not frames.is_file():
            candidates = list(Path('.runtime/phase09b_live_observations/run-20261029T055358685286Z').rglob('frames.jsonl'))
            self.assertEqual(len(candidates), 1)
            frames = candidates[0]
        coordinator = Coordinator(self.output())
        for line in frames.read_text(encoding='utf-8').splitlines():
            coordinator.consume_vision(json.loads(line))
        status = coordinator.snapshot()
        self.assertEqual(status['gateway']['candidate_count'], 1)
        self.assertGreater(status['gateway']['duplicate_observations'], 0)
        self.assertEqual(status['gateway']['queue_depth'], 0)
        self.assertFalse(status['gateway']['dispatch_enabled'])
        self.assertFalse(status['safety']['plc_write_performed'])
        self.assertEqual(status['quality_recipe']['approval_status'], 'PROPOSED')

    def test_backend_status_fresh_stale_and_invalid_fail_closed(self):
        root = self.output()
        coordinator = Coordinator(root/'session')
        value = coordinator.snapshot()
        path = root/'status.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding='utf-8')
        generated = datetime.fromisoformat(value['generated_at_utc'].replace('Z', '+00:00'))
        fresh = load_integration_status(path, now=generated+timedelta(seconds=1))
        stale = load_integration_status(path, now=generated+timedelta(seconds=4))
        self.assertEqual((fresh['status'], stale['status']), ('FRESH', 'STALE'))
        value['safety']['plc_write_performed'] = True
        path.write_text(json.dumps(value), encoding='utf-8')
        invalid = load_integration_status(path, now=generated+timedelta(seconds=1))
        self.assertEqual(invalid['status'], 'INVALID')
        self.assertIsNone(invalid['integration'])

    def test_backend_binds_only_matching_fresh_launcher_session(self):
        root = self.output(); coordinator = Coordinator(root/'session')
        value = coordinator.snapshot()
        value['runtime_session_id'] = 'runtime-1'
        value['vision_session_id'] = 'vision-1'
        path = root/'status.json'; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding='utf-8')
        generated = datetime.fromisoformat(value['generated_at_utc'].replace('Z', '+00:00'))
        launcher = root/'launcher.json'
        launcher.write_text(json.dumps(dict(status='RUNNING', session_id='launcher-1',
            mode='LOCAL_REAL_ONE_JOB', requested_mode='LOCAL_REAL_ONE_JOB',
            effective_mode='LOCAL_REAL_ONE_JOB', machine_id='A001',
            updated_at_utc=generated.isoformat(), canonical_runtime_session_id='runtime-1',
            canonical_vision_session_id='vision-1')), encoding='utf-8')
        bound = load_integration_status(path, now=generated+timedelta(seconds=1),
                                        launcher_path=launcher)
        self.assertEqual(bound['session_binding']['status'], 'MATCHED')
        self.assertTrue(bound['session_binding']['matched'])
        launcher_value = json.loads(launcher.read_text(encoding='utf-8'))
        launcher_value['canonical_vision_session_id'] = 'old-vision'
        launcher.write_text(json.dumps(launcher_value), encoding='utf-8')
        mismatch = load_integration_status(path, now=generated+timedelta(seconds=1),
                                           launcher_path=launcher)
        self.assertFalse(mismatch['session_binding']['matched'])
        self.assertEqual(mismatch['session_binding']['reason'],
                         'CANONICAL_SESSION_IDENTITY_MISMATCH')

    def test_authenticated_web_route_is_registered(self):
        from backend.main import app
        self.assertEqual(str(app.url_path_for('integration_status')), '/integration/status')


if __name__ == '__main__':
    unittest.main()
