from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from fastapi import HTTPException
import backend.production_control as control


class ProductionControlBackendTests(unittest.TestCase):
    launcher={'mode':'LOCAL_REAL_ONE_JOB','local_only':True,'machine_id':'BLISTER-01',
              'session_id':'launcher-session-1',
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


if __name__=='__main__': unittest.main()
