"""Run: python -m unittest -v test_bridge_reference_model.py (OFFLINE ONLY)."""
import unittest
from pathlib import Path
from bridge_reference_model import OfflineBridge, check_envelope, crc_words, load_vectors

V = load_vectors(Path(__file__).with_name('MAILBOX_V1_6.csv'))

def fixture(name):
    t,a=V[name]
    return list(t),list(a)


def rebuild_crc(tx, ack):
    x=crc_words(tx[:61]);tx[61]=x&65535;tx[62]=x>>16
    ack[10]=x&65535;ack[11]=x>>16
    z=crc_words(ack[:14]);ack[14]=z&65535;ack[15]=z>>16


class ReferenceTests(unittest.TestCase):
    def test_all_csv_vectors_crc_and_ack(self):
        for name in V:
            with self.subTest(name=name):self.assertEqual(check_envelope(*fixture(name)),'MATCH')
    def test_phase09a_isolation_is_separate(self):
        bridge=OfflineBridge()
        self.assertEqual(bridge.ingest(*fixture('Seq101')),'RECEIPT_ONLY_NO_AUTO')
        self.assertEqual(bridge.dispatch(),'NO_DISPATCH')
    def test_original_fixture_class_sequence(self):
        self.assertEqual([V[x][0][10] for x in V], [1,2,3,4])
    def test_duplicate_exact_same_payload_does_not_queue_twice(self):
        b=OfflineBridge(isolated_simulator=True)
        self.assertEqual(b.ingest(*fixture('Seq102')),'SIM_JOB_QUEUED')
        self.assertEqual(b.ingest(*fixture('Seq102')),'DUPLICATE_NO_NEW_JOB')
        self.assertEqual(len(b.queue),1)
    def test_seq_conflict(self):
        b=OfflineBridge(isolated_simulator=True)
        b.ingest(*fixture('Seq102'))
        t,a=fixture('Seq102');t[10]=4;rebuild_crc(t,a)
        self.assertEqual(b.ingest(t,a),'SEQUENCE_CONFLICT')
    def test_identity_collision_even_new_sequence(self):
        b=OfflineBridge(isolated_simulator=True)
        b.ingest(*fixture('Seq101'))
        t,a=fixture('Seq102');t[32:40]=fixture('Seq101')[0][32:40];rebuild_crc(t,a)
        self.assertEqual(b.ingest(t,a),'IDENTITY_DUPLICATE')
    def test_busy_preserves_active_job_and_second_queue(self):
        b=OfflineBridge(isolated_simulator=True)
        b.ingest(*fixture('Seq102'));b.ingest(*fixture('Seq103'))
        self.assertEqual(b.dispatch(),'SIM_MOTION_REQUEST')
        self.assertEqual(b.dispatch(),'NO_DISPATCH')
        self.assertEqual(b.active.seq,102)
        self.assertEqual(len(b.queue),1)
    def test_ack_does_not_equal_job_done(self):
        b=OfflineBridge(isolated_simulator=True)
        self.assertEqual(b.ingest(*fixture('Seq102')),'SIM_JOB_QUEUED')
        self.assertFalse(any(e[0]=='JOB_DONE_SIM' for e in b.events))
        self.assertEqual(b.dispatch(),'SIM_MOTION_REQUEST')
        self.assertFalse(any(e[0]=='JOB_DONE_SIM' for e in b.events))
        self.assertEqual(b.signal_simulated_motion_done(102),'JOB_DONE_SIM')
    def test_ok_does_not_request_pick(self):
        b=OfflineBridge(isolated_simulator=True)
        b.ingest(*fixture('Seq101'))
        self.assertEqual(b.dispatch(),'BYPASS_OK_NO_PICK')
        self.assertFalse(any(e[0]=='SIM_MOTION_REQUEST' for e in b.events))
    def test_queue_full(self):
        b=OfflineBridge(isolated_simulator=True,max_jobs=2)
        b.ingest(*fixture('Seq101'));b.ingest(*fixture('Seq102'))
        self.assertEqual(b.ingest(*fixture('Seq103')),'JOB_QUEUE_FULL')
    def test_timeout_locks_future_sim_dispatch(self):
        b=OfflineBridge(isolated_simulator=True,timeout_ticks=2)
        b.ingest(*fixture('Seq102'));b.dispatch()
        self.assertEqual(b.tick(),'ACTIVE')
        self.assertEqual(b.tick(),'FAULT_LOCKED')
        self.assertEqual(b.signal_simulated_motion_done(102),'IGNORED_NO_MATCHING_ACTIVE')
        self.assertEqual(b.dispatch(),'NO_DISPATCH')
    def test_reset_does_not_replay_old_receipt(self):
        b=OfflineBridge(isolated_simulator=True)
        b.ingest(*fixture('Seq102'));b.dispatch();b.reset_without_replay()
        self.assertEqual(b.ingest(*fixture('Seq102')),'DUPLICATE_NO_NEW_JOB')
        self.assertEqual(b.dispatch(),'NO_DISPATCH')
    def test_corrupt_tx_crc_is_rejected(self):
        b=OfflineBridge(isolated_simulator=True);t,a=fixture('Seq101');t[10]=3
        self.assertEqual(b.ingest(t,a),'BAD_TX_CRC')
    def test_corrupt_ack_crc_is_rejected(self):
        b=OfflineBridge(isolated_simulator=True);t,a=fixture('Seq101');a[3]=2
        self.assertEqual(b.ingest(t,a),'BAD_ACK_CRC_OR_SCHEMA')
    def test_source2_no_live_ai_authorization(self):
        b=OfflineBridge(isolated_simulator=True);t,a=fixture('Seq101');t[3]=2;rebuild_crc(t,a)
        self.assertEqual(b.ingest(t,a),'TEST_SCHEMA_OR_VALIDITY_REJECTED')
    def test_stale_ack_rejected(self):
        b=OfflineBridge(isolated_simulator=True);t,a=fixture('Seq101');a[8]=102;z=crc_words(a[:14]);a[14]=z&65535;a[15]=z>>16
        self.assertEqual(b.ingest(t,a),'ACK_NOT_MATCHING_TX')
    def test_wrong_identity_epoch_rejected(self):
        b=OfflineBridge(isolated_simulator=True);t,a=fixture('Seq101');a[4]=2;z=crc_words(a[:14]);a[14]=z&65535;a[15]=z>>16
        self.assertEqual(b.ingest(t,a),'EPOCH_MISMATCH')

if __name__=='__main__':unittest.main()
