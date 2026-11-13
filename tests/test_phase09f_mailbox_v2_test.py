import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from backend.mailbox_test_status import load_mailbox_test_status
from gateway.plc.mc_udp import (MCMailboxUDPExchange, build_mailbox_frame,
                                build_m_bit_frame, parse_m_bit_response)
from gateway.plc.result_mailbox import send_one_test_transaction
from gateway.plc.result_mailbox_sim import SimulatedMailbox
import scripts.phase09f_mailbox_v2_test as runner

TEST_TEMP = Path(__file__).resolve().parents[1]/'.runtime'/'phase09f-test-temp'
TEST_TEMP.mkdir(parents=True, exist_ok=True)


class Publisher:
    def __init__(self): self.value = None
    def publish(self, value): self.value = value


class MailboxOneShotTests(unittest.TestCase):
    def test_official_one_shot_accepts_once_and_correlates_full_ack(self):
        plc = SimulatedMailbox()
        result = send_one_test_transaction(plc, runner.fixture('TEST-001'), 101,
                                           sleep=lambda _: None)
        self.assertEqual(result['state'], 'ACK_VALID')
        self.assertEqual(result['ack_status'], 'ACCEPTED_TEST')
        self.assertEqual(result['write_count'], 3)
        self.assertEqual(result['accepted_count_after'], result['accepted_count_before'] + 1)
        self.assertEqual(plc.accepted_count, 1)
        self.assertFalse(result['automatic_resend'])
        self.assertEqual(result['job_done'], 'UNKNOWN')

    def test_lost_commit_response_is_uncertain_and_never_resent(self):
        plc = SimulatedMailbox(); plc.drop_commit_response_once = True
        result = send_one_test_transaction(plc, runner.fixture('TEST-002'), 102,
                                           sleep=lambda _: None)
        self.assertEqual(result['state'], 'UNCERTAIN_WRITE_RESPONSE')
        self.assertEqual(result['write_count'], 2)
        self.assertFalse(result['automatic_resend'])
        self.assertEqual(plc.accepted_count, 1)

    def test_live_request_missing_specialist_package_blocks_before_socket(self):
        root = TEST_TEMP/uuid4().hex; session = root/'run'; session.mkdir(parents=True)
        args = SimpleNamespace(revd_project=None, revd_main=None, revd_trace=None,
            approval_record=None, confirm='', sequence=7, quality='OK', socket_timeout=1,
            ack_timeout=2, resume_after_no_write=False)
        publisher = Publisher()
        with patch.object(runner, 'LEDGER', root/'ledger.jsonl'), \
                patch.object(runner, 'MCMailboxUDPExchange',
                             side_effect=AssertionError('NO SOCKET')):
            status = runner.run_live(args, session, publisher)
        self.assertEqual(status['transaction_state'], 'BLOCKED')
        self.assertFalse(status['plc_write_performed'])
        self.assertIn('MISSING_EVIDENCE:revd_gxw_sha256', status['blockers'])
        self.assertEqual(publisher.value, status)

    def test_revd_approval_requires_only_proven_gxsim_cases_plus_physical_gates(self):
        source = Path('D:/PLC/phase30_revD_clean/RevD_CLEAN.gxw')
        main = Path('D:/PLC/phase30_revD_clean/MAIN_GX_EXPORTED.csv')
        trace = Path('D:/PLC/phase30_revD_clean/RUNTIME_TRACE.jsonl')
        if not all(path.is_file() for path in (source, main, trace)):
            self.skipTest('RevD handoff not mounted')
        record = TEST_TEMP/(uuid4().hex+'.json')
        value = dict(schema_version=runner.APPROVAL_SCHEMA, plc_project='RevD_CLEAN',
            target_ip='192.168.0.10', target_udp_port=5040, mailbox_tx_range='D1000-D1063',
            mailbox_ack_range='D1100-D1115', source='SIMULATED_TEST', test_mode=1,
            approved_sequence=77, m301_receiver_enabled=True, m302_session_active=True,
            m304_session_enabled=True, m305_session_ready=True,
            main_parameters_ifm_match=True, cpu_run=True,
            m896_monitor_value=0, receiver_state_900_cleared=True,
            receiver_reason_310_cleared=True, epoch_lease_nonzero_verified=True,
            battery_error_1600_cleared=True,
            gs02_gs06_gs07_gs08_gs16_accepted=True,
            receiver_test_procedure_approved=True, recovery_procedure_approved=True,
            motion_isolated=True, physical_outputs_inhibited=True, z_axis_load_secured=True,
            other_gateway_writers_stopped=True,
            single_test_transaction_only=True, approved_by='PLC specialist',
            approved_at_utc='2026-10-31T00:00:00Z', motion_isolation_evidence='record',
            receiver_recovery_evidence='record', gx_online_compare_evidence='record',
            test_id='TEST-77', approved_epoch=1, approved_lease=1,
            revd_gxw_sha256=runner._sha256(source), revd_main_sha256=runner._sha256(main),
            revd_runtime_trace_sha256=runner._sha256(trace))
        record.write_text(json.dumps(value), encoding='utf-8')
        _, reasons = runner.approval_gates(source, main, trace, record, 77)
        self.assertEqual(reasons, [])
        self.assertNotIn('gs01_gs16_accepted', value)

    def test_writer_lock_is_exclusive_and_os_released(self):
        lock = TEST_TEMP/(uuid4().hex+'.lock')
        with runner.exclusive_writer_lock(lock):
            code = ("from pathlib import Path; from scripts.phase09f_mailbox_v2_test "
                    "import exclusive_writer_lock; "
                    f"p=Path({str(lock)!r});\nwith exclusive_writer_lock(p): pass")
            contender = subprocess.run([sys.executable, '-c', code], cwd=Path.cwd(),
                                       text=True, capture_output=True)
            self.assertNotEqual(contender.returncode, 0)
            self.assertIn('Another Mailbox test runner holds writer.lock', contender.stderr)
        with runner.exclusive_writer_lock(lock):
            pass

    def test_transport_allowlist_rejects_direct_demo_and_partial_staging(self):
        transport = MCMailboxUDPExchange('192.168.0.10', 5040)
        for frame in (
            build_mailbox_frame(210, 4, allowlist=((210, 213),), words=[0]*4),
            build_mailbox_frame(1000, 1, allowlist=((1000, 1063),), words=[0]),
        ):
            with self.assertRaises(ValueError): transport._validate_request(frame)

    def test_commissioning_bit_codec_and_exact_live_allowlist(self):
        transport=MCMailboxUDPExchange('192.168.0.10',5040)
        on=build_m_bit_frame(892,1,allowlist=((892,892),),values=[True])
        read=build_m_bit_frame(892,6,allowlist=((892,897),))
        transport._validate_request(on);transport._validate_request(read)
        self.assertEqual(on[-1],0x10)
        response=b'\xd0\x00'+on[2:7]+b'\x05\x00\x00\x00\x10\x01\x10'
        self.assertEqual(parse_m_bit_response(response,count=6),
                         [True,False,False,True,True,False])
        for frame in (
            build_m_bit_frame(1302,6,allowlist=((1302,1307),)),
            build_m_bit_frame(1314,6,allowlist=((1314,1319),)),
            build_m_bit_frame(1305,1,allowlist=((1305,1305),),values=[True]),
            build_m_bit_frame(1307,1,allowlist=((1307,1307),),values=[True]),
            build_m_bit_frame(1314,1,allowlist=((1314,1314),),values=[True]),
        ): transport._validate_request(frame)
        for address in (1305,1307,1314):
            frame=build_m_bit_frame(address,1,allowlist=((address,address),))
            with self.assertRaises(ValueError):transport._validate_request(frame)
        # M1306/M1319 are production approvals and remain PLC/HMI-owned;
        # the static commissioning owner may never write them.
        for address in (510,540,699,670,896,1302,1306,1319):
            frame=build_m_bit_frame(address,1,allowlist=((address,address),),values=[True])
            with self.assertRaises(ValueError):transport._validate_request(frame)

    def test_epoch_bootstrap_exact_read_and_staging_allowlist(self):
        transport=MCMailboxUDPExchange('192.168.0.10',5040)
        approved=(
            build_mailbox_frame(4180,21,allowlist=((4180,4200),)),
            build_mailbox_frame(4180,8,allowlist=((4180,4187),),words=[0]*8),
            build_mailbox_frame(4188,8,allowlist=((4188,4195),),words=[0]*8),
            build_m_bit_frame(410,1,allowlist=((410,410),)),
            build_m_bit_frame(410,1,allowlist=((410,410),),values=[True]),
        )
        for frame in approved: transport._validate_request(frame)
        rejected=(
            build_mailbox_frame(4180,20,allowlist=((4180,4199),)),
            build_mailbox_frame(4181,20,allowlist=((4181,4200),)),
            build_mailbox_frame(4179,22,allowlist=((4179,4200),)),
            build_mailbox_frame(4180,6,allowlist=((4180,4185),),words=[0]*6),
            build_mailbox_frame(1480,4,allowlist=((1480,1483),),words=[0]*4),
            build_m_bit_frame(411,1,allowlist=((411,411),),values=[True]),
        )
        for frame in rejected:
            with self.assertRaises(ValueError): transport._validate_request(frame)

    def test_web_status_accepts_blocked_and_rejects_fake_done(self):
        path = TEST_TEMP/(uuid4().hex+'.json')
        value = dict(schema_version=runner.SCHEMA, source='SIMULATED_TEST', test_mode=1,
            transaction_state='BLOCKED', motion_inhibited=True, job_done='UNKNOWN',
            motion_done='UNKNOWN')
        path.write_text(json.dumps(value), encoding='utf-8')
        self.assertEqual(load_mailbox_test_status(path)['status'], 'AVAILABLE')
        value['job_done'] = 'DONE'; path.write_text(json.dumps(value), encoding='utf-8')
        self.assertEqual(load_mailbox_test_status(path)['status'], 'INVALID')


if __name__ == '__main__': unittest.main()
