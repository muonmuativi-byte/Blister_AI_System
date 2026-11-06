"""Phase09C offline gateway tests. Socket and physical outputs are forbidden."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import uuid4

from gateway.job_gateway import LifecycleLedger, MailboxWriterOwner, OfflineJobGateway
from gateway.plc.result_mailbox import MailboxWriter, Sender, TX
from gateway.plc.result_mailbox_sim import SimulatedMailbox
from scripts.result_handoff_demo import fixture
from scripts.phase09c_gateway import main as gateway_main, run as run_gateway


ROOT = Path('.runtime/phase09c/tests')


class GatewayTests(unittest.TestCase):
    def setUp(self):
        ROOT.mkdir(parents=True, exist_ok=True)
        self.root = ROOT/uuid4().hex; self.root.mkdir()
        guard = patch('socket.socket', side_effect=AssertionError('NO HARDWARE'))
        guard.start(); self.addCleanup(guard.stop)

    def gateway(self, *, plc_capacity=4, pc_capacity=8, clock=None, exchange=None):
        plc = exchange or SimulatedMailbox(capacity=plc_capacity)
        sender = Sender(MailboxWriter(plc, 'SIMULATED'), self.root/'sender.jsonl',
                        queue_capacity=pc_capacity, clock=clock or (lambda: plc.now))
        ledger = LifecycleLedger(self.root/'lifecycle.jsonl')
        owner = MailboxWriterOwner(self.root/'writer.lock')
        gateway = OfflineJobGateway(sender, ledger, owner, queue_capacity=pc_capacity,
                                    clock=clock or (lambda: plc.now))
        return plc, sender, ledger, owner, gateway

    def live_candidate(self):
        path = Path('.runtime/phase09b3/final/live/job_candidates.jsonl')
        return json.loads(path.read_text(encoding='utf-8').splitlines()[0])

    def test_real_candidate_recorded_but_never_queued_or_encoded(self):
        plc, sender, ledger, owner, gateway = self.gateway()
        result = gateway.ingest_candidate(self.live_candidate())
        self.assertEqual(result['state'], 'CANDIDATE')
        self.assertFalse(result['queued'])
        self.assertFalse(result['mailbox_called'])
        self.assertEqual(plc.packets, [])
        self.assertIn('V2_ACCEPTS_SIMULATED_TEST_ONLY', result['admission']['reasons'])
        self.assertEqual(ledger.current[result['identity_key']], 'CANDIDATE')

    def test_candidate_duplicate_and_conflict(self):
        _, _, ledger, _, gateway = self.gateway()
        candidate = self.live_candidate()
        gateway.ingest_candidate(candidate)
        self.assertEqual(gateway.ingest_candidate(candidate)['status'], 'DUPLICATE_CANDIDATE')
        changed = dict(candidate); changed['confidence'] += .001
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            gateway.ingest_candidate(changed)
        LifecycleLedger(ledger.path)  # hash-chain reload passes

    def test_ten_test_receipts_with_independent_capacity(self):
        plc, _, ledger, owner, gateway = self.gateway(plc_capacity=10, pc_capacity=10)
        for i in range(10):
            self.assertTrue(gateway.enqueue_test(fixture(('OK','MISSING','BROKEN','WRONG_MODEL')[i % 4], i))['queued'])
        with owner:
            results = [gateway.drain_one() for _ in range(10)]
        self.assertEqual([r['status'] for r in results], ['MAILBOX_ACKED']*10)
        self.assertEqual(plc.accepted_count, 10)
        self.assertEqual(len(gateway.pending), 0)
        self.assertTrue(all(state == 'MAILBOX_ACKED' for state in ledger.current.values()))
        self.assertFalse(any(e['state'] in ('PLC_JOB_ACTIVE','MOTION_DONE','JOB_DONE') for e in ledger.events))

    def test_receiver_cache_four_is_not_pc_queue(self):
        plc, _, ledger, owner, gateway = self.gateway(plc_capacity=4, pc_capacity=8)
        for i in range(6):
            gateway.enqueue_test(fixture(('OK','MISSING','BROKEN','WRONG_MODEL')[i % 4], i))
        with owner:
            first = [gateway.drain_one() for _ in range(4)]
            fifth = gateway.drain_one()
        self.assertEqual([r['status'] for r in first], ['MAILBOX_ACKED']*4)
        self.assertEqual(fifth['status'], 'BACKPRESSURE')
        self.assertEqual(fifth['sender_result']['ack_status'], 'QUEUE_FULL')
        self.assertEqual((plc.accepted_count, len(gateway.pending)), (4, 2))
        self.assertEqual(list(ledger.current.values()).count('QUEUED'), 2)

    def test_not_ready_and_pc_queue_full_preserve_pending(self):
        plc, _, _, owner, gateway = self.gateway(pc_capacity=2)
        gateway.enqueue_test(fixture('OK', 0)); gateway.enqueue_test(fixture('MISSING', 1))
        self.assertEqual(gateway.enqueue_test(fixture('BROKEN', 2))['status'], 'PC_QUEUE_FULL')
        plc.ready = False
        with owner:
            result = gateway.drain_one()
        self.assertEqual(result['status'], 'BACKPRESSURE')
        self.assertEqual(len(gateway.pending), 2)
        self.assertEqual(plc.accepted_count, 0)

    def test_queue_expiry_does_not_become_done(self):
        now = [0.]
        plc, _, ledger, owner, gateway = self.gateway(clock=lambda: now[0])
        gateway.enqueue_test(fixture('BROKEN'), max_age_s=2)
        now[0] = 3
        with owner:
            result = gateway.drain_one()
        self.assertEqual(result['state'], 'EXPIRED')
        self.assertNotIn('JOB_DONE', ledger.current.values())
        self.assertEqual(plc.accepted_count, 0)
        for bad in (0, -1, float('nan'), float('inf'), True, '2'):
            with self.assertRaises(ValueError):
                gateway.enqueue_test(fixture('OK', 9), max_age_s=bad)

    def test_invalid_class_is_ineligible_before_sender(self):
        plc, _, ledger, _, gateway = self.gateway()
        result = gateway.enqueue_test(fixture('UNKNOWN'))
        self.assertEqual(result['state'], 'INELIGIBLE')
        self.assertEqual(plc.packets, [])
        self.assertEqual(list(ledger.current.values()), ['INELIGIBLE'])

    def test_ok_and_ng_ack_are_receipt_only(self):
        _, _, ledger, owner, gateway = self.gateway()
        gateway.enqueue_test(fixture('OK', 0)); gateway.enqueue_test(fixture('BROKEN', 1))
        with owner:
            a, b = gateway.drain_one(), gateway.drain_one()
        self.assertFalse(a['motion_done']); self.assertFalse(a['job_done'])
        self.assertFalse(b['motion_done']); self.assertFalse(b['job_done'])
        with self.assertRaises(PermissionError): gateway.record_bridge_state('JOB_DONE')
        self.assertFalse(any(e['event'] == 'SIM_MOTION_REQUEST' for e in ledger.events))

    def test_writer_owner_required_and_exclusive(self):
        _, _, _, owner, gateway = self.gateway()
        gateway.enqueue_test(fixture('OK'))
        with self.assertRaises(PermissionError): gateway.drain_one()
        other = MailboxWriterOwner(owner.path)
        with owner:
            with self.assertRaises(RuntimeError): other.__enter__()
            self.assertEqual(gateway.drain_one()['state'], 'MAILBOX_ACKED')

    def test_lost_ack_reconcile_same_sequence(self):
        plc = SimulatedMailbox()
        class LoseAckAfterCommit:
            simulation_only = True
            def __call__(self, packet):
                response = plc(packet)
                command = packet[11:15]
                address = int.from_bytes(packet[15:18], 'little')
                if command == bytes.fromhex('01 14 00 00') and address == TX+63 and plc.words[63]:
                    plc.drop_ack = True
                return response
        _, sender, ledger, owner, gateway = self.gateway(exchange=LoseAckAfterCommit(), clock=lambda: plc.now)
        gateway.enqueue_test(fixture('MISSING'))
        with owner:
            unknown = gateway.drain_one()
        self.assertEqual(unknown['state'], 'SENT')
        self.assertEqual(plc.accepted_count, 1)
        self.assertEqual(len(gateway.uncertain), 1)
        plc.drop_ack = False
        with owner:
            resolved = gateway.reconcile(unknown['sequence'])
        self.assertEqual(resolved['state'], 'MAILBOX_ACKED')
        self.assertEqual(plc.accepted_count, 1)
        self.assertNotIn('JOB_DONE', ledger.current.values())

    def test_epoch_rotation_after_unknown_never_replays(self):
        plc = SimulatedMailbox()
        class LoseAckAfterCommit:
            simulation_only = True
            def __call__(self, packet):
                response = plc(packet)
                if packet[11:15] == bytes.fromhex('01 14 00 00') and int.from_bytes(packet[15:18], 'little') == TX+63 and plc.words[63]:
                    plc.drop_ack = True
                return response
        _, _, ledger, owner, gateway = self.gateway(exchange=LoseAckAfterCommit(), clock=lambda: plc.now)
        gateway.enqueue_test(fixture('WRONG_MODEL'))
        with owner:
            unknown = gateway.drain_one()
        plc.reset(); plc.drop_ack = False
        with owner:
            result = gateway.reconcile(unknown['sequence'])
        self.assertEqual(result['status'], 'FAILED_UNKNOWN_AFTER_RESET')
        self.assertEqual(len(plc.queue), 0)
        self.assertEqual(list(ledger.current.values()), ['FAILED'])

    def test_restart_recovers_queued_order_without_new_identity(self):
        plc, sender, ledger, owner, gateway = self.gateway()
        gateway.enqueue_test(fixture('MISSING', 0)); gateway.enqueue_test(fixture('BROKEN', 1))
        restarted_sender = Sender(MailboxWriter(plc, 'SIMULATED'), sender.path, clock=lambda: plc.now)
        restarted_ledger = LifecycleLedger(ledger.path)
        restarted_owner = MailboxWriterOwner(owner.path)
        restarted = OfflineJobGateway(restarted_sender, restarted_ledger, restarted_owner,
                                      queue_capacity=8, clock=lambda: plc.now)
        self.assertEqual([x['record']['quality_label'] for x in restarted.pending], ['MISSING','BROKEN'])
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            OfflineJobGateway(restarted_sender, restarted_ledger, restarted_owner,
                              queue_capacity=1, clock=lambda: plc.now)
        with restarted_owner:
            self.assertEqual(restarted.drain_one()['state'], 'MAILBOX_ACKED')
        self.assertEqual(plc.accepted_count, 1)

    def test_restart_recovers_uncertain_for_reconcile_only(self):
        plc = SimulatedMailbox()
        class LoseAckAfterCommit:
            simulation_only = True
            def __call__(self, packet):
                response = plc(packet)
                if packet[11:15] == bytes.fromhex('01 14 00 00') and int.from_bytes(packet[15:18], 'little') == TX+63 and plc.words[63]:
                    plc.drop_ack = True
                return response
        exchange = LoseAckAfterCommit()
        _, sender, ledger, owner, gateway = self.gateway(exchange=exchange, clock=lambda: plc.now)
        gateway.enqueue_test(fixture('MISSING'))
        with owner:
            unknown = gateway.drain_one()
        restarted_sender = Sender(MailboxWriter(exchange, 'SIMULATED'), sender.path, clock=lambda: plc.now)
        restarted_ledger = LifecycleLedger(ledger.path)
        restarted_owner = MailboxWriterOwner(owner.path)
        restarted = OfflineJobGateway(restarted_sender, restarted_ledger, restarted_owner,
                                      queue_capacity=8, clock=lambda: plc.now)
        self.assertEqual(list(restarted.uncertain), [unknown['sequence']])
        with self.assertRaises(PermissionError):
            restarted.reconcile(unknown['sequence'])
        plc.drop_ack = False
        with restarted_owner:
            self.assertEqual(restarted.reconcile(unknown['sequence'])['state'], 'MAILBOX_ACKED')
        self.assertEqual(plc.accepted_count, 1)

    def test_ledger_tamper_refused(self):
        _, _, ledger, _, gateway = self.gateway()
        gateway.ingest_candidate(self.live_candidate())
        text = ledger.path.read_text(encoding='utf-8').replace('CANDIDATE_RECORDED', 'ALTERED', 1)
        ledger.path.write_text(text, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'modified'):
            LifecycleLedger(ledger.path)

    def test_offline_cli_real_blocked_test_receipts_separate(self):
        output = self.root/'run'
        report = run_gateway(output,
            candidate_jsonl=Path('.runtime/phase09b3/final/live/job_candidates.jsonl'),
            simulate_test=6, pc_capacity=8, receiver_capacity=4)
        self.assertEqual(report['real_candidates_recorded'], 1)
        self.assertEqual(report['real_candidates_queued'], 0)
        self.assertEqual(report['simulated_test_mailbox_acked'], 4)
        self.assertEqual(report['pc_pending'], 2)
        self.assertEqual(report['source2'], 'BLOCKED_V2_TEST_ONLY')
        self.assertEqual(report['job_done'], 'UNKNOWN')
        self.assertTrue((output/'lifecycle.jsonl').is_file())

    def test_cli_default_is_dry_run(self):
        self.assertEqual(gateway_main([]), 0)


if __name__ == '__main__':
    unittest.main()
