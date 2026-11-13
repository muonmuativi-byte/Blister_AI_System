from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest
from unittest.mock import MagicMock, Mock, patch
from uuid import uuid4

from fastapi import HTTPException
import backend.production_control as control


class ProductionControlBackendTests(unittest.TestCase):
    launcher={'mode':'LOCAL_REAL_ONE_JOB','local_only':True,'machine_id':'BLISTER-01',
              'session_id':'launcher-session-1',
              'status':'RUNNING','reason':'AUTHORITATIVE_HEALTH_READY',
              'safety':{'production_authority_capable':True}}

    def test_remote_client_and_wrong_launcher_are_denied_without_state_write(self):
        with patch.object(control,'_write_atomic') as write:
            request=SimpleNamespace(client=SimpleNamespace(host='10.0.0.2'))
            data=control.GrantRequest(machine_id='BLISTER-01',job_id=uuid4(),
                motion_permitted=True,confirmation='AUTHORIZE ONE PRODUCTION JOB')
            session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
                                    expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
            with self.assertRaises(HTTPException): control.authorize_one_job(data,request,session)
            write.assert_not_called()

    def test_local_one_job_grant_and_revoke_never_claim_writer_permission(self):
        state={}
        def read(path):
            if path==control.LAUNCHER_STATE:return self.launcher
            return state.get('grant')
        def write(path,value):state['grant']=value
        audit=Mock();audit.append.return_value={'event_hash':'a'*64}
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic',side_effect=write), \
             patch.object(control,'AuthorityAudit',return_value=audit):
            request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
            data=control.GrantRequest(machine_id='BLISTER-01',job_id=uuid4(),
                motion_permitted=True,confirmation='AUTHORIZE ONE PRODUCTION JOB')
            session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
                                    expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
            result=control.authorize_one_job(data,request,session)
            self.assertFalse(result['write_authorized']);self.assertFalse(result['motion_permitted'])
            self.assertEqual(result['grant']['launcher_session_id'], 'launcher-session-1')
            self.assertEqual(result['grant']['operator_session_id'], str(session.id))
            self.assertEqual(audit.append.call_count,1)
            revoked=control.revoke(request,session)
            self.assertTrue(revoked['grant']['revoked'])
            self.assertFalse(revoked['write_authorized'])

    def test_static_authorization_is_truthful_and_opens_no_transport(self):
        state={}
        def read(path):
            if path==control.LAUNCHER_STATE:return self.launcher
            return state.get('grant')
        def write(path,value):state['grant']=value
        audit=Mock();audit.rows=[{'event':'RECOVERY_PREPARED','event_index':1,
            'event_hash':'a'*64},{'event':'RECOVERY_COMMITTED','event_index':2,
            'event_hash':'b'*64},{'event':'EPOCH_BOOTSTRAP_ALLOCATED','event_index':3,
            'event_hash':'c'*64,'details':{'epoch':2,'transaction_id':3}},
            {'event':'EPOCH_BOOTSTRAP_COMMITTED','event_index':4,
            'event_hash':'d'*64,'details':{'epoch':2,'transaction_id':3}}];audit.append.return_value={'event_hash':'e'*64}
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        data=control.StaticAuthorizeRequest(machine_id='BLISTER-01',
            confirmation='AUTHORIZE ONE STATIC MOTION JOB',
            physical_confirmation='NO BLISTER UNDER TOOL AND AREA CLEAR',
            qd75_confirmation='QD75 NATIVE INTERFACE APPROVED',
            safety_confirmation='AUTO SAFETY HANDSHAKE APPROVED',
            static_route_confirmation='STATIC CLASS 2 DATA 5 6 5 APPROVED')
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic',side_effect=write), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'_bootstrap_live_readback',return_value={
                 'verified':True,'resume_candidate':False,'reasons':[]}), \
             patch.object(control,'_exchange',side_effect=AssertionError('NO PLC I/O')):
            result=control.authorize_static_commissioning(data,request,session)
        grant=result['grant'];record=grant['commissioning_record']
        self.assertEqual(grant['authority_kind'],'STATIC_COMMISSIONING')
        self.assertEqual(record['source_mode'],'STATIC_COMMISSIONING')
        self.assertFalse(record['quality_valid']);self.assertIsNone(record['encoder_at_capture'])
        self.assertIsNone(record['machine_x_micrometre'])
        self.assertEqual(grant['commissioning_attestations']['production_recipe'],
                         'NOT_APPROVED_NOT_REQUIRED_FOR_STATIC')

    def test_recovery_preflight_conflict_never_reaches_bit_owner(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        data=control.BootRecoveryRequest(machine_id='BLISTER-01',
            confirmation='RECOVER BOOT HOLD 310 EMPTY',
            legacy_attestation='SEQUENCE 1 ACCEPTED TEST NO PHYSICAL DONE')
        audit=Mock();audit.rows=[];audit.append.return_value={'event_hash':'c'*64}
        with patch.object(control,'_read',return_value=self.launcher), \
             patch.object(control,'legacy_sequence1_evidence',return_value={'valid':True,'legacy_sha256':'d'*64}), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'journal_head',return_value={'valid':True,'count':2,'head':'e'*64}), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'read_reconciliation_snapshot',return_value={'coherent':False}), \
             patch.object(control,'reconcile_empty',return_value={'allowed':False,'conflicts':['TORN']}), \
             patch.object(control,'CommissioningBitOwner',side_effect=AssertionError('NO WRITE OWNER')):
            with self.assertRaises(HTTPException) as caught:
                control.recover_boot_hold(data,request,session)
        self.assertEqual(caught.exception.status_code,409)

    def test_uncertain_recovery_blocks_retry_before_transport_or_new_audit(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        data=control.BootRecoveryRequest(machine_id='BLISTER-01',
            confirmation='RECOVER BOOT HOLD 310 EMPTY',
            legacy_attestation='SEQUENCE 1 ACCEPTED TEST NO PHYSICAL DONE')
        audit=Mock();audit.rows=[{'event':'RECOVERY_PREPARED','event_index':3,
            'event_hash':'a'*64},{'event':'RECOVERY_UNCERTAIN','event_index':4,
            'event_hash':'b'*64}]
        with patch.object(control,'_read',return_value=self.launcher), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'_exchange',side_effect=AssertionError('NO RETRY TRANSPORT')):
            with self.assertRaises(HTTPException) as caught:
                control.recover_boot_hold(data,request,session)
        self.assertEqual(caught.exception.status_code,409)
        self.assertIn('retry prohibited',caught.exception.detail)
        audit.append.assert_not_called()

    def test_partial_recovery_cannot_authorize_static_job(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        data=control.StaticAuthorizeRequest(machine_id='BLISTER-01',
            confirmation='AUTHORIZE ONE STATIC MOTION JOB',
            physical_confirmation='NO BLISTER UNDER TOOL AND AREA CLEAR',
            qd75_confirmation='QD75 NATIVE INTERFACE APPROVED',
            safety_confirmation='AUTO SAFETY HANDSHAKE APPROVED',
            static_route_confirmation='STATIC CLASS 2 DATA 5 6 5 APPROVED')
        audit=Mock();audit.rows=[{'event':'RECOVERY_PREPARED','event_index':3,
            'event_hash':'a'*64},{'event':'RECOVERY_PARTIAL_OBSERVED','event_index':4,
            'event_hash':'b'*64}]
        with patch.object(control,'_read',return_value=self.launcher), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'_exchange',side_effect=AssertionError('NO PLC I/O')):
            with self.assertRaises(HTTPException) as caught:
                control.authorize_static_commissioning(data,request,session)
        self.assertEqual(caught.exception.status_code,409)
        self.assertIn('PARTIAL_UNRESOLVED',caught.exception.detail)

    def test_epoch_bootstrap_endpoint_allocates_after_preflight_and_calls_one_owner(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        data=control.EpochBootstrapRequest(machine_id='BLISTER-01',
            confirmation='RESUME EPOCH BOOTSTRAP ONCE')
        audit=Mock();audit.rows=[{'event':'RECOVERY_PREPARED','event_index':3,
            'event_hash':'a'*64},{'event':'RECOVERY_PARTIAL_OBSERVED','event_index':23,
            'event_hash':'b'*64},{'event':'EPOCH_BOOTSTRAP_ALLOCATED','event_index':24,
            'event_hash':'c'*64,'details':{'epoch':2017467656,'transaction_id':9}},
            {'event':'EPOCH_BOOTSTRAP_COMMITTED','event_index':26,'event_hash':'d'*64,
             'details':{'epoch':2017467656,'transaction_id':9}}]
        owner_context=MagicMock();owned=Mock(active=True)
        owner_context.__enter__.return_value=owned
        bit_owner=Mock();bit_owner.bootstrap_epoch_resume.return_value={
            'state':'EPOCH_BOOTSTRAP_COMMITTED','write_attempt_count':3}
        resolved={'authority_kind':'STATIC_COMMISSIONING','consumed':True,
                  'reconciled':True,'revoked':True,'attempt_started':True}
        def read(path):
            if path==control.LAUNCHER_STATE:return self.launcher
            if path==control.CONTROL_STATE:return resolved
        identity={'epoch':5,'lease':1,'transaction_id':6,'predecessor_epoch':2017467656,
                  'allocation_event_hash':'e'*64}
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'legacy_sequence1_evidence',return_value={'valid':True,'epoch':1793608617}), \
             patch.object(control,'journal_head',return_value={'valid':True,'count':23,'head':'d'*64}), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'read_reconciliation_snapshot',return_value={'coherent':True}), \
             patch.object(control,'reconcile_partial_bootstrap',return_value={'allowed':True,'status':'BOOT_HOLD_READY','evidence':{'predecessor_epoch':2017467656}}), \
             patch.object(control,'_unresolved_static_jobs',return_value=()) as unresolved, \
             patch.object(control,'allocate_epoch_bootstrap_identity',return_value=identity) as allocate, \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'CommissioningBitOwner',return_value=bit_owner):
            result=control.epoch_bootstrap_resume(data,request,session)
        self.assertTrue(result['bootstrap_committed']);self.assertTrue(result['plc_write_attempted'])
        unresolved.assert_called_once_with(resolved,audit)
        allocate.assert_called_once();bit_owner.bootstrap_epoch_resume.assert_called_once()
        self.assertEqual(allocate.call_args.kwargs['predecessor_epoch'],2017467656)

    def test_resolved_static_job_requires_exact_durable_reconciliation(self):
        root=Path('.runtime/production-control/offline-tests')/uuid4().hex
        audit=control.AuthorityAudit(root/'audit.jsonl')
        job_id=str(uuid4());identity=f'4:1:2:{job_id}'
        actor=dict(actor_id='u1',actor_name='manager')
        audit.append('PRODUCTION_TX_PREPARED',**actor,details={
            'transaction_identity':identity,'sequence':2,'epoch':4,'lease':1})
        grant={'authority_kind':'STATIC_COMMISSIONING','job_id':job_id,
            'attempt_started':True,'consumed':True,'reconciled':False,'revoked':False,
            'sequence':2,'epoch':4,'lease':1,
            'outcome':{'transaction_identity':identity}}
        self.assertEqual(control._unresolved_static_jobs(grant,audit),(identity,))
        details={'transaction_identity':identity,'sequence':2,'epoch':4,'lease':1,
            'state':'REJECTED_BY_PLC_RECEIVER','allowed':True,
            'physical_done':'NOT_CLAIMED','motion_done':'NOT_CLAIMED',
            'job_done':'NOT_CLAIMED'}
        row=audit.append('PRODUCTION_TX_RECONCILED_REJECTED',**actor,details=details)
        grant.update(reconciled=True,revoked=True,reconciliation=details,
                     reconciliation_event_hash=row['event_hash'])
        self.assertEqual(control._unresolved_static_jobs(grant,audit),())
        for mutation in (
            {'reconciliation_event_hash':'0'*64},
            {'reconciliation_event_hash':None},
            {'reconciled':False},
            {'revoked':False},
        ):
            bad=dict(grant,**mutation)
            self.assertEqual(control._unresolved_static_jobs(bad,audit),(identity,))
        other='4:1:3:unresolved-job'
        audit.append('PRODUCTION_TX_PREPARED',**actor,details={
            'transaction_identity':other,'sequence':3,'epoch':4,'lease':1})
        self.assertEqual(control._unresolved_static_jobs(grant,audit),(other,))

    def test_tampered_authority_chain_cannot_be_used_as_resolution_evidence(self):
        root=Path('.runtime/production-control/offline-tests')/uuid4().hex
        path=root/'audit.jsonl';audit=control.AuthorityAudit(path)
        audit.append('PRODUCTION_TX_PREPARED',actor_id='u1',actor_name='manager',
            details={'transaction_identity':'4:1:2:job'})
        path.write_text(path.read_text().replace('4:1:2:job','4:1:2:other'),encoding='utf-8')
        with self.assertRaises(ValueError):control.AuthorityAudit(path)

    def test_epoch_bootstrap_preflight_read_failure_is_structured_and_prewrite(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        data=control.EpochBootstrapRequest(machine_id='BLISTER-01',
            confirmation='RESUME EPOCH BOOTSTRAP ONCE')
        audit=Mock();audit.rows=[{'event':'RECOVERY_PREPARED','event_index':3,
            'event_hash':'a'*64},{'event':'RECOVERY_PARTIAL_OBSERVED','event_index':23,
            'event_hash':'b'*64}]
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        def read(path): return self.launcher if path==control.LAUNCHER_STATE else None
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'legacy_sequence1_evidence',return_value={'valid':True,'epoch':1793608617}), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'read_reconciliation_snapshot',side_effect=ValueError('allowlist rejected')), \
             patch.object(control,'allocate_epoch_bootstrap_identity') as allocate, \
             patch.object(control,'CommissioningBitOwner') as bit_owner:
            with self.assertRaises(HTTPException) as caught:
                control.epoch_bootstrap_resume(data,request,session)
        self.assertEqual(caught.exception.status_code,503)
        self.assertEqual(caught.exception.detail['code'],'EPOCH_BOOTSTRAP_PREFLIGHT_READ_FAILED')
        self.assertFalse(caught.exception.detail['plc_write_attempted'])
        self.assertFalse(caught.exception.detail['identity_allocated'])
        allocate.assert_not_called();bit_owner.assert_not_called()
        self.assertEqual(audit.append.call_args.args[0],'EPOCH_BOOTSTRAP_BLOCKED_PREFLIGHT')

    def test_static_dispatch_withdraws_approvals_and_never_sends_when_ready_is_false(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4())
        grant=dict(authority_kind='STATIC_COMMISSIONING',operator_session_id=str(session.id),
            launcher_session_id='launcher-session-1',
            expires_at_utc=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat(),
            consumed=False,revoked=False,attempt_started=False,
            commissioning_record={'job_id':job_id})
        pre={'commissioning_bits':{key:False for key in
             ('m1305','m1306','m1307','m1314','m1319','m1339')}}
        post={'commissioning_bits':dict(pre['commissioning_bits'],
              m1305=True,m1307=True,m1314=True,m1302=False)}
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        bit_owner=Mock()
        bit_owner.set_static_commissioning_approvals.side_effect=[
            {'state':'STATIC_APPROVAL_COMMITTED'},
            {'state':'STATIC_APPROVAL_WITHDRAWN'}]
        stored=[]
        def read(path):
            if path==control.LAUNCHER_STATE:return self.launcher
            if path==control.CONTROL_STATE:return grant
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic',side_effect=lambda path,value:stored.append(value.copy())), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'AuthorityAudit',return_value=Mock(rows=[])), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'CommissioningBitOwner',return_value=bit_owner), \
             patch.object(control,'read_reconciliation_snapshot',side_effect=[pre,post]), \
             patch.object(control,'OneJobProductionSender',side_effect=AssertionError('NO SEND')):
            result=control.dispatch_static_commissioning(
                control.StaticActionRequest(confirmation='DISPATCH ONE STATIC MOTION JOB'),
                request,session)
        self.assertEqual(result['write_outcome'],'NOT_SENT')
        self.assertEqual(result['status']['state'],'STATIC_AUTO_READY_BLOCKED')
        self.assertTrue(stored[-1]['consumed'])
        self.assertEqual(bit_owner.set_static_commissioning_approvals.call_count,2)

    def test_static_dispatch_rejects_ended_launcher_before_transport(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        ended=dict(self.launcher,status='ERROR',reason='COORDINATOR_FAILED')
        with patch.object(control,'_read',return_value=ended), \
             patch.object(control,'_exchange',side_effect=AssertionError('NO PLC I/O')):
            with self.assertRaises(HTTPException) as caught:
                control.dispatch_static_commissioning(
                    control.StaticActionRequest(confirmation='DISPATCH ONE STATIC MOTION JOB'),
                    request,session)
        self.assertEqual(caught.exception.status_code,409)

    def test_cross_session_rejected_recovery_withdraws_then_appends_truthful_result(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4())
        old_operator_session=str(uuid4())
        grant=dict(authority_kind='STATIC_COMMISSIONING',operator_session_id=old_operator_session,
            launcher_session_id='old-launcher',machine_id='BLISTER-01',
            expires_at_utc='2020-01-01T00:00:00Z',one_job=True,operator_role='MANAGER',
            operator_id='old-user',operator_name='old-manager',consumed=True,revoked=False,
            wire_words=[0]*64,sequence=2,epoch=4134101125,lease=1,
            outcome={'transaction_identity':f'4134101125:1:2:{job_id}'},
            commissioning_record={'job_id':job_id},job_id=job_id,reconciled=False)
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        bit_owner=Mock();bit_owner.set_static_commissioning_approvals.return_value={
            'state':'STATIC_APPROVAL_WITHDRAWN','attempted':[1314,1307,1305]}
        identity=grant['outcome']['transaction_identity']
        audit=Mock(rows=[
            {'event':'PRODUCTION_TX_PREPARED','event_index':34,'event_hash':'a'*64,
             'details':{'transaction_identity':identity}},
            {'event':'PRODUCTION_TX_UNCERTAIN','event_index':35,'event_hash':'b'*64,
             'details':{'transaction_identity':identity,'sequence':2,
                        'state':'UNCERTAIN_EXECUTOR_READBACK'}}])
        audit.append.side_effect=[{'event_hash':'c'*64},{'event_hash':'d'*64}]
        pre_bits={'m1339':False,'m1305':True,'m1307':True,'m1314':True,
                  'm1306':False,'m1319':False}
        post_bits={key:False for key in pre_bits}
        snapshots=[{'coherent':True,'d270':0,'accepted_count':0,'history_high_water':0,
                    'commissioning_bits':pre_bits},
                   {'coherent':True,'d270':0,'accepted_count':0,'history_high_water':0,
                    'commissioning_bits':post_bits}]
        stored=[]
        def read(path):
            if path==control.LAUNCHER_STATE:return self.launcher
            if path==control.CONTROL_STATE:return grant
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic',side_effect=lambda p,v:stored.append(v.copy())), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'CommissioningBitOwner',return_value=bit_owner), \
             patch.object(control,'read_reconciliation_snapshot',side_effect=snapshots), \
             patch.object(control,'reconcile_receiver_rejection',return_value={
                 'allowed':True,'state':'REJECTED_BY_PLC_RECEIVER','sequence':2,
                 'physical_done':'NOT_CLAIMED','automatic_retry':False}):
            result=control.reconcile_rejected_static_commissioning(
                control.RejectedStaticRecoveryRequest(machine_id='BLISTER-01',job_id=job_id,
                    confirmation='RECONCILE REJECTED STATIC JOB WITHOUT DONE'),
                request,session)
        self.assertEqual(result['status']['state'],'REJECTED_BY_PLC_RECEIVER')
        self.assertEqual([call.args[0] for call in audit.append.call_args_list],
                         ['PRODUCTION_REJECTION_RECONCILIATION_PREPARED',
                          'PRODUCTION_TX_RECONCILED_REJECTED'])
        self.assertTrue(stored[-1]['reconciled']);self.assertTrue(stored[-1]['revoked'])
        self.assertEqual(stored[-1]['operator_session_id'],old_operator_session)
        self.assertEqual(stored[-1]['physical_done'],'NOT_CLAIMED')
        recovery_grant=bit_owner.set_static_commissioning_approvals.call_args.args[1]
        self.assertEqual(recovery_grant['operator_session_id'],str(session.id))
        self.assertEqual(bit_owner.set_static_commissioning_approvals.call_args.args[0],False)

    def test_rejected_recovery_wrong_uuid_and_expired_current_session_are_prewrite(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        job_id=str(uuid4())
        grant={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':job_id,'consumed':True,'reconciled':False,'revoked':False,
            'wire_words':[0]*64}
        def read(path):
            if path==control.LAUNCHER_STATE:return self.launcher
            if path==control.CONTROL_STATE:return grant
        for supplied,expires,role,status in (
            (str(uuid4()),datetime.now(timezone.utc)+timedelta(hours=1),'MANAGER',409),
            (job_id,datetime.now(timezone.utc)-timedelta(seconds=1),'MANAGER',403),
            (job_id,datetime.now(timezone.utc)+timedelta(hours=1),'OBSERVER',403)):
            session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',
                role=role,expires_at=expires)
            with self.subTest(status=status),patch.object(control,'_read',side_effect=read), \
                 patch.object(control,'_exchange',side_effect=AssertionError('NO PLC I/O')):
                with self.assertRaises(HTTPException) as caught:
                    control.reconcile_rejected_static_commissioning(
                        control.RejectedStaticRecoveryRequest(machine_id='BLISTER-01',
                            job_id=supplied,
                            confirmation='RECONCILE REJECTED STATIC JOB WITHOUT DONE'),
                        request,session)
            self.assertEqual(caught.exception.status_code,status)

    def test_rejected_recovery_partial_withdrawal_is_uncertain_and_not_committed(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',role='MANAGER',
            expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4());identity=f'4:1:2:{job_id}'
        grant={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':job_id,'commissioning_record':{'job_id':job_id},'one_job':True,
            'operator_id':'old','operator_name':'old','operator_role':'MANAGER',
            'operator_session_id':'old-session','launcher_session_id':'old-launcher',
            'consumed':True,'reconciled':False,'revoked':False,'wire_words':[0]*64,
            'sequence':2,'epoch':4,'lease':1,'outcome':{'transaction_identity':identity}}
        rows=[{'event':'PRODUCTION_TX_PREPARED','details':{'transaction_identity':identity}},
              {'event':'PRODUCTION_TX_UNCERTAIN','event_index':35,'event_hash':'b',
               'details':{'transaction_identity':identity,'sequence':2,
                          'state':'UNCERTAIN_EXECUTOR_READBACK'}}]
        audit=Mock(rows=rows);audit.append.side_effect=[{'event_hash':'c'},{'event_hash':'d'}]
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        bit_owner=Mock();bit_owner.set_static_commissioning_approvals.return_value={
            'state':'STATIC_APPROVAL_UNCERTAIN_READBACK','attempted':[1314],
            'automatic_retry':False}
        snapshot={'coherent':True,'d270':0,'accepted_count':0,'history_high_water':0,
            'commissioning_bits':{
            'm1339':False,'m1305':True,'m1307':True,'m1314':True,
            'm1306':False,'m1319':False}}
        def read(path):
            if path==control.LAUNCHER_STATE:return self.launcher
            if path==control.CONTROL_STATE:return grant
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic') as write, \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'CommissioningBitOwner',return_value=bit_owner), \
             patch.object(control,'read_reconciliation_snapshot',return_value=snapshot), \
             patch.object(control,'reconcile_receiver_rejection',return_value={
                 'allowed':True,'conflicts':[]}):
            result=control.reconcile_rejected_static_commissioning(
                control.RejectedStaticRecoveryRequest(machine_id='BLISTER-01',job_id=job_id,
                    confirmation='RECONCILE REJECTED STATIC JOB WITHOUT DONE'),request,session)
        self.assertEqual(result['status']['state'],
                         'REJECTION_RECONCILIATION_WITHDRAWAL_UNCERTAIN')
        self.assertEqual(audit.append.call_args_list[-1].args[0],
                         'PRODUCTION_REJECTION_RECONCILIATION_UNCERTAIN')
        write.assert_not_called()

    def test_partial_withdrawal_resume_cross_session_writes_only_remaining_bits(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='new-manager',
            role='MANAGER',expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4());identity=f'4:1:2:{job_id}'
        grant={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':job_id,'commissioning_record':{'job_id':job_id},'one_job':True,
            'operator_id':'old','operator_name':'old','operator_role':'MANAGER',
            'operator_session_id':'old-session','launcher_session_id':'old-launcher',
            'consumed':True,'reconciled':False,'revoked':False,'wire_words':[0]*64,
            'sequence':2,'epoch':4,'lease':1,'outcome':{'transaction_identity':identity}}
        rows=[
            {'event':'PRODUCTION_TX_PREPARED','event_index':34,'event_hash':'a',
             'details':{'transaction_identity':identity}},
            {'event':'PRODUCTION_TX_UNCERTAIN','event_index':35,'event_hash':'b',
             'details':{'transaction_identity':identity,'sequence':2,
                        'state':'UNCERTAIN_EXECUTOR_READBACK'}},
            {'event':'PRODUCTION_REJECTION_RECONCILIATION_PREPARED','event_index':37,
             'event_hash':'c','details':{'transaction_identity':identity}},
            {'event':'STATIC_APPROVAL_WITHDRAWAL_PREPARED','event_index':38,
             'event_hash':'d','details':{'job_id':job_id,'enabled':False}},
            {'event':'STATIC_APPROVAL_UNCERTAIN','event_index':39,'event_hash':'e',
             'details':{'attempted':[1314],'step_readback':[],'error_type':'ValueError'}},
            {'event':'PRODUCTION_REJECTION_RECONCILIATION_UNCERTAIN','event_index':40,
             'event_hash':'f','details':{'transaction_identity':identity,
                                        'prepared_event_hash':'c'}}]
        audit=Mock(rows=rows);audit.append.side_effect=[{'event_hash':'g'},{'event_hash':'h'}]
        pre={'coherent':True,'d270':0,'accepted_count':0,'history_high_water':0,
            'commissioning_bits':{'m1339':False,'m1314':False,'m1307':True,
                'm1305':True,'m1306':False,'m1319':False}}
        post={'coherent':True,'d270':0,'accepted_count':0,'history_high_water':0,
            'commissioning_bits':{key:False for key in
                ('m1339','m1314','m1307','m1305','m1306','m1319')}}
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        bit_owner=Mock();bit_owner.resume_static_commissioning_withdrawal.return_value={
            'state':'STATIC_APPROVAL_WITHDRAWAL_RESUMED','attempted':[1307,1305]}
        stored=[]
        def read(path):
            if path==control.LAUNCHER_STATE:return self.launcher
            if path==control.CONTROL_STATE:return grant
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic',side_effect=lambda p,v:stored.append(v.copy())), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'CommissioningBitOwner',return_value=bit_owner), \
             patch.object(control,'read_reconciliation_snapshot',side_effect=[pre,post]), \
             patch.object(control,'reconcile_receiver_rejection',return_value={
                 'allowed':True,'state':'REJECTED_BY_PLC_RECEIVER','conflicts':[]}):
            result=control.resume_rejected_static_withdrawal(
                control.RejectedStaticRecoveryRequest(machine_id='BLISTER-01',job_id=job_id,
                    confirmation='RESUME REJECTED WITHDRAWAL M1307 M1305 WITHOUT DONE'),
                request,session)
        self.assertEqual(result['status']['state'],'REJECTED_BY_PLC_RECEIVER')
        self.assertEqual([call.args[0] for call in audit.append.call_args_list],
            ['PRODUCTION_REJECTION_WITHDRAWAL_RESUME_PREPARED',
             'PRODUCTION_TX_RECONCILED_REJECTED'])
        bit_owner.set_static_commissioning_approvals.assert_not_called()
        self.assertEqual(bit_owner.resume_static_commissioning_withdrawal.call_args.args[0]
                         ['operator_session_id'],str(session.id))
        self.assertTrue(stored[-1]['reconciled']);self.assertTrue(stored[-1]['revoked'])
        self.assertEqual(stored[-1]['physical_done'],'NOT_CLAIMED')

    def test_status_hides_malformed_grant_instead_of_showing_undefined_active(self):
        malformed={'revoked':False,'consumed':False,'expires_at_utc':'2099-01-01T00:00:00Z'}
        audit=Mock(rows=[])
        def read(path):
            return self.launcher if path==control.LAUNCHER_STATE else malformed
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'AuthorityAudit',return_value=audit):
            status=control.status_value()
        self.assertIsNone(status['grant'])
        self.assertEqual(status['reason'],'INVALID_OR_EXPIRED_GRANT')

    def test_historical_bootstrap_commit_is_not_current_plc_ready(self):
        launcher=dict(self.launcher,canonical_runtime_session_id='runtime-1')
        canonical={'runtime_session_id':'runtime-1','state':'RUNNING',
            'generated_at_utc':datetime.now(timezone.utc).isoformat(),
            'plc':{'status':'CONNECTED','reconciliation':{'coherent':True,'stale':False,
                'epoch':2017467656,'lease':0,'bridge_words':[900,900,310,0,0,0,1],
                'commissioning_bits':{'m892':False,'m896':True,'m897':False,'m410':False},
                'active_identity':None,
                'queue_identity':None,'quarantine_identity':None,'terminal_identity':None,
                'd200':10,'d270':0,'accepted_count':0,'history_high_water':0,
                'executor':{'snapshot_valid':True,'executor_state':0},
                'bridge_timeouts':[20,200],
                'ack_words':[0]*16}}}
        bootstrap={'state':'COMMITTED','epoch':2017467656,'transaction_id':9,
                   'retry_prohibited':True,'terminal_event_hash':'a'*64}
        def read(path):
            if path==control.LAUNCHER_STATE:return launcher
            if path==control.CANONICAL_STATUS:return canonical
        with patch.object(control,'_read',side_effect=read):
            result=control._bootstrap_live_readback(launcher,bootstrap)
        self.assertFalse(result['verified'])
        self.assertIn('DURABLE_BOOTSTRAP_NOT_CURRENT_PLC_IDENTITY',result['reasons'])
        self.assertIn('PLC_BOOT_HOLD_ACTIVE',result['reasons'])
        self.assertTrue(result['resume_candidate'])


    def test_expired_static_grant_exposes_terminal_closure_without_dispatch_authority(self):
        grant={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':str(uuid4()),'grant_id':str(uuid4()),'consumed':True,
            'reconciled':False,'revoked':False,'operator_session_id':'old-web',
            'launcher_session_id':'historical-launcher','sequence':3,
            'expires_at_utc':'2020-01-01T00:00:00Z'}
        audit=Mock(rows=[])
        def read(path):
            return self.launcher if path==control.LAUNCHER_STATE else grant
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'static_state125_closure_audit',return_value={
                 'eligible':True,'conflicts':[]}), \
             patch.object(control,'rejected_static_recovery_audit',return_value={
                 'eligible':False,'conflicts':['NOT_REJECTED']}), \
             patch.object(control,'rejected_static_withdrawal_resume_audit',return_value={
                 'eligible':False,'conflicts':['NOT_PARTIAL']}), \
             patch.object(control,'_bootstrap_live_readback',return_value={
                 'verified':True,'resume_candidate':False,'reasons':[]}):
            status=control.status_value()
        self.assertIsNone(status['grant'])
        self.assertTrue(status['static_terminal_closure']['available'])
        self.assertTrue(status['static_terminal_closure']['expired'])
        self.assertTrue(status['static_terminal_closure']['cross_launcher'])
        self.assertEqual(status['static_terminal_closure']['current_launcher_session_id'],
                         'launcher-session-1')
        self.assertEqual(status['reason'],'STATIC_STATE125_CLOSURE_REQUIRED')

    def test_terminal_closure_reports_launcher_not_ready_as_exact_blocker(self):
        launcher=dict(self.launcher,status='ERROR',reason='CANONICAL_RUNTIME_ERROR')
        grant={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':str(uuid4()),'consumed':True,'reconciled':False,'revoked':False,
            'operator_session_id':'old-web','launcher_session_id':'old-launcher',
            'sequence':3,'expires_at_utc':'2020-01-01T00:00:00Z'}
        def read(path):return launcher if path==control.LAUNCHER_STATE else grant
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'AuthorityAudit',return_value=Mock(rows=[])), \
             patch.object(control,'static_state125_closure_audit',return_value={
                 'eligible':True,'conflicts':[]}), \
             patch.object(control,'rejected_static_recovery_audit',return_value={
                 'eligible':False,'conflicts':[]}), \
             patch.object(control,'rejected_static_withdrawal_resume_audit',return_value={
                 'eligible':False,'conflicts':[]}):
            status=control.status_value()
        self.assertFalse(status['static_terminal_closure']['available'])
        self.assertEqual(status['static_terminal_closure']['state'],'BLOCKED')
        self.assertEqual(status['static_terminal_closure']['conflicts'],
                         ['LAUNCHER_NOT_AUTHORITATIVE_READY'])
        self.assertEqual(status['reason'],
                         'STATIC_STATE125_CLOSURE_LAUNCHER_NOT_READY')

    def test_state125_cancel_allows_cross_launcher_recovery_and_commits_after_withdrawal(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='new-manager',
            role='MANAGER',expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4());identity=f'7:1:3:{job_id}';words=[1]*64
        grant={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':job_id,'commissioning_record':{'job_id':job_id},
            'operator_id':str(session.user_id),'operator_name':'old','operator_session_id':'old-web',
            'launcher_session_id':'historical-launcher','consumed':True,
            'reconciled':False,'revoked':False,'sequence':3,'epoch':7,'lease':1,
            'expires_at_utc':'2020-01-01T00:00:00Z','wire_words':words,
            'outcome':{'state':'PLC_RECEIVED_CORRELATED','transaction_identity':identity}}
        snapshot={'coherent':True,'stale':False,'epoch':7,'lease':1,'d270':0,
            'executor':{'executor_state':125,'reason_code':1105},
            'bridge_words':[900,900,1105,0,0,0,1],
            'quarantine_identity':words,'active_identity':None,'queue_identity':None,
            'terminal_identity':words,'commissioning_bits':{'m1339':False}}
        def read(path):
            return self.launcher if path==control.LAUNCHER_STATE else grant
        audit=Mock(rows=[]);audit.append.return_value={'event_hash':'f'*64}
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        bit_owner=Mock()
        bit_owner.attest_motion_only_hold.return_value={'state':'MOTION_ONLY_ATTESTED'}
        bit_owner.cancel_motion_only_hold.return_value={
            'state':'MOTION_ONLY_CANCELLED_COMMITTED','physical_done':'NOT_CLAIMED'}
        bit_owner.set_static_commissioning_approvals.return_value={
            'state':'STATIC_APPROVAL_WITHDRAWN'}
        stored=[]
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic',side_effect=lambda p,v:stored.append(v.copy())), \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'static_state125_closure_audit',return_value={
                 'eligible':True,'conflicts':[]}), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'CommissioningBitOwner',return_value=bit_owner), \
             patch.object(control,'read_reconciliation_snapshot',return_value=snapshot):
            result=control.cancel_static_commissioning(
                control.StaticCancelRequest(machine_id='BLISTER-01',job_id=job_id,
                    confirmation='CANCEL MOTION ONLY HOLD AS NOT DONE'),request,session)
        self.assertEqual(result['status']['state'],'STATE125_CLOSURE_COMMITTED')
        self.assertTrue(stored[-1]['reconciled']);self.assertTrue(stored[-1]['revoked'])
        self.assertEqual(stored[-1]['physical_done'],'NOT_CLAIMED')
        closure_grant=bit_owner.attest_motion_only_hold.call_args.args[1]
        self.assertEqual(closure_grant['operator_session_id'],str(session.id))
        self.assertEqual(grant['operator_session_id'],'old-web')
        self.assertEqual([call.args[0] for call in audit.append.call_args_list],
            ['STATE125_CROSS_LAUNCHER_CLOSURE_AUTHORIZED',
             'PRODUCTION_TX_RECONCILED_STATE125_CANCELLED'])
        authorization=audit.append.call_args_list[0].kwargs['details']
        self.assertEqual(authorization['historical_launcher_session_id'],
                         'historical-launcher')
        self.assertEqual(authorization['recovery_launcher_session_id'],
                         'launcher-session-1')
        self.assertFalse(authorization['dispatch_authority_restored'])
        self.assertFalse(authorization['motion_permit_granted'])

    def test_state125_cancel_wrong_identity_and_double_cancel_are_prewrite(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',
            role='MANAGER',expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4())
        base={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':job_id,'launcher_session_id':'launcher-session-1','consumed':True,
            'operator_id':str(session.user_id),'reconciled':False,'revoked':False,
            'wire_words':[1]*64}
        for supplied,changes in ((str(uuid4()),{}),(job_id,{'reconciled':True}),
                                 (job_id,{'operator_id':'different-manager'})):
            grant=dict(base,**changes)
            def read(path, grant=grant):
                return self.launcher if path==control.LAUNCHER_STATE else grant
            with self.subTest(supplied=supplied,changes=changes), \
                 patch.object(control,'_read',side_effect=read), \
                 patch.object(control,'_exchange',side_effect=AssertionError('NO PLC I/O')):
                with self.assertRaises(HTTPException) as caught:
                    control.cancel_static_commissioning(
                        control.StaticCancelRequest(machine_id='BLISTER-01',job_id=supplied,
                            confirmation='CANCEL MOTION ONLY HOLD AS NOT DONE'),request,session)
            self.assertEqual(caught.exception.status_code,409)

    def test_state125_cancel_bad_plc_preflight_never_reaches_bit_owner(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',
            role='MANAGER',expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4());grant={'authority_kind':'STATIC_COMMISSIONING',
            'machine_id':'BLISTER-01','job_id':job_id,
            'launcher_session_id':'historical-launcher','consumed':True,
            'operator_id':str(session.user_id),'reconciled':False,'revoked':False,
            'wire_words':[1]*64}
        def read(path):return self.launcher if path==control.LAUNCHER_STATE else grant
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'AuthorityAudit',return_value=Mock(rows=[])), \
             patch.object(control,'static_state125_closure_audit',return_value={
                 'eligible':True,'conflicts':[]}), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'read_reconciliation_snapshot',return_value={
                 'coherent':True,'stale':False}), \
             patch.object(control,'CommissioningBitOwner',
                          side_effect=AssertionError('NO PLC WRITE OWNER')):
            with self.assertRaises(HTTPException) as caught:
                control.cancel_static_commissioning(
                    control.StaticCancelRequest(machine_id='BLISTER-01',job_id=job_id,
                        confirmation='CANCEL MOTION ONLY HOLD AS NOT DONE'),request,session)
        self.assertEqual(caught.exception.status_code,409)

    def test_state125_cancel_uncertain_withdrawal_does_not_reconcile(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',
            role='MANAGER',expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4());words=[1]*64
        grant={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':job_id,'commissioning_record':{'job_id':job_id},
            'operator_id':str(session.user_id),'operator_name':'old','operator_session_id':'old-web',
            'launcher_session_id':'launcher-session-1','consumed':True,
            'reconciled':False,'revoked':False,'sequence':3,'epoch':7,'lease':1,
            'wire_words':words,'outcome':{'state':'PLC_RECEIVED_CORRELATED',
                'transaction_identity':f'7:1:3:{job_id}'}}
        snapshot={'coherent':True,'stale':False,'epoch':7,'lease':1,'d270':0,
            'executor':{'executor_state':125,'reason_code':1105},
            'bridge_words':[900,900,1105], 'quarantine_identity':words,
            'active_identity':None,'queue_identity':None,'terminal_identity':words,
            'commissioning_bits':{'m1339':False}}
        def read(path):return self.launcher if path==control.LAUNCHER_STATE else grant
        audit=Mock(rows=[])
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        bit_owner=Mock()
        bit_owner.attest_motion_only_hold.return_value={'state':'MOTION_ONLY_ATTESTED'}
        bit_owner.cancel_motion_only_hold.return_value={
            'state':'MOTION_ONLY_CANCELLED_COMMITTED'}
        bit_owner.set_static_commissioning_approvals.return_value={
            'state':'STATIC_APPROVAL_UNCERTAIN_READBACK','automatic_retry':False}
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic') as write, \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'static_state125_closure_audit',return_value={
                 'eligible':True,'conflicts':[]}), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'CommissioningBitOwner',return_value=bit_owner), \
             patch.object(control,'read_reconciliation_snapshot',return_value=snapshot):
            result=control.cancel_static_commissioning(
                control.StaticCancelRequest(machine_id='BLISTER-01',job_id=job_id,
                    confirmation='CANCEL MOTION ONLY HOLD AS NOT DONE'),request,session)
        self.assertEqual(result['status']['state'],
                         'STATE125_CLOSURE_APPROVAL_WITHDRAWAL_UNCERTAIN')
        self.assertFalse(result['automatic_retry']);write.assert_not_called()
        audit.append.assert_not_called()

    def test_state125_cancel_second_readback_change_blocks_cancel_write(self):
        request=SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'))
        session=SimpleNamespace(id=uuid4(),user_id=uuid4(),username='manager',
            role='MANAGER',expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        job_id=str(uuid4());words=[1]*64
        grant={'authority_kind':'STATIC_COMMISSIONING','machine_id':'BLISTER-01',
            'job_id':job_id,'commissioning_record':{'job_id':job_id},
            'operator_id':str(session.user_id),'operator_session_id':'old-web',
            'launcher_session_id':'historical-launcher','consumed':True,
            'reconciled':False,'revoked':False,'sequence':3,'epoch':7,'lease':1,
            'wire_words':words,'outcome':{'state':'PLC_RECEIVED_CORRELATED',
                'transaction_identity':f'7:1:3:{job_id}'}}
        good={'coherent':True,'stale':False,'epoch':7,'lease':1,'d270':0,
            'executor':{'executor_state':125,'reason_code':1105},
            'bridge_words':[900,900,1105], 'quarantine_identity':words,
            'active_identity':None,'queue_identity':None,'terminal_identity':words,
            'commissioning_bits':{'m1339':False}}
        changed=dict(good,d270=1)
        def read(path):return self.launcher if path==control.LAUNCHER_STATE else grant
        audit=Mock(rows=[]);audit.append.return_value={'event_hash':'a'*64}
        owner_context=MagicMock();owner_context.__enter__.return_value=Mock(active=True)
        bit_owner=Mock();bit_owner.attest_motion_only_hold.return_value={
            'state':'MOTION_ONLY_ATTESTED'}
        with patch.object(control,'_read',side_effect=read), \
             patch.object(control,'_write_atomic') as write, \
             patch.object(control,'AuthorityAudit',return_value=audit), \
             patch.object(control,'static_state125_closure_audit',return_value={
                 'eligible':True,'conflicts':[]}), \
             patch.object(control,'_exchange',return_value=Mock()), \
             patch.object(control,'MailboxWriterOwner',return_value=owner_context), \
             patch.object(control,'CommissioningBitOwner',return_value=bit_owner), \
             patch.object(control,'read_reconciliation_snapshot',side_effect=[good,changed]):
            result=control.cancel_static_commissioning(
                control.StaticCancelRequest(machine_id='BLISTER-01',job_id=job_id,
                    confirmation='CANCEL MOTION ONLY HOLD AS NOT DONE'),request,session)
        self.assertEqual(result['status']['state'],'STATE125_CLOSURE_PRE_CANCEL_BLOCKED')
        self.assertIn('MOTION_HANDSHAKE_NOT_IDLE',result['status']['conflicts'])
        bit_owner.cancel_motion_only_hold.assert_not_called();write.assert_not_called()
        self.assertEqual([call.args[0] for call in audit.append.call_args_list],
            ['STATE125_CROSS_LAUNCHER_CLOSURE_AUTHORIZED',
             'MOTION_ONLY_CANCELLATION_BLOCKED_PREFLIGHT'])


if __name__=='__main__': unittest.main()
