"""Pure offline checks for the reviewed Source 2 Mailbox V2 envelope."""
import socket
import struct
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from gateway.plc.auto_executor_v3 import map_quality_to_executor
from gateway.job_gateway import MailboxWriterOwner, OneJobProductionSender
from gateway.plc.production_authority import AuthorityAudit
from gateway.plc.result_mailbox import (MAGIC, VERSION, MailboxWriter, crc,
                                        encode_production_record, get32)


class Source2ProductionContractTests(unittest.TestCase):
    def setUp(self):
        guard = patch.object(socket, 'socket', side_effect=AssertionError('NO HARDWARE'))
        guard.start(); self.addCleanup(guard.stop)
        self.ids = [uuid4(), uuid4(), uuid4()]

    def record(self, label='MISSING', quality_code=2):
        mapped = map_quality_to_executor(dict(
            quality_label=label, class_code=quality_code, quality_valid=True,
            recipe_approval_status='APPROVED', wrong_model_semantics='OPERATOR_VALIDATED'))
        self.assertTrue(mapped['valid'])
        return dict(
            job_id='job-one',
            source_mode='REAL_LIVE', production_mode=True, quality_valid=True,
            recipe_approval_status='APPROVED', source2_contract_approved=True,
            executor_class_code=mapped['executor_class_code'], reason_code=0,
            encoder_at_capture=-1234, vision_session_id=str(self.ids[0]),
            tracking_generation=str(self.ids[1]), object_uid=str(self.ids[2]),
            handoff_timestamp_ns=123456789, pocket_ok=8, pocket_empty=2,
            pocket_wrong=0, validity_flags=0x000f,
            board_x_micrometre=12500, board_y_micrometre=-2500,
            machine_x_micrometre=15000, machine_y_micrometre=-3000,
            calibration_status_code=2, time_sync_status_code=2)

    def test_mode_source_identity_crc_epoch_lease_and_commit(self):
        words = encode_production_record(self.record(), 17, 0x10203, 0x40506)
        self.assertEqual(len(words), 64)
        self.assertEqual(words[:4], [MAGIC, VERSION, 2, 2])
        self.assertEqual(get32(words, 4), 17)
        self.assertEqual(get32(words, 6), 0x10203)
        self.assertEqual(get32(words, 8), 0x40506)
        self.assertEqual(get32(words, 44), 17)
        for offset, identity in zip((16, 24, 32), self.ids):
            self.assertEqual(words[offset:offset + 8],
                             list(struct.unpack('<8H', UUID(str(identity)).bytes)))
        self.assertEqual(get32(words, 61), crc(words[:61]))
        self.assertEqual(words[63], 18)
        self.assertEqual(get32(words, 14), (-1234) & 0xffffffff)
        self.assertEqual(get32(words, 54), 15000)
        self.assertEqual(get32(words, 56), (-3000) & 0xffffffff)

    def test_executor_numeric_class_uses_explicit_quality_mapping(self):
        expected = {'OK': 1, 'MISSING': 2, 'BROKEN': 4, 'WRONG_MODEL': 3}
        quality_codes = {'OK': 1, 'MISSING': 2, 'BROKEN': 3, 'WRONG_MODEL': 4}
        for label, executor_code in expected.items():
            record = self.record(label, quality_codes[label])
            self.assertEqual(record['executor_class_code'], executor_code)
            self.assertEqual(encode_production_record(record, 1, 2, 3)[10], executor_code)

    def test_unapproved_or_incomplete_real_record_fails_closed(self):
        mutations = (
            ('source_mode', 'REAL_REPLAY'), ('production_mode', False),
            ('quality_valid', False), ('recipe_approval_status', 'PROPOSED'),
            ('source2_contract_approved', False), ('encoder_at_capture', None),
            ('machine_x_micrometre', None))
        for key, value in mutations:
            record = self.record(); record[key] = value
            with self.assertRaises(ValueError, msg=key):
                encode_production_record(record, 1, 2, 3)
        with self.assertRaises(ValueError):
            encode_production_record(self.record(), 1, 0, 3)
        with self.assertRaises(ValueError):
            encode_production_record(self.record(), 1, 2, 0)

    def test_encoder_is_codec_only_and_live_transport_stays_disabled(self):
        encode_production_record(self.record(), 1, 2, 3)
        with self.assertRaises(PermissionError):
            MailboxWriter(mode='LIVE')

    def test_one_job_sender_uses_owner_three_writes_and_correlated_readback(self):
        record = self.record(); words = encode_production_record(record, 17, 2, 3)
        calls = []
        def exchange(frame):
            calls.append(frame)
            return b'\xd0\x00' + frame[2:7] + b'\x02\x00\x00\x00'
        root = Path('.runtime/source2-sender-tests') / uuid4().hex
        audit = AuthorityAudit(root/'audit.jsonl')
        owner = MailboxWriterOwner(root/'owner.lock')
        grant = dict(job_id='job-one', one_job=True, revoked=False,
                     operator_id='operator-1', operator_name='manager')
        authority = dict(write_authorized=True, motion_permitted=True,
                         write_identity=dict(job_id='job-one', epoch=2, lease=3))
        snapshot = dict(coherent=True, epoch=2, lease=4, active_identity=words,
                        queue_identity=None, retired_identity=None, terminal_identity=None,
                        executor=dict(executor_state=10))
        with owner, patch('gateway.job_gateway.read_reconciliation_snapshot',
                          return_value=snapshot):
            result = OneJobProductionSender(exchange, owner, audit).send_one(
                record, 17, 2, 3, authority_evaluator=lambda: authority, grant=grant)
        self.assertEqual(result['state'], 'PLC_RECEIVED_CORRELATED')
        self.assertEqual(result['write_count'], 3)
        self.assertEqual(len(calls), 3)
        self.assertEqual([row['event'] for row in audit.rows],
                         ['PRODUCTION_TX_PREPARED', 'PRODUCTION_TX_CORRELATED'])
        self.assertEqual(result['motion_done'], 'UNKNOWN')
        self.assertEqual(result['job_done'], 'UNKNOWN')

    def test_one_job_sender_blocks_before_write_and_never_retries_uncertain(self):
        record = self.record(); calls = []
        def exchange(frame):
            calls.append(frame)
            raise OSError('response lost')
        root = Path('.runtime/source2-sender-tests') / uuid4().hex
        audit = AuthorityAudit(root/'audit.jsonl'); owner = MailboxWriterOwner(root/'owner.lock')
        grant = dict(job_id='job-one', one_job=True, revoked=False,
                     operator_id='operator-1', operator_name='manager')
        with owner:
            sender = OneJobProductionSender(exchange, owner, audit)
            with self.assertRaises(PermissionError):
                sender.send_one(record, 17, 2, 3,
                    authority_evaluator=lambda: dict(write_authorized=False,
                        motion_permitted=False), grant=grant)
            self.assertEqual(calls, [])
            result = sender.send_one(record, 17, 2, 3,
                authority_evaluator=lambda: dict(write_authorized=True,
                    motion_permitted=True,
                    write_identity=dict(job_id='job-one', epoch=2, lease=3)), grant=grant)
        self.assertEqual(result['state'], 'UNCERTAIN_WRITE_RESPONSE')
        self.assertEqual(len(calls), 1)
        self.assertFalse(result['automatic_resend'])
        self.assertEqual([row['event'] for row in audit.rows],
                         ['PRODUCTION_TX_PREPARED', 'PRODUCTION_TX_UNCERTAIN'])


if __name__ == '__main__':
    unittest.main()
