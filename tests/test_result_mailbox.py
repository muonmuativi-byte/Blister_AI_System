"""Offline byte-level PC -> simulated MC/Ladder -> ACK -> durable journal."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import uuid4
from gateway.plc.result_mailbox import *
from gateway.plc.result_mailbox_sim import SimulatedMailbox
from gateway.plc.mc_udp import build_mailbox_frame,parse_mailbox_response,MCReadError
from scripts.result_handoff_demo import fixture


class MailboxTests(unittest.TestCase):
    def setUp(self):
        guard=patch('socket.socket',side_effect=AssertionError('NO HARDWARE'))
        guard.start();self.addCleanup(guard.stop)
        self.root=Path('.runtime/result_handoff/offline-tests')/('SIMULATED-'+uuid4().hex)
        self.root.mkdir(parents=True)
        self.plc=SimulatedMailbox();self.writer=MailboxWriter(self.plc,'SIMULATED')
        self.sender=Sender(self.writer,self.root/'journal.jsonl',clock=lambda:self.plc.now)

    def send(self,label='OK',index=0,generation='g1'):
        self.sender.enqueue(fixture(label,index,generation));return self.sender.drain_one()

    def words(self,seq=1):
        return encode_record(fixture('OK'),seq,self.plc.epoch,self.plc.lease)

    def stage(self,w):
        self.writer.write(TX+63,[0]);self.writer.write(TX,w[:63]);self.writer.write(TX+63,w[63:])

    def test_default_dry_run_and_live_denied(self):
        self.assertIsInstance(MailboxWriter().write(TX,[0]),bytes)
        with self.assertRaises(PermissionError):MailboxWriter(self.plc,'LIVE')
        with self.assertRaises(PermissionError):Sender(MailboxWriter(),self.root/'no.jsonl')

    def test_four_labels_different_uids_generation_and_journal(self):
        for i,label in enumerate(('OK','MISSING','BROKEN','WRONG_MODEL')):
            self.assertEqual(self.send(label,i,'g2' if i==3 else 'g1')['state'],'DELIVERED')
        self.assertEqual([r['quality_code'] for r in self.plc.queue],[1,2,3,4])
        entries=[json.loads(s) for s in self.sender.path.read_text().splitlines()]
        self.assertEqual([r['sequence'] for r in entries if r['state']=='DELIVERED'],[1,2,3,4])
        self.assertTrue(all(not e['machine_ready'] for e in entries))

    def test_unknown_rejected(self):
        r=self.send('UNKNOWN');self.assertEqual(r['ack_status'],'UNKNOWN_REJECTED')
        self.assertEqual(self.plc.accepted_count,0)

    def test_v2_counts_and_invalid_coordinates(self):
        r=fixture('WRONG_MODEL');r.update(pocket_ok=7,pocket_empty=0,pocket_wrong=3)
        w=encode_record(r,101,1,1)
        self.assertEqual(w[46:49],[7,0,3]);self.assertEqual(w[49:61],[0]*9+[1,0,0])
        self.assertEqual(self.words()[46:49],[65535]*3)
        self.stage(w);self.assertEqual(self.plc.accepted_count,1)
        self.assertEqual(self.plc.queue[0]['words'],w)
        self.plc.words[46]=99
        self.assertEqual(self.plc.queue[0]['words'][46],7)
        for key,value in [('pocket_ok',65535),('pocket_empty',-1),('board_xy_mm',[1,2]),
                          ('machine_xy_mm',[0,0]),('roi_valid',True),('time_sync_valid',True)]:
            bad=fixture('OK');bad[key]=value
            with self.assertRaises(ValueError):encode_record(bad,1,1,1)

    def test_v1_and_forged_validity_rejected(self):
        for offset,value in [(1,1),(49,1),(58,2),(59,1),(60,1)]:
            self.plc=SimulatedMailbox();self.writer=MailboxWriter(self.plc,'SIMULATED')
            w=self.words();w[offset]=value;put32(w,61,crc(w[:61]));self.stage(w)
            self.assertEqual(self.plc.status,STATUS['INVALID_TEST_RECORD'])
            self.assertEqual(self.plc.accepted_count,0)

    def test_local_isolation_required_independent_of_pc_test_flag(self):
        self.plc.local_test_isolation=False
        self.stage(self.words());self.assertEqual(self.plc.status,STATUS['NOT_READY'])
        self.assertEqual(self.plc.queue,[])
        self.plc.reset();self.assertFalse(self.plc.local_test_isolation)

    def test_bad_checksum_and_sequence_copy(self):
        for offset in (61,44):
            w=self.words();w[offset]^=1;self.stage(w)
            self.assertEqual(self.plc.status,STATUS['INCOMPLETE'])
            self.assertEqual(self.plc.accepted_count,0)

    def test_real_vision_record_rejected(self):
        r=fixture('OK');r['source_mode']='REAL'
        with self.assertRaises(ValueError):encode_record(r,1,1,1)

    def test_exact_wire_command_address_endianness(self):
        packet=MailboxWriter().write(TX,[0x1234,0xFEDC])
        self.assertEqual(packet[11:15],bytes.fromhex('01 14 00 00'))
        self.assertEqual(packet[15:21],bytes.fromhex('e8 03 00 a8 02 00'))
        self.assertEqual(packet[21:],bytes.fromhex('34 12 dc fe'))
        w=self.words(0x10002);self.assertEqual(w[4:6],[2,1])

    def test_allowlist_invalid_device_and_cross_boundary(self):
        for address in (400,30,570,ACK,TX-1,'Y8E'):
            with self.assertRaises(ValueError):self.writer.write(address,[0])
        with self.assertRaises(ValueError):self.writer.write(TX+63,[0,0])
        with self.assertRaises(ValueError):self.writer.write(TX,[65536])

    def test_disabled_write_returns_endcode_not_delivery(self):
        self.plc.write_enabled=False;r=self.send()
        self.assertNotEqual(r['state'],'DELIVERED');self.assertEqual(self.plc.accepted_count,0)

    def test_timeout_after_acceptance_retry_no_double_count(self):
        self.plc.drop_commit_response_once=True
        self.assertEqual(self.send()['state'],'DELIVERED')
        self.assertEqual(self.plc.accepted_count,1)
        self.assertTrue(any(e['state']=='RETRY_PENDING' for e in self.sender.history))

    def test_missing_ack_and_restart_reconciles(self):
        w=self.words();self.sender.log('PREPARED',1,words=w,record=fixture('OK'),accepted_count_before=0)
        self.stage(w);self.plc.drop_ack=True
        r=self.sender.transmit(w);self.assertEqual(r['state'],'UNKNOWN_ACK_TIMEOUT')
        restarted=Sender(self.writer,self.sender.path)
        restarted.enqueue(fixture('OK',2));self.assertEqual(restarted.drain_one()['state'],'BLOCKED_PENDING_TRANSACTION')
        self.plc.drop_ack=False
        self.assertEqual(restarted.recover(1)['state'],'DELIVERED')
        self.assertEqual(self.plc.accepted_count,1)

    def test_duplicate_sequence_same_payload_and_conflict(self):
        w=self.words();self.stage(w);self.stage(w)
        self.assertEqual(self.plc.status,STATUS['DUPLICATE_ACCEPTED'])
        self.assertEqual(self.plc.accepted_count,1)
        w[10]=2;put32(w,61,crc(w[:61]));self.stage(w)
        self.assertEqual(self.plc.status,STATUS['SEQUENCE_CONFLICT'])

    def test_same_object_new_sequence_rejected_new_generation_distinct(self):
        self.send();self.assertEqual(self.send()['ack_status'],'DUPLICATE_OBJECT')
        self.assertEqual(self.send(generation='new')['state'],'DELIVERED')

    def test_stale_pc_queue_and_plc_lease(self):
        self.sender.enqueue(fixture('OK'));self.plc.now=3
        self.assertEqual(self.sender.drain_one()['state'],'STALE')
        w=self.words();self.stage(w);self.assertEqual(self.plc.status,STATUS['STALE'])

    def test_not_ready_and_queue_full(self):
        self.plc.ready=False;self.assertEqual(self.send()['state'],'NOT_READY')
        self.plc.ready=True;self.plc.capacity=0
        self.assertEqual(self.send()['ack_status'],'QUEUE_FULL')
        self.sender.capacity=0;self.assertEqual(self.sender.enqueue(fixture('OK'))['state'],'QUEUE_FULL')

    def test_plc_reset_no_automatic_replay(self):
        w=self.words();self.sender.log('PREPARED',1,words=w,record=fixture('OK'))
        self.plc.reset()
        self.assertEqual(self.sender.recover(1)['state'],'UNKNOWN_PLC_RESET')
        self.assertEqual(self.plc.accepted_count,0)

    def test_incomplete_payload_or_no_commit_never_accepted(self):
        w=self.words();self.writer.write(TX,w[:63])
        self.assertEqual(self.plc.accepted_count,0)
        self.plc.words[32]^=1;self.writer.write(TX+63,w[63:])
        self.assertEqual(self.plc.status,STATUS['INCOMPLETE'])
        self.assertEqual(self.plc.accepted_count,0)

    def test_snapshot_must_be_stable_across_scans(self):
        self.plc.words=self.words();self.plc.scan();self.assertEqual(self.plc.accepted_count,0)
        self.plc.words[10]=2;put32(self.plc.words,61,crc(self.plc.words[:61]))
        self.plc.scan();self.assertEqual(self.plc.accepted_count,0)
        self.plc.scan();self.assertEqual(self.plc.accepted_count,1)

    def test_malformed_or_torn_ack_rejected(self):
        with self.assertRaises(MCReadError):parse_mailbox_response(b'bad',write=True)
        original=self.plc.ack_words
        def bad():
            w=original();w[8]^=1;return w
        self.plc.ack_words=bad
        with self.assertRaises(ValueError):self.writer.read_ack()

    def test_mc_success_is_not_ladder_delivery(self):
        w=self.words();self.writer.write(TX,w[:63])
        ack=self.writer.read_ack()
        self.assertEqual(get32(ack,8),0);self.assertEqual(self.plc.accepted_count,0)

    def test_truncated_journal_restart_refuses(self):
        self.sender.path.write_text('{broken')
        with self.assertRaises(json.JSONDecodeError):Sender(self.writer,self.sender.path)

    def test_network_failure_preflight_has_no_write(self):
        with patch.object(self.writer,'read_ack',side_effect=ConnectionResetError('SIMULATED network')):
            r=self.send()
        self.assertEqual(r['state'],'UNKNOWN_PREFLIGHT_ACK')
        self.assertEqual(self.plc.packets,[])

    def test_mode_changes_after_staging_and_reordered_commit_rejected(self):
        w=self.words();self.writer.write(TX+63,w[63:])
        self.assertEqual(self.plc.accepted_count,0)
        self.plc.ready=False;self.stage(w)
        self.assertEqual(self.plc.status,STATUS['NOT_READY'])
        self.assertEqual(self.plc.accepted_count,0)

    def test_changed_epoch_rejects_delayed_old_datagrams(self):
        w=self.words();self.plc.reset();self.stage(w)
        self.assertEqual(self.plc.status,STATUS['EPOCH_MISMATCH'])
        self.assertEqual(self.plc.accepted_count,0)

    def test_crc_valid_ack_with_unknown_enum_denied_before_write(self):
        original=self.plc.ack_words
        for offset,value in ((2,2),(3,65535)):
            def bad():
                w=original();w[offset]=value;put32(w,14,crc(w[:14]));return w
            self.plc.ack_words=bad
            self.assertEqual(self.send()['state'],'UNKNOWN_PREFLIGHT_ACK')
        self.assertFalse(any(bytes.fromhex(p)[11:13]==b'\x01\x14' for p in self.plc.packets))

    def test_echo_sequence_crc_with_idle_is_not_terminal_ack(self):
        original=self.plc.ack_words
        def echo_only():
            w=original();w[3]=STATUS['IDLE'];put32(w,14,crc(w[:14]));return w
        self.plc.ack_words=echo_only
        self.assertEqual(self.send()['state'],'UNKNOWN_ACK_NOT_TERMINAL')
        self.assertEqual(self.send(index=2)['state'],'BLOCKED_PENDING_TRANSACTION')

    def test_accepted_ack_requires_exact_count_increment(self):
        original=self.plc.ack_words
        def bad_count():
            w=original();put32(w,12,0);put32(w,14,crc(w[:14]));return w
        self.plc.ack_words=bad_count
        self.assertEqual(self.send()['state'],'UNKNOWN_ACK_ACCEPTED_COUNT')
        self.assertEqual(self.plc.accepted_count,1)

    def test_legacy_journal_without_count_baseline_cannot_claim_delivery(self):
        w=self.words();self.sender.log('PREPARED',1,words=w,record=fixture('OK'))
        self.stage(w)
        self.assertEqual(self.sender.recover(1)['state'],'UNKNOWN_ACK_ACCEPTED_COUNT')

    def test_handoff_markdown_ack_without_crc_fails(self):
        def echo_without_crc():
            return [MAGIC,VERSION,1,0]+[0]*12
        self.plc.ack_words=echo_without_crc
        self.assertEqual(self.send()['state'],'UNKNOWN_PREFLIGHT_ACK')
        self.assertEqual(self.plc.accepted_count,0)


if __name__=='__main__':unittest.main()
