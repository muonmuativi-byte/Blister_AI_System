import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
import struct
import unittest
from uuid import uuid4

from gateway.plc.production_authority import (AuthorityAudit, evaluate_authority,
    allocate_epoch_bootstrap_identity, epoch_bootstrap_audit_state,
    classify_correlated_receiver_ack,
    legacy_sequence1_evidence, read_reconciliation_snapshot, reconcile_empty,
    reconcile_partial_bootstrap, reconcile_receiver_rejection,
    recovery_audit_state, rejected_static_recovery_audit,
    rejected_static_withdrawal_resume_audit, reserve_production_sequence,
    static_state125_closure_audit, validate_static_state125_snapshot)
from gateway.plc.result_mailbox import MAGIC, VERSION, crc, put32


class ProductionAuthorityTests(unittest.TestCase):
    def base(self):
        job_id='job-1'
        expires=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat()
        return dict(
            launcher=dict(mode='LOCAL_REAL_ONE_JOB',local_only=True,machine_id='BLISTER-01',
                          session_id='launcher-1'),
            grant=dict(machine_id='BLISTER-01',operator_role='MANAGER',operator_id='u1',
                       operator_session_id='web-session-1',launcher_session_id='launcher-1',
                       job_id=job_id,expires_at_utc=expires,
                       one_job=True,revoked=False,motion_permitted=True),
            executor=dict(snapshot_valid=True,build_id=20261105,contract_version=3),
            plc=dict(status='CONNECTED',snapshot_fresh=True,d200=10,hold_primary=0,
                     hold_secondary=0,restart_reason=0,epoch=2,lease=3),
            eligibility=dict(approved_recipe=True,quality_final=True,calibration_valid=True,
                             motion_eligible=True,source2_approved=True,job_id=job_id),
            unresolved_jobs=(),writer_owned=True)

    def test_read_write_motion_are_independent_and_fail_closed(self):
        values=self.base(); result=evaluate_authority(**values)
        self.assertTrue(result['read']);self.assertTrue(result['write_authorized'])
        self.assertTrue(result['motion_permitted'])
        values['grant']['motion_permitted']=False
        result=evaluate_authority(**values)
        self.assertTrue(result['write_authorized']);self.assertFalse(result['motion_permitted'])
        values['executor']['build_id']=20261104
        result=evaluate_authority(**values)
        self.assertFalse(result['write_authorized']);self.assertFalse(result['motion_permitted'])

    def test_sequence_reservation_is_monotonic_across_uncertain_and_rejected(self):
        root=Path('.runtime/production-control/offline-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl')
        grant={'operator_id':'u1','operator_name':'manager','job_id':'job-2'}
        audit.append('PRODUCTION_TX_UNCERTAIN',actor_id='u1',actor_name='manager',
            details={'sequence':2,'transaction_identity':'9:1:2:old'})
        first=reserve_production_sequence(audit,grant,plc_high_water=0)
        second=reserve_production_sequence(audit,grant,plc_high_water=1)
        self.assertEqual((first['sequence'],second['sequence']),(3,4))
        self.assertEqual([r['event'] for r in audit.rows[-2:]],
                         ['PRODUCTION_SEQUENCE_RESERVED']*2)

    def test_status10_ack_reconciles_receiver_rejection_without_done_claim(self):
        words=[0]*64; put32(words,4,2);put32(words,6,4134101125)
        put32(words,8,1);put32(words,61,1489514986)
        ack=[MAGIC,VERSION,1,10]+[0]*12
        put32(ack,4,4134101125);put32(ack,6,1);put32(ack,8,2)
        put32(ack,10,1489514986);put32(ack,12,0);put32(ack,14,crc(ack[:14]))
        snapshot=dict(coherent=True,stale=False,ack_words=ack,
            bridge_words=[0,0,0],history_high_water=0,
            epoch=4134101125,lease=1,
            active_identity=None,queue_identity=None,retired_identity=None,
            terminal_identity=None,quarantine_identity=None,
            executor={'executor_state':0})
        classified=classify_correlated_receiver_ack(snapshot,words)
        self.assertEqual(classified['status_name'],'INVALID_TEST_RECORD')
        result=reconcile_receiver_rejection(snapshot,
            {'wire_words':words,'sequence':2,'epoch':4134101125,'lease':1})
        self.assertTrue(result['allowed']);self.assertEqual(
            result['state'],'REJECTED_BY_PLC_RECEIVER')
        self.assertEqual(result['physical_done'],'NOT_CLAIMED')

    def test_rejected_static_audit_allows_expired_cross_session_grant_once(self):
        identity='4134101125:1:2:job-2'
        grant={'authority_kind':'STATIC_COMMISSIONING','consumed':True,
            'reconciled':False,'revoked':False,'sequence':2,
            'outcome':{'transaction_identity':identity},
            'expires_at_utc':'2020-01-01T00:00:00Z',
            'launcher_session_id':'old-launcher','operator_session_id':'old-manager'}
        rows=[{'event':'PRODUCTION_TX_PREPARED','event_index':34,
               'event_hash':'a','details':{'transaction_identity':identity}},
              {'event':'PRODUCTION_TX_UNCERTAIN','event_index':35,
               'event_hash':'b','details':{'transaction_identity':identity,
                   'sequence':2,'state':'UNCERTAIN_EXECUTOR_READBACK'}}]
        result=rejected_static_recovery_audit(rows,grant)
        self.assertTrue(result['eligible']);self.assertEqual(result['uncertain_event_index'],35)
        rows.append({'event':'PRODUCTION_REJECTION_RECONCILIATION_PREPARED',
            'event_index':36,'event_hash':'c','details':{'transaction_identity':identity}})
        second=rejected_static_recovery_audit(rows,grant)
        self.assertFalse(second['eligible'])
        self.assertIn('REJECTION_RECOVERY_ALREADY_ATTEMPTED_NO_RETRY',second['conflicts'])

    def test_rejected_static_audit_blocks_other_outstanding_job(self):
        target='4:1:2:target';other='4:1:3:other'
        grant={'authority_kind':'STATIC_COMMISSIONING','consumed':True,
            'reconciled':False,'revoked':False,'sequence':2,
            'outcome':{'transaction_identity':target}}
        rows=[{'event':'PRODUCTION_TX_PREPARED','details':{'transaction_identity':target}},
              {'event':'PRODUCTION_TX_PREPARED','details':{'transaction_identity':other}},
              {'event':'PRODUCTION_TX_UNCERTAIN','event_index':35,'event_hash':'b',
               'details':{'transaction_identity':target,'sequence':2,
                          'state':'UNCERTAIN_EXECUTOR_READBACK'}}]
        result=rejected_static_recovery_audit(rows,grant)
        self.assertFalse(result['eligible'])
        self.assertIn('OTHER_OUTSTANDING_PRODUCTION_TRANSACTION',result['conflicts'])

    def test_partial_withdrawal_resume_requires_exact_events_37_to_40_once(self):
        identity='4:1:2:job-2'
        grant={'authority_kind':'STATIC_COMMISSIONING','job_id':'job-2',
            'consumed':True,'reconciled':False,'revoked':False,'sequence':2,
            'outcome':{'transaction_identity':identity}}
        rows=[
            {'event':'PRODUCTION_TX_PREPARED','event_index':34,'event_hash':'a',
             'details':{'transaction_identity':identity}},
            {'event':'PRODUCTION_TX_UNCERTAIN','event_index':35,'event_hash':'b',
             'details':{'transaction_identity':identity,'sequence':2,
                        'state':'UNCERTAIN_EXECUTOR_READBACK'}},
            {'event':'PRODUCTION_REJECTION_RECONCILIATION_PREPARED','event_index':37,
             'event_hash':'c','details':{'transaction_identity':identity}},
            {'event':'STATIC_APPROVAL_WITHDRAWAL_PREPARED','event_index':38,
             'event_hash':'d','details':{'job_id':'job-2','enabled':False}},
            {'event':'STATIC_APPROVAL_UNCERTAIN','event_index':39,'event_hash':'e',
             'details':{'attempted':[1314],'step_readback':[],
                        'error_type':'ValueError'}},
            {'event':'PRODUCTION_REJECTION_RECONCILIATION_UNCERTAIN','event_index':40,
             'event_hash':'f','details':{'transaction_identity':identity,
                                        'prepared_event_hash':'c'}}]
        result=rejected_static_withdrawal_resume_audit(rows,grant)
        self.assertTrue(result['eligible']);self.assertEqual(
            result['original_uncertain_event_hash'],'f')
        rows.append({'event':'PRODUCTION_REJECTION_WITHDRAWAL_RESUME_PREPARED',
            'event_index':41,'event_hash':'g','details':{'transaction_identity':identity}})
        second=rejected_static_withdrawal_resume_audit(rows,grant)
        self.assertFalse(second['eligible'])
        self.assertIn('PARTIAL_WITHDRAWAL_RESUME_ALREADY_ATTEMPTED_NO_RETRY',
                      second['conflicts'])

    def test_receiver_rejection_blocks_bad_ack_epoch_and_nonidle_executor(self):
        words=[0]*64;put32(words,4,2);put32(words,6,4);put32(words,8,1);put32(words,61,99)
        ack=[MAGIC,VERSION,1,10]+[0]*12
        put32(ack,4,4);put32(ack,6,1);put32(ack,8,2);put32(ack,10,99)
        put32(ack,14,crc(ack[:14]))
        base=dict(coherent=True,stale=False,ack_words=ack,epoch=4,lease=1,
            bridge_words=[0,0,0],history_high_water=0,active_identity=None,
            queue_identity=None,retired_identity=None,terminal_identity=None,
            quarantine_identity=None,executor={'executor_state':0})
        grant={'wire_words':words,'sequence':2,'epoch':4,'lease':1}
        for mutate,reason in (
            (lambda value:value.update(ack_words=[0]*16),
             'CORRELATED_RECEIVER_REJECTION_NOT_PROVEN'),
            (lambda value:value.update(epoch=5),'PLC_ACTIVE_EPOCH_LEASE_MISMATCH'),
            (lambda value:value.update(executor={'executor_state':3}),'EXECUTOR_NOT_IDLE')):
            snapshot=dict(base);mutate(snapshot)
            result=reconcile_receiver_rejection(snapshot,grant)
            self.assertFalse(result['allowed']);self.assertIn(reason,result['conflicts'])

    def test_hold_zero_epoch_unapproved_source_and_uncertain_block(self):
        for mutation, reason in (
            (lambda v:v['plc'].update(restart_reason=310),'PLC_HOLD_OR_RECOVERY_ACTIVE'),
            (lambda v:v['plc'].update(epoch=0),'EPOCH_OR_LEASE_INVALID'),
            (lambda v:v['eligibility'].update(source2_approved=False),'PLC_SOURCE2_PRODUCTION_NOT_APPROVED'),
            (lambda v:v.update(unresolved_jobs=('UNCERTAIN',)),'DURABLE_JOURNAL_HAS_UNRESOLVED_JOB')):
            values=self.base();mutation(values);result=evaluate_authority(**values)
            self.assertFalse(result['motion_permitted']);self.assertIn(reason,result['reason_codes'])

    def test_epoch_bootstrap_must_be_nonzero_and_not_reuse_durable_history(self):
        values=self.base();values['retired_epochs']=(1793608617,)
        values['plc']['epoch']=1793608617
        result=evaluate_authority(**values)
        self.assertFalse(result['write_authorized'])
        self.assertIn('EPOCH_REUSED_FROM_DURABLE_HISTORY',result['reason_codes'])
        values['plc']['epoch']=1793608618
        self.assertTrue(evaluate_authority(**values)['write_authorized'])

    def test_stale_or_cross_session_or_wrong_job_grant_blocks_write(self):
        cases = (
            (lambda v: v['grant'].update(expires_at_utc='2020-01-01T00:00:00Z'),
             'ONE_JOB_GRANT_EXPIRED'),
            (lambda v: v['grant'].update(launcher_session_id='old-launcher'),
             'LAUNCHER_SESSION_MISMATCH'),
            (lambda v: v['eligibility'].update(job_id='different-job'),
             'JOB_GRANT_IDENTITY_MISMATCH'))
        for mutation, reason in cases:
            values=self.base();mutation(values);result=evaluate_authority(**values)
            self.assertFalse(result['write_authorized']);self.assertIn(reason,result['reason_codes'])

    def test_empty_reconciliation_requires_real_journal_and_no_identity(self):
        snapshot=dict(coherent=True,stale=False,build_id=20261105,epoch=0,lease=0,
                      active_identity=None,terminal_identity=None,quarantine_identity=None,
                      bridge_words=[900,900,310,0,0,0,1], accepted_count=0,
                      history_high_water=0,ack_words=[0]*16,d200=10,d270=0,
                      commissioning_bits=dict(m892=False,m896=True,m897=False))
        blocked=reconcile_empty(plc_snapshot=snapshot,lifecycle_states=[],
            journal_proof=dict(valid=True,count=0,head='0'*64),operator=dict(role='MANAGER',id='u1'))
        self.assertFalse(blocked['allowed'])
        ok=reconcile_empty(plc_snapshot=snapshot,lifecycle_states=['DONE'],
            journal_proof=dict(valid=True,count=2,head='a'*64),operator=dict(role='MANAGER',id='u1'))
        self.assertTrue(ok['allowed']);self.assertFalse(ok['recovery_write_performed'])
        self.assertTrue(ok['boot_hold310'])

    def test_static_commissioning_has_separate_truthful_motion_gates(self):
        values=self.base(); values['eligibility']=dict(source_mode='STATIC_COMMISSIONING',
            job_id='job-1',static_contract_approved=True,motion_only_approved=True,
            taught_points_approved=True,source2_approved=True,executor_class_code=2)
        self.assertTrue(evaluate_authority(**values)['motion_permitted'])
        values['eligibility']['motion_only_approved']=False
        result=evaluate_authority(**values)
        self.assertFalse(result['motion_permitted'])
        self.assertIn('MOTION_ONLY_NOT_APPROVED',result['reason_codes'])

    def test_real_legacy_sequence1_is_linked_without_rewriting(self):
        path=Path('.runtime/mailbox_v2_test/one_real_transaction_ledger.jsonl')
        if not path.is_file(): self.skipTest('Legacy Sequence 1 artifact not mounted')
        before=path.read_bytes(); result=legacy_sequence1_evidence(path)
        self.assertTrue(result['valid']);self.assertEqual(result['sequence'],1)
        self.assertEqual(result['protocol_evidence'],'CORRELATED_ACCEPTED_TEST')
        self.assertEqual(result['terminal_decision'],'UNRESOLVED')
        self.assertEqual(path.read_bytes(),before)

    def test_single_batch_status_snapshot_closes_while_scan_seqlock_advances(self):
        build=20261105; status=[0]*84
        status[0]=3;status[1]=build&0xffff;status[2]=build>>16;status[16]=2
        values={(3700,84):status,(4000,71):[0]*71,(3100,87):[0]*80+[900,900,310,0,0,0,1],
                (3000,64):[0]*64,(1470,14):[0]*14,(1100,16):[0]*16,
                (3195,2):[20,200],(3910,5):[10,30,0,0,10],
                (4180,21):[0]*21,
                (200,1):[10],(270,1):[0]}
        bits={(892,6):bytes([0,0,0x10]),(1302,6):bytes([0,0,0]),
              (1314,6):bytes([0,0,0]),(1339,2):bytes([0]),(410,1):bytes([0])}
        def exchange(frame):
            command=frame[11:15];address=int.from_bytes(frame[15:18],'little')
            count=int.from_bytes(frame[19:21],'little')
            payload=(bits[(address,count)] if command==bytes.fromhex('01040100')
                     else struct.pack('<'+'H'*count,*values[(address,count)]))
            return b'\xd0\x00'+frame[2:7]+(len(payload)+2).to_bytes(2,'little')+b'\x00\x00'+payload
        snapshot=read_reconciliation_snapshot(exchange)
        self.assertTrue(snapshot['coherent']);self.assertEqual(snapshot['build_id'],build)
        self.assertEqual(snapshot['bridge_words'][:3],[900,900,310])
        self.assertTrue(snapshot['commissioning_bits']['m896'])

    def test_authority_audit_survives_restart_and_detects_tamper(self):
        root=Path('.runtime/production_control/offline-tests')/uuid4().hex
        root.mkdir(parents=True)
        path=root/'audit.jsonl'; audit=AuthorityAudit(path)
        audit.append('ONE_JOB_AUTHORIZED',actor_id='u1',actor_name='manager',details={'job':'j1'})
        self.assertEqual(len(AuthorityAudit(path).rows),1)
        path.write_text(path.read_text().replace('j1','j2'),encoding='utf-8')
        with self.assertRaises(ValueError): AuthorityAudit(path)

    def test_partial_recovery_remains_retry_prohibited_after_later_rejections(self):
        rows=[{'event':'RECOVERY_PREPARED','event_index':3,'event_hash':'a'},
              {'event':'RECOVERY_UNCERTAIN','event_index':4,'event_hash':'b'},
              {'event':'RECOVERY_BLOCKED_PREFLIGHT','event_index':7,'event_hash':'c'},
              {'event':'RECOVERY_PARTIAL_OBSERVED','event_index':23,'event_hash':'d'}]
        state=recovery_audit_state(rows)
        self.assertEqual(state['state'],'PARTIAL_UNRESOLVED')
        self.assertTrue(state['retry_prohibited'])
        self.assertEqual(state['prepared_event_hash'],'a')
        self.assertEqual(state['terminal_event_hash'],'d')

    def test_only_explicit_commit_closes_prepared_recovery(self):
        rows=[{'event':'RECOVERY_PREPARED','event_index':1,'event_hash':'a'}]
        self.assertEqual(recovery_audit_state(rows)['state'],'PREPARED_OUTCOME_UNKNOWN')
        rows.append({'event':'RECOVERY_COMMITTED','event_index':2,'event_hash':'b'})
        self.assertEqual(recovery_audit_state(rows)['state'],'COMMITTED')

    def test_epoch_allocator_is_durable_unique_and_rejects_retired_identity(self):
        root=Path('.runtime/production_control/offline-tests')/uuid4().hex
        audit=AuthorityAudit(root/'audit.jsonl')
        grant={'operator_id':'u1','operator_name':'manager'}
        draws=iter((1793608617,0,5,5,6,7,8))
        first=allocate_epoch_bootstrap_identity(audit,grant,
            retired_epochs=(1793608617,),predecessor_epoch=9,
            random32=lambda:next(draws))
        self.assertEqual((first['epoch'],first['transaction_id']),(5,6))
        second=allocate_epoch_bootstrap_identity(audit,grant,
            retired_epochs=(1793608617,),predecessor_epoch=5,
            random32=lambda:next(draws))
        self.assertEqual((second['epoch'],second['transaction_id']),(7,8))
        self.assertEqual(len(AuthorityAudit(root/'audit.jsonl').rows),2)

    def test_partial_bootstrap_preflight_requires_exact_cold_boot_hold_state(self):
        snapshot=dict(coherent=True,stale=False,build_id=20261105,
            bridge_words=[900,900,310,0,0,0,1],epoch=0,lease=0,d200=10,d270=0,
            executor={'executor_state':0},bridge_timeouts=[20,200],
            accepted_count=0,history_high_water=0,ack_words=[0]*16,
            active_identity=None,queue_identity=None,quarantine_identity=None,
            terminal_identity=None,
            commissioning_bits={'m892':False,'m896':True,'m897':False,'m410':False})
        proof={'valid':True,'count':23,'head':'a'*64}
        result=reconcile_partial_bootstrap(plc_snapshot=snapshot,
            recovery_state='PARTIAL_UNRESOLVED',journal_proof=proof,
            operator={'role':'MANAGER','id':'u1'},
            previous_bootstrap={'state':'NOT_ATTEMPTED'})
        self.assertTrue(result['allowed'])
        self.assertEqual(result['status'],'BOOT_HOLD_READY')
        snapshot['commissioning_bits']['m896']=False
        blocked=reconcile_partial_bootstrap(plc_snapshot=snapshot,
            recovery_state='PARTIAL_UNRESOLVED',journal_proof=proof,
            operator={'role':'MANAGER','id':'u1'},
            previous_bootstrap={'state':'NOT_ATTEMPTED'})
        self.assertIn('COLD_BOOT_HOLD_BITS_NOT_EXACT',blocked['conflicts'])
        snapshot['commissioning_bits']['m896']=True
        snapshot['epoch']=2017467656
        stale=reconcile_partial_bootstrap(plc_snapshot=snapshot,
            recovery_state='PARTIAL_UNRESOLVED',journal_proof=proof,
            operator={'role':'MANAGER','id':'u1'}, previous_bootstrap={
                'state':'COMMITTED','epoch':2017467656,'terminal_event_hash':'c'*64})
        self.assertTrue(stale['allowed'])
        self.assertEqual(stale['evidence']['predecessor_epoch'],2017467656)
        self.assertFalse(reconcile_partial_bootstrap(plc_snapshot=snapshot,
            recovery_state='PARTIAL_UNRESOLVED',journal_proof=proof,
            operator={'role':'MANAGER','id':'u1'}, previous_bootstrap={
                'state':'COMMITTED','epoch':2017467656,'terminal_event_hash':'c'*64},
            unresolved_jobs=('static-job-1',))['allowed'])
        self.assertFalse(reconcile_partial_bootstrap(plc_snapshot=snapshot,
            recovery_state='PARTIAL_UNRESOLVED',journal_proof=proof,
            operator={'role':'MANAGER','id':'u1'}, previous_bootstrap={
                'state':'COMMITTED','epoch':123,'terminal_event_hash':'c'*64})['allowed'])

    def test_new_allocation_after_old_commit_is_not_masked_by_old_commit(self):
        rows=[{'event':'EPOCH_BOOTSTRAP_ALLOCATED','event_index':1,'event_hash':'a',
               'details':{'epoch':5,'transaction_id':6}},
              {'event':'EPOCH_BOOTSTRAP_COMMITTED','event_index':2,'event_hash':'b',
               'details':{'epoch':5,'transaction_id':6}},
              {'event':'EPOCH_BOOTSTRAP_ALLOCATED','event_index':3,'event_hash':'c',
               'details':{'epoch':7,'transaction_id':8}},
              {'event':'EPOCH_BOOTSTRAP_PREPARED','event_index':4,'event_hash':'d'}]
        state=epoch_bootstrap_audit_state(rows)
        self.assertEqual(state['state'],'PREPARED_OUTCOME_UNKNOWN')
        self.assertEqual(state['epoch'],7)

    def test_epoch_bootstrap_state_never_infers_commit(self):
        rows=[{'event':'EPOCH_BOOTSTRAP_ALLOCATED','event_index':24,'event_hash':'a',
               'details':{'epoch':5,'transaction_id':6}},
              {'event':'EPOCH_BOOTSTRAP_PREPARED','event_index':25,'event_hash':'b'}]
        self.assertEqual(epoch_bootstrap_audit_state(rows)['state'],'PREPARED_OUTCOME_UNKNOWN')
        rows.append({'event':'EPOCH_BOOTSTRAP_UNCERTAIN','event_index':26,'event_hash':'c'})
        state=epoch_bootstrap_audit_state(rows)
        self.assertEqual(state['state'],'UNCERTAIN');self.assertTrue(state['retry_prohibited'])


    def test_state125_closure_proof_is_independent_of_expired_dispatch_grant(self):
        job_id=str(uuid4());identity=f'7:1:3:{job_id}'
        grant={'authority_kind':'STATIC_COMMISSIONING','job_id':job_id,
            'consumed':True,'reconciled':False,'revoked':False,'sequence':3,
            'epoch':7,'lease':1,'wire_words':[1]*64,
            'expires_at_utc':'2020-01-01T00:00:00Z',
            'outcome':{'state':'PLC_RECEIVED_CORRELATED',
                       'transaction_identity':identity}}
        rows=[
            {'event':'PRODUCTION_TX_PREPARED','event_index':55,'event_hash':'a',
             'details':{'job_id':job_id,'sequence':3,'epoch':7,'lease':1,
                        'transaction_identity':identity}},
            {'event':'PRODUCTION_TX_CORRELATED','event_index':56,'event_hash':'b',
             'details':{'job_id':job_id,'sequence':3,'epoch':7,'lease':1,
                        'transaction_identity':identity,
                        'state':'PLC_RECEIVED_CORRELATED'}},
            {'event':'MOTION_ONLY_PERMIT_WITHDRAWING','event_index':57,'event_hash':'c',
             'details':{'job_id':job_id,'m1339':False}}]
        proof=static_state125_closure_audit(rows,grant)
        self.assertTrue(proof['eligible']);self.assertEqual(proof['sequence'],3)
        attempted=rows+[{'event':'MOTION_ONLY_CANCELLATION_PREPARED','event_index':58,
                         'details':{'job_id':job_id}}]
        blocked=static_state125_closure_audit(attempted,grant)
        self.assertFalse(blocked['eligible'])
        self.assertIn('STATE125_CLOSURE_ALREADY_ATTEMPTED_NO_RETRY',blocked['conflicts'])
        authorized=rows+[{'event':'STATE125_CROSS_LAUNCHER_CLOSURE_AUTHORIZED',
            'event_index':58,'details':{'job_id':job_id,
                'transaction_identity':identity}}]
        allowed=static_state125_closure_audit(authorized,grant)
        self.assertTrue(allowed['eligible'])
        unrelated=rows+[{'event':'PRODUCTION_TX_PREPARED','event_index':58,
            'details':{'transaction_identity':'7:1:4:other-job'}}]
        blocked=static_state125_closure_audit(unrelated,grant)
        self.assertFalse(blocked['eligible'])
        self.assertIn('OTHER_OUTSTANDING_PRODUCTION_TRANSACTION',blocked['conflicts'])

    def test_state125_snapshot_requires_exact_terminal_conditions(self):
        identity=[1]*64;grant={'wire_words':identity,'epoch':7,'lease':1}
        snapshot={'coherent':True,'stale':False,'epoch':7,'lease':1,'d270':0,
            'executor':{'executor_state':125,'reason_code':1105},
            'bridge_words':[900,900,1105,0,0,0,1],
            'quarantine_identity':identity,'active_identity':None,
            'queue_identity':None,'terminal_identity':identity,
            'commissioning_bits':{'m1339':False}}
        self.assertTrue(validate_static_state125_snapshot(snapshot,grant)['allowed'])
        gate_drop_snapshot=dict(snapshot,executor={'executor_state':900,'reason_code':1001})
        self.assertTrue(validate_static_state125_snapshot(gate_drop_snapshot,grant)['allowed'])
        for mutation,reason in (
            ({'epoch':8},'PLC_EPOCH_LEASE_MISMATCH'),
            ({'d270':1},'MOTION_HANDSHAKE_NOT_IDLE'),
            ({'bridge_words':[900,900,310]},'BRIDGE_TERMINAL_STATE_MISMATCH'),
            ({'quarantine_identity':[2]*64},'QUARANTINE_IDENTITY_MISMATCH')):
            changed=dict(snapshot,**mutation)
            result=validate_static_state125_snapshot(changed,grant)
            self.assertFalse(result['allowed']);self.assertIn(reason,result['conflicts'])


if __name__=='__main__': unittest.main()
