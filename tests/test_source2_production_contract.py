"""Pure offline checks for the reviewed Source 2 Mailbox V2 envelope."""
import socket
import struct
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from gateway.plc.auto_executor_v3 import map_quality_to_executor
from gateway.job_gateway import (CommissioningBitOwner, MailboxWriterOwner,
                                 OneJobProductionSender)
from gateway.plc.production_authority import AuthorityAudit
from gateway.plc.result_mailbox import (MAGIC, VERSION, MailboxWriter, crc,
                                        encode_production_record, get32, put32)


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

    def test_static_taught_point_is_source2_without_fake_vision_validity(self):
        ids=[uuid4(),uuid4(),uuid4()]
        record=dict(job_id='static-one',source_mode='STATIC_COMMISSIONING',
            commissioning_mode='MOTION_ONLY_TAUGHT_POINT',production_mode=True,
            quality_valid=False,recipe_approval_status='NOT_REQUIRED',
            source2_contract_approved=True,static_contract_approved=True,
            executor_class_code=2,reason_code=1105,encoder_at_capture=None,
            commissioning_session_id=str(ids[0]),commissioning_generation=str(ids[1]),
            commissioning_job_uid=str(ids[2]),handoff_timestamp_ns=0,
            pocket_ok=None,pocket_empty=None,pocket_wrong=None,validity_flags=0,
            board_x_micrometre=None,board_y_micrometre=None,
            machine_x_micrometre=None,machine_y_micrometre=None,
            calibration_status_code=0,time_sync_status_code=0)
        words=encode_production_record(record,2,3,4)
        self.assertEqual(words[:4],[MAGIC,VERSION,2,2])
        self.assertEqual(words[10:14],[2,0,1105,0])
        self.assertEqual(words[49],0);self.assertEqual(words[54:60],[0]*6)
        record['executor_class_code']=3
        with self.assertRaises(ValueError):encode_production_record(record,2,3,4)

    def test_static_wire_tuple_matches_current_plc_receiver_scan_contract(self):
        ids=[uuid4(),uuid4(),uuid4()]
        record=dict(job_id='static-paired',source_mode='STATIC_COMMISSIONING',
            commissioning_mode='MOTION_ONLY_TAUGHT_POINT',production_mode=True,
            quality_valid=False,recipe_approval_status='NOT_REQUIRED',
            source2_contract_approved=True,static_contract_approved=True,
            executor_class_code=2,reason_code=1105,encoder_at_capture=None,
            commissioning_session_id=str(ids[0]),commissioning_generation=str(ids[1]),
            commissioning_job_uid=str(ids[2]),handoff_timestamp_ns=0,
            pocket_ok=None,pocket_empty=None,pocket_wrong=None,validity_flags=0,
            board_x_micrometre=None,board_y_micrometre=None,
            machine_x_micrometre=None,machine_y_micrometre=None,
            calibration_status_code=0,time_sync_status_code=0)
        words=encode_production_record(record,3,4134101126,1)
        self.assertEqual(words[2:4],[2,2]);self.assertEqual(words[10:14],[2,0,1105,0])
        self.assertEqual(words[46:49],[65535]*3);self.assertEqual(words[49:61],[0]*12)
        checks=json.loads(Path(r'D:\PLC\Final_AUTO_Integration\out\FINAL_AUTO_FIRST_REAL_JOB_REGRESSION.json').read_text())
        model=checks['source2_receiver_contract']['scan_model']
        self.assertTrue(model['positive_static_accept'])
        self.assertTrue(all(model['negative_cases_block'].values()))
        self.assertEqual(model['state_walk'][-8:],
                         ['ACK','M306','QUEUE','BRIDGE','M540','M640','EXECUTOR',125])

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

    def test_one_job_sender_returns_correlated_status10_receiver_rejection(self):
        record=self.record();words=encode_production_record(record,17,2,3)
        ack=[MAGIC,VERSION,1,10]+[0]*12
        put32(ack,4,2);put32(ack,6,3);put32(ack,8,17)
        put32(ack,10,get32(words,61));put32(ack,12,0);put32(ack,14,crc(ack[:14]))
        snapshot=dict(coherent=True,epoch=2,lease=3,ack_words=ack,
            active_identity=None,queue_identity=None,retired_identity=None,
            terminal_identity=None,executor={'executor_state':0})
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='job-one',one_job=True,revoked=False,
            operator_id='operator-1',operator_name='manager')
        authority=dict(write_authorized=True,motion_permitted=True,
            write_identity=dict(job_id='job-one',epoch=2,lease=3))
        exchange=lambda frame:b'\xd0\x00'+frame[2:7]+b'\x02\x00\x00\x00'
        with owner,patch('gateway.job_gateway.read_reconciliation_snapshot',return_value=snapshot):
            result=OneJobProductionSender(exchange,owner,audit).send_one(
                record,17,2,3,authority_evaluator=lambda:authority,grant=grant)
        self.assertEqual(result['state'],'REJECTED_BY_PLC_RECEIVER')
        self.assertEqual(result['receiver_ack']['status_code'],10)
        self.assertEqual(result['motion_done'],'NOT_CLAIMED')
        self.assertEqual(audit.rows[-1]['event'],'PRODUCTION_TX_REJECTED')

    def test_recovery_owner_is_audited_one_shot_and_commits_only_after_readback(self):
        calls=[]
        def exchange(frame):
            calls.append(frame)
            return b'\xd0\x00'+frame[2:7]+b'\x02\x00\x00\x00'
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='BOOT-HOLD-310',one_job=True,revoked=False,
            operator_id='operator-1',operator_name='manager',operator_role='MANAGER')
        preflight=dict(status='EMPTY_RECONCILED',allowed=True,evidence={'snapshot':'hash'})
        after=dict(coherent=True,bridge_words=[0,0,0,0,0,0,1],epoch=9,lease=1,
            active_identity=None,queue_identity=None,quarantine_identity=None,
            terminal_identity=None,captured_at_utc='2026-11-06T00:00:00Z',
            commissioning_bits=dict(m892=False,m896=False,m897=False))
        with owner,patch('gateway.job_gateway.read_reconciliation_snapshot',return_value=after):
            result=CommissioningBitOwner(exchange,owner,audit).recover_boot_hold(preflight,grant)
        self.assertEqual(result['state'],'RECOVERY_COMMITTED')
        self.assertEqual(len(calls),2)
        self.assertEqual([row['event'] for row in audit.rows],
                         ['RECOVERY_PREPARED','RECOVERY_COMMITTED'])

    def test_epoch_bootstrap_stages_two_copies_then_one_request_and_correlates(self):
        calls=[]
        def exchange(frame):
            calls.append(frame)
            return b'\xd0\x00'+frame[2:7]+b'\x02\x00\x00\x00'
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='EPOCH-BOOTSTRAP-RESUME',one_job=True,revoked=False,
            operator_id='operator-1',operator_name='manager',operator_role='MANAGER')
        identity=dict(epoch=5,lease=1,transaction_id=6,predecessor_epoch=9,
                      allocation_event_hash='a'*64)
        after=dict(coherent=True,epoch=5,lease=1,captured_at_utc='2026-11-07T00:00:00Z',
            epoch_bootstrap=dict(status=1,request=False,accepted_epoch=5,
                                 accepted_transaction_id=6))
        with owner,patch('gateway.job_gateway.read_reconciliation_snapshot',return_value=after):
            result=CommissioningBitOwner(exchange,owner,audit).bootstrap_epoch_resume(
                {'allowed':True,'status':'BOOT_HOLD_READY','evidence':{'hash':'x'}},grant,identity)
        self.assertEqual(result['state'],'EPOCH_BOOTSTRAP_COMMITTED')
        self.assertEqual(len(calls),3)
        self.assertEqual([int.from_bytes(frame[15:18],'little') for frame in calls],[4180,4188,410])
        self.assertEqual(
            [[int.from_bytes(frame[offset:offset+2], 'little')
              for offset in range(21, 37, 2)] for frame in calls[:2]],
            [[5, 0, 1, 0, 6, 0, 9, 0]] * 2,
        )
        self.assertEqual([row['event'] for row in audit.rows],
            ['EPOCH_BOOTSTRAP_PREPARED','EPOCH_BOOTSTRAP_COMMITTED'])

    def test_epoch_bootstrap_lost_request_response_is_uncertain_without_retry(self):
        calls=[]
        def exchange(frame):
            calls.append(frame)
            if len(calls)==3: raise OSError('request response lost')
            return b'\xd0\x00'+frame[2:7]+b'\x02\x00\x00\x00'
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='EPOCH-BOOTSTRAP-RESUME',one_job=True,revoked=False,
            operator_id='operator-1',operator_name='manager',operator_role='MANAGER')
        with owner:
            result=CommissioningBitOwner(exchange,owner,audit).bootstrap_epoch_resume(
                {'allowed':True,'status':'BOOT_HOLD_READY','evidence':{}},grant,
                {'epoch':5,'lease':1,'transaction_id':6,'predecessor_epoch':9,
                 'allocation_event_hash':'a'*64})
        self.assertEqual(result['state'],'EPOCH_BOOTSTRAP_UNCERTAIN_WRITE_RESPONSE')
        self.assertEqual(len(calls),3);self.assertFalse(result['automatic_retry'])
        self.assertEqual(audit.rows[-1]['event'],'EPOCH_BOOTSTRAP_UNCERTAIN')

    def test_static_approval_owns_only_common_and_motion_only_bits(self):
        calls=[]
        def response(frame,payload=b''):
            return (b'\xd0\x00'+frame[2:7]+(len(payload)+2).to_bytes(2,'little')
                    +b'\x00\x00'+payload)
        def exchange(frame):
            calls.append(frame);address=int.from_bytes(frame[15:18],'little')
            command=frame[11:15]
            if command==bytes.fromhex('01040100') and address==1302:
                return response(frame,bytes([0x00,0x01,0x01]))
            if command==bytes.fromhex('01040100') and address==1314:
                return response(frame,bytes([0x10,0x00,0x00]))
            return response(frame)
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='static-one',authority_kind='STATIC_COMMISSIONING',
            one_job=True,revoked=False,operator_id='operator-1',operator_name='manager',
            operator_role='MANAGER',expires_at_utc='2026-11-07T06:00:00Z')
        with owner:
            result=CommissioningBitOwner(exchange,owner,audit).set_static_commissioning_approvals(
                True,grant,expected_job_id='static-one')
        self.assertEqual(result['state'],'STATIC_APPROVAL_COMMITTED')
        self.assertEqual([int.from_bytes(frame[15:18],'little') for frame in calls],
                         [1305,1307,1314,1302,1314])
        self.assertFalse(result['observed']['m1306']);self.assertFalse(result['observed']['m1319'])
        self.assertEqual([row['event'] for row in audit.rows],
                         ['STATIC_APPROVAL_PREPARED','STATIC_APPROVAL_COMMITTED'])

    def test_static_approval_lost_final_assertion_is_uncertain_without_retry(self):
        calls=[]
        def exchange(frame):
            calls.append(frame)
            if len(calls)==3: raise OSError('M1314 response lost')
            return b'\xd0\x00'+frame[2:7]+b'\x02\x00\x00\x00'
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='static-one',authority_kind='STATIC_COMMISSIONING',
            one_job=True,revoked=False,operator_id='operator-1',operator_name='manager',
            operator_role='MANAGER')
        with owner:
            result=CommissioningBitOwner(exchange,owner,audit).set_static_commissioning_approvals(
                True,grant,expected_job_id='static-one')
        self.assertEqual(result['state'],'STATIC_APPROVAL_UNCERTAIN')
        self.assertEqual(len(calls),3);self.assertFalse(result['automatic_retry'])
        self.assertEqual(audit.rows[-1]['event'],'STATIC_APPROVAL_UNCERTAIN')

    def test_static_withdrawal_uses_only_grouped_allowlisted_readback(self):
        calls=[];state={1305:True,1307:True,1314:True}
        def response(frame,payload=b''):
            return (b'\xd0\x00'+frame[2:7]+(len(payload)+2).to_bytes(2,'little')
                    +b'\x00\x00'+payload)
        def exchange(frame):
            calls.append(frame);address=int.from_bytes(frame[15:18],'little')
            command=frame[11:15]
            if command==bytes.fromhex('01140100'):
                state[address]=bool(frame[21] >> 4);return response(frame)
            if address==1302:
                return response(frame,bytes([0,state[1305],state[1307]]))
            if address==1314:
                return response(frame,bytes([0x10 if state[1314] else 0,0,0]))
            raise AssertionError('single-bit READ must not be emitted')
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='static-one',authority_kind='STATIC_COMMISSIONING',
            one_job=True,revoked=False,operator_id='operator-1',operator_name='manager',
            operator_role='MANAGER')
        with owner:
            result=CommissioningBitOwner(exchange,owner,audit).set_static_commissioning_approvals(
                False,grant,expected_job_id='static-one')
        self.assertEqual(result['state'],'STATIC_APPROVAL_WITHDRAWN')
        addresses=[int.from_bytes(frame[15:18],'little') for frame in calls]
        self.assertEqual(addresses,[1314,1314,1307,1302,1305,1302,1302,1314])
        self.assertEqual([item['group_read'] for item in result['step_readback']],
            [{'address':1314,'count':6},{'address':1302,'count':6},
             {'address':1302,'count':6}])

    def test_partial_withdrawal_resume_never_writes_m1314(self):
        calls=[];state={1305:True,1307:True,1314:False}
        def response(frame,payload=b''):
            return (b'\xd0\x00'+frame[2:7]+(len(payload)+2).to_bytes(2,'little')
                    +b'\x00\x00'+payload)
        def exchange(frame):
            calls.append(frame);address=int.from_bytes(frame[15:18],'little')
            command=frame[11:15]
            if command==bytes.fromhex('01140100'):
                self.assertNotEqual(address,1314);state[address]=False;return response(frame)
            if address==1302:return response(frame,bytes([0,state[1305],state[1307]]))
            if address==1314:return response(frame,bytes([0,0,0]))
            raise AssertionError('unexpected request')
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='static-one',authority_kind='STATIC_COMMISSIONING',one_job=True,
            revoked=False,operator_id='operator-1',operator_name='manager',operator_role='MANAGER')
        with owner:
            result=CommissioningBitOwner(exchange,owner,audit).resume_static_commissioning_withdrawal(
                grant,expected_job_id='static-one')
        self.assertEqual(result['state'],'STATIC_APPROVAL_WITHDRAWAL_RESUMED')
        writes=[int.from_bytes(frame[15:18],'little') for frame in calls
                if frame[11:15]==bytes.fromhex('01140100')]
        self.assertEqual(writes,[1307,1305])

    def test_partial_withdrawal_resume_lost_write_response_is_terminal_uncertain(self):
        calls=[]
        def exchange(frame):
            calls.append(frame);address=int.from_bytes(frame[15:18],'little')
            if frame[11:15]==bytes.fromhex('01140100'):
                raise OSError('M1307 response lost')
            self.assertEqual(address,1314)
            return (b'\xd0\x00'+frame[2:7]+b'\x05\x00\x00\x00'+bytes([0,0,0]))
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='static-one',authority_kind='STATIC_COMMISSIONING',one_job=True,
            revoked=False,operator_id='operator-1',operator_name='manager',operator_role='MANAGER')
        with owner:
            result=CommissioningBitOwner(exchange,owner,audit).resume_static_commissioning_withdrawal(
                grant,expected_job_id='static-one')
        self.assertEqual(result['state'],'STATIC_APPROVAL_WITHDRAWAL_RESUME_UNCERTAIN')
        self.assertEqual(result['attempted'],[1307]);self.assertFalse(result['automatic_retry'])
        self.assertEqual([int.from_bytes(frame[15:18],'little') for frame in calls],[1314,1307])

    def test_state125_attestation_binds_identity_and_never_claims_done(self):
        expected=[index & 0xffff for index in range(64)];provenance=[]
        def response(frame,payload=b''):
            return b'\xd0\x00'+frame[2:7]+(len(payload)+2).to_bytes(2,'little')+b'\x00\x00'+payload
        def exchange(frame):
            command=frame[11:15];address=int.from_bytes(frame[15:18],'little')
            if command==bytes.fromhex('01140000') and address==4080:
                provenance[:]=list(struct.unpack('<6H',frame[21:]));return response(frame)
            if command==bytes.fromhex('01040000') and address==4100:
                words=expected+provenance+[5,1105,6,0,0,1]
                return response(frame,struct.pack('<76H',*words))
            return response(frame)
        root=Path('.runtime/source2-sender-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl');owner=MailboxWriterOwner(root/'owner.lock')
        grant=dict(job_id='static-one',one_job=True,revoked=False,
            operator_id='operator-1',operator_name='manager',operator_role='MANAGER')
        snapshot=dict(coherent=True,executor=dict(executor_state=125,reason_code=1105),
                      quarantine_identity=expected)
        with owner:
            result=CommissioningBitOwner(exchange,owner,audit).attest_motion_only_hold(
                snapshot,grant,expected_identity=expected)
        self.assertEqual(result['state'],'MOTION_ONLY_ATTESTED')
        self.assertEqual(result['physical_done'],'NOT_CLAIMED')
        self.assertEqual([row['event'] for row in audit.rows],
                         ['MOTION_ONLY_ATTESTATION_PREPARED','MOTION_ONLY_ATTESTED'])


if __name__ == '__main__':
    unittest.main()
