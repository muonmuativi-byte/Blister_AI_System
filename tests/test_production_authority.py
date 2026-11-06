import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest
from uuid import uuid4

from gateway.plc.production_authority import (AuthorityAudit, evaluate_authority,
                                               reconcile_empty)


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

    def test_hold_zero_epoch_unapproved_source_and_uncertain_block(self):
        for mutation, reason in (
            (lambda v:v['plc'].update(restart_reason=310),'PLC_HOLD_OR_RECOVERY_ACTIVE'),
            (lambda v:v['plc'].update(epoch=0),'EPOCH_OR_LEASE_INVALID'),
            (lambda v:v['eligibility'].update(source2_approved=False),'PLC_SOURCE2_PRODUCTION_NOT_APPROVED'),
            (lambda v:v.update(unresolved_jobs=('UNCERTAIN',)),'DURABLE_JOURNAL_HAS_UNRESOLVED_JOB')):
            values=self.base();mutation(values);result=evaluate_authority(**values)
            self.assertFalse(result['motion_permitted']);self.assertIn(reason,result['reason_codes'])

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
        snapshot=dict(coherent=True,stale=False,build_id=20261105,epoch=2,lease=3,
                      active_identity=None,terminal_identity=None,quarantine_identity=None)
        blocked=reconcile_empty(plc_snapshot=snapshot,lifecycle_states=[],
            journal_proof=dict(valid=True,count=0,head='0'*64),operator=dict(role='MANAGER',id='u1'))
        self.assertFalse(blocked['allowed'])
        ok=reconcile_empty(plc_snapshot=snapshot,lifecycle_states=['DONE'],
            journal_proof=dict(valid=True,count=2,head='a'*64),operator=dict(role='MANAGER',id='u1'))
        self.assertTrue(ok['allowed']);self.assertFalse(ok['recovery_write_performed'])

    def test_authority_audit_survives_restart_and_detects_tamper(self):
        root=Path('.runtime/production_control/offline-tests')/uuid4().hex
        root.mkdir(parents=True)
        path=root/'audit.jsonl'; audit=AuthorityAudit(path)
        audit.append('ONE_JOB_AUTHORIZED',actor_id='u1',actor_name='manager',details={'job':'j1'})
        self.assertEqual(len(AuthorityAudit(path).rows),1)
        path.write_text(path.read_text().replace('j1','j2'),encoding='utf-8')
        with self.assertRaises(ValueError): AuthorityAudit(path)


if __name__=='__main__': unittest.main()
