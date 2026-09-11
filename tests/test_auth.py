"""Actual ASGI requests without sockets, PostgreSQL, or new HTTP test dependencies."""
import asyncio
import copy
import json
import unittest
from contextlib import contextmanager
from datetime import timedelta
from http.cookies import SimpleCookie
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from core.auth import verify_password
from core.settings import WEB_ORIGIN
from database.auth import create_user
from database.repository import create_run,record_frame
from core.models import Frame
from backend.auth import COOKIE_NAME, LOGIN_LIMITER
from backend.main import app
from database.service import empty_snapshot
from test_machine_runs import MemoryDB

PASSWORD='Offline test password 2026!'


class AuthDB(MemoryDB):
    def __init__(self):
        super().__init__()
        self.users,self.auth_sessions={},{}

    @contextmanager
    def transaction(self,**kwargs):
        saved=copy.deepcopy((self.users,self.auth_sessions))
        try:
            with super().transaction(**kwargs) as cur: yield cur
        except Exception:
            self.users,self.auth_sessions=saved
            raise

    def execute(self,sql,params=()):
        sql=' '.join(sql.split()); self.result=None
        if sql.startswith('INSERT INTO blister.users'):
            uid,name,encoded,role=params
            if any(u['username']==name for u in self.users.values()): raise ValueError('Duplicate username')
            self.users[uid]=dict(id=uid,username=name,password_hash=encoded,role=role,is_active=True,last_login_at=None)
        elif sql.startswith('SELECT id,username,password_hash,role,is_active FROM blister.users'):
            u=next((u for u in self.users.values() if u['username']==params[0]),None)
            self.result=tuple(u[k] for k in ('id','username','password_hash','role','is_active')) if u else None
        elif sql.startswith('UPDATE blister.users'):
            self.users[params[1]]['password_hash' if 'password_hash=' in sql else 'last_login_at']=params[0]
        elif sql.startswith('INSERT INTO blister.auth_sessions'):
            sid,digest,uid,expires=params
            self.auth_sessions[sid]=dict(id=sid,token_hash=digest,user_id=uid,expires_at=expires,revoked_at=None)
        elif sql.startswith('SELECT s.id,u.id,u.username,u.role,s.expires_at FROM blister.auth_sessions'):
            for s in self.auth_sessions.values():
                u=self.users[s['user_id']]
                if s['token_hash']==params[0] and s['revoked_at'] is None and s['expires_at']>self.now and u['is_active']:
                    self.result=(s['id'],u['id'],u['username'],u['role'],s['expires_at'])
        elif sql.startswith('UPDATE blister.auth_sessions'):
            key='token_hash' if 'WHERE token_hash=' in sql else 'id'
            for s in self.auth_sessions.values():
                if s[key]==params[0] and s['revoked_at'] is None:
                    s['revoked_at']=self.now
                    if 'RETURNING id' in sql: self.result=(s['id'],)
        else: return super().execute(sql,params)
        self.calls.append((sql,params))


async def asgi_request(method,path,body=None,cookie=None,csrf=None,origin=WEB_ORIGIN,extra=None):
    from urllib.parse import urlsplit
    host=urlsplit(WEB_ORIGIN).netloc
    headers={'host':host,'origin':origin,'content-type':'application/json','x-scada-request':'1'}
    if cookie: headers['cookie']=cookie
    if csrf: headers['x-csrf-token']=csrf
    if extra: headers.update(extra)
    payload=json.dumps(body).encode() if body is not None else b''
    route,_,query=path.partition('?')
    scope={'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':method,'scheme':urlsplit(WEB_ORIGIN).scheme,
           'path':route,'raw_path':route.encode(),'query_string':query.encode(),'root_path':'',
           'headers':[(k.encode(),v.encode('latin-1')) for k,v in headers.items() if v is not None],
           'client':('127.0.0.1',12345),'server':('127.0.0.1',8000)}
    sent=[]
    async def receive(): return {'type':'http.request','body':payload,'more_body':False}
    async def send(message): sent.append(message)
    await app(scope,receive,send)
    head=next(x for x in sent if x['type']=='http.response.start')
    raw=b''.join(x.get('body',b'') for x in sent if x['type']=='http.response.body')
    return head['status'],json.loads(raw) if raw else None,dict((k.decode(),v.decode()) for k,v in head['headers'])


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.runner=asyncio.Runner()
        self.runner.get_loop()  # Windows creates its internal wakeup socket before network tripwires.
        self.addCleanup(self.runner.close)
        self.db=AuthDB()
        for module in ('database.auth','database.repository','database.alarms','database.events'):
            patch(module+'.transaction',self.db.transaction).start()
        patch('psycopg2.connect',side_effect=AssertionError('Unexpected DB')).start()
        patch('requests.request',side_effect=AssertionError('Unexpected HTTP')).start()
        patch('socket.socket.connect',side_effect=AssertionError('Unexpected network')).start()
        self.addCleanup(patch.stopall)
        LOGIN_LIMITER.entries.clear()
        self.observer=create_user(username='observer-test',password=PASSWORD,role='OBSERVER')
        self.manager=create_user(username='manager-test',password=PASSWORD,role='MANAGER')

    def request(self,*args,**kwargs): return self.runner.run(asgi_request(*args,**kwargs))

    def sign_in(self,name='observer-test',password=PASSWORD,cookie=None):
        status,data,headers=self.request('POST','/auth/login',{'username':name,'password':password},cookie=cookie)
        self.assertEqual(status,200)
        jar=SimpleCookie(); jar.load(headers['set-cookie'])
        return COOKIE_NAME+'='+jar[COOKIE_NAME].value,data,headers

    def alarm(self):
        rid=create_run(flow_id='auth-test')
        record_frame(Frame(run_id=rid,seq=0,timestamp=self.db.now,machine=dict(position_x=0,speed=1000,counter=0,
                           connected=True,running=False,servo_ready=None,alarm=1)))
        return next(iter(self.db.alarm_instances))

    def audit(self,type): return [e for e in self.db.audit_events.values() if e[2]==type]

    def test_machine_history_time_filter_http_contract_for_both_roles(self):
        from datetime import datetime, timezone
        from unittest.mock import MagicMock
        for name in ('observer-test','manager-test'):
            cookie,_,_=self.sign_in(name)
            cursor=MagicMock();cursor.fetchall.return_value=[]
            with patch('database.service.transaction') as transaction:
                transaction.return_value.__enter__.return_value=cursor
                status,data,_=self.request('GET','/machine-runs?start=2026-09-01T00:00:00Z&end=2026-09-02T00:00:00Z',cookie=cookie)
                self.assertEqual((status,data),(200,[]))
                self.assertEqual(cursor.execute.call_args.args[1][2:],
                    (datetime(2026,9,1,tzinfo=timezone.utc),)*2+(datetime(2026,9,2,tzinfo=timezone.utc),)*2)
                transaction.assert_called_once_with(readonly=True)
            for query in ('start=2026-09-01T00:00:00','start=2026-09-02T00:00:00Z&end=2026-09-01T00:00:00Z','start=invalid'):
                with patch('database.service.transaction') as transaction:
                    self.assertEqual(self.request('GET','/machine-runs?'+query,cookie=cookie)[0],422)
                    transaction.assert_not_called()

    def test_hash_is_argon2id_salted_not_plaintext_and_roles_validated(self):
        hashes=[u['password_hash'] for u in self.db.users.values()]
        self.assertNotEqual(hashes[0],hashes[1])
        for encoded in hashes:
            self.assertTrue(encoded.startswith('$argon2id$'))
            self.assertNotEqual(encoded,PASSWORD)
            self.assertTrue(verify_password(encoded,PASSWORD))
            self.assertFalse(verify_password(encoded,'incorrect'))
        with self.assertRaises(ValueError): create_user(username='invalid-test',password=PASSWORD,role='ADMIN')

    def test_valid_login_me_cookie_and_no_password_hash_in_response(self):
        cookie,data,headers=self.sign_in()
        self.assertEqual(data['user'],self.observer)
        self.assertIn('HttpOnly',headers['set-cookie'])
        self.assertIn('SameSite=strict',headers['set-cookie'])
        self.assertIn('Max-Age=',headers['set-cookie'])
        self.assertEqual(headers['cache-control'],'no-store')
        status,me,_=self.request('GET','/auth/me',cookie=cookie)
        self.assertEqual(status,200)
        self.assertEqual(me,data)
        self.assertNotIn('password_hash',json.dumps(data))
        self.assertNotIn(PASSWORD,json.dumps(data))
        token=cookie.split('=',1)[1]
        self.assertNotIn(token,repr(self.db.auth_sessions))
        self.assertNotIn(token,repr(self.db.audit_events))
        audit=self.audit('LOGIN_SUCCESS')
        self.assertEqual(len(audit),1)
        self.assertEqual(audit[0][8:10],(self.observer['id'],'observer-test'))
        self.assertIsNotNone(self.db.users[self.observer['id']]['last_login_at'])

    def test_invalid_unknown_and_inactive_logins_same_rejection_no_secret_audit(self):
        cases=[('observer-test','wrong password'),('missing-test',PASSWORD),('manager-test',PASSWORD)]
        self.db.users[self.manager['id']]['is_active']=False
        for name,password in cases:
            status,data,headers=self.request('POST','/auth/login',{'username':name,'password':password})
            self.assertEqual(status,401)
            self.assertEqual(data,{'detail':'Invalid username or password'})
            self.assertNotIn('set-cookie',headers)
        self.assertEqual(len(self.audit('LOGIN_FAILED')),3)
        self.assertEqual(self.db.auth_sessions,{})
        audit=repr(self.db.audit_events)
        for forbidden in (PASSWORD,'wrong password','password_hash','missing-test'):
            self.assertNotIn(forbidden,audit)
        self.assertTrue(all(e[8] is None for e in self.audit('LOGIN_FAILED')))

    def test_logout_revokes_session_and_audits_once(self):
        cookie,data,_=self.sign_in()
        status,_,headers=self.request('POST','/auth/logout',cookie=cookie,csrf=data['csrf_token'])
        self.assertEqual(status,200)
        self.assertIn('Max-Age=0',headers['set-cookie'])
        self.assertEqual(self.request('GET','/auth/me',cookie=cookie)[0],401)
        self.assertEqual(self.request('POST','/auth/logout',cookie=cookie,csrf=data['csrf_token'])[0],401)
        self.assertEqual(len(self.audit('LOGOUT')),1)
        self.assertEqual(self.audit('LOGOUT')[0][8],self.observer['id'])

    def test_expired_invalid_revoked_and_inactive_sessions_rejected(self):
        for token in ('invalid','x'*43):
            self.assertEqual(self.request('GET','/auth/me',cookie=COOKIE_NAME+'='+token)[0],401)
        cookie,_,_=self.sign_in()
        sid=next(iter(self.db.auth_sessions))
        self.db.auth_sessions[sid]['expires_at']=self.db.now
        self.assertEqual(self.request('GET','/auth/me',cookie=cookie)[0],401)
        self.db.auth_sessions[sid]['expires_at']=self.db.now+timedelta(hours=1)
        self.db.users[self.observer['id']]['is_active']=False
        self.assertEqual(self.request('GET','/auth/me',cookie=cookie)[0],401)

    def test_successful_relogin_rotates_and_revokes_old_browser_cookie(self):
        old,_,_=self.sign_in()
        new,_,_=self.sign_in(cookie=old)
        self.assertNotEqual(old,new)
        self.assertEqual(self.request('GET','/auth/me',cookie=old)[0],401)
        self.assertEqual(self.request('GET','/auth/me',cookie=new)[0],200)

    def test_every_monitoring_route_requires_auth_including_ai(self):
        paths=['/events','/runs','/machine-runs','/snapshot','/machine-status','/analytics/all','/production-summary',
               '/vision-summary','/vision-result','/machine-data','/alarms/active','/alarms/history','/alarm-history',
               '/latest-alarm','/ai-diagnosis']
        for path in paths:
            with self.subTest(path=path): self.assertEqual(self.request('GET',path)[0],401)
        self.assertEqual(self.request('POST','/ai-chat',{'question':'Test'})[0],401)
        self.assertEqual(self.request('POST','/alarms/'+str(uuid4())+'/ack')[0],401)

    def test_both_roles_read_monitoring_and_no_get_audit_spam(self):
        for name in ('observer-test','manager-test'):
            cookie,_,_=self.sign_in(name)
            before=len(self.db.audit_events)
            with patch('backend.main.snapshot',return_value=empty_snapshot()):
                status,data,_=self.request('GET','/machine-status',cookie=cookie)
            self.assertEqual(status,200)
            self.assertEqual(data['status'],'NO_DATA')
            self.assertEqual(len(self.db.audit_events),before)

    def test_observer_ack_forbidden_manager_ack_actor_and_idempotent_audit(self):
        aid=self.alarm()
        observer,obs,_=self.sign_in()
        path='/alarms/'+aid+'/ack'
        self.assertEqual(self.request('POST',path,cookie=observer,csrf=obs['csrf_token'])[0],403)
        self.assertIsNone(self.db.alarm_instances[aid][9])
        manager,man,_=self.sign_in('manager-test')
        status,data,_=self.request('POST',path,{'username':'forged-admin','actor_id':self.observer['id']},cookie=manager,csrf=man['csrf_token'])
        self.assertEqual(status,200)
        self.assertEqual(data['acknowledged_by'],self.manager['id'])
        self.assertIsNotNone(data['acknowledged_at'])
        self.assertIsNone(data['cleared_at'])
        self.assertEqual(data['state'],'ACTIVE_ACKNOWLEDGED')
        self.assertEqual(self.request('POST',path,cookie=manager,csrf=man['csrf_token'])[0],200)
        audit=self.audit('ALARM_ACKNOWLEDGED')
        self.assertEqual(len(audit),1)
        self.assertEqual(audit[0][8:10],(self.manager['id'],'manager-test'))
        self.assertEqual(audit[0][10]['alarm_instance_id'],aid)
        self.assertEqual(self.request('POST','/alarms/'+str(uuid4())+'/ack',cookie=manager,csrf=man['csrf_token'])[0],404)

    def test_csrf_origin_and_role_rechecked_on_server(self):
        cookie,data,_=self.sign_in('manager-test')
        aid=self.alarm();path='/alarms/'+aid+'/ack'
        for csrf,origin in ((None,WEB_ORIGIN),('wrong',WEB_ORIGIN),('é',WEB_ORIGIN),(data['csrf_token'],'http://evil.invalid')):
            self.assertEqual(self.request('POST',path,cookie=cookie,csrf=csrf,origin=origin)[0],403)
        self.db.users[self.manager['id']]['role']='OBSERVER'
        self.assertEqual(self.request('POST',path,cookie=cookie,csrf=data['csrf_token'])[0],403)
        self.assertIsNone(self.db.alarm_instances[aid][9])

    def test_login_csrf_validation_errors_and_rate_limit_no_secret_echo(self):
        body={'username':'observer-test','password':PASSWORD}
        self.assertEqual(self.request('POST','/auth/login',body,origin='http://evil.invalid')[0],403)
        status,data,_=self.request('POST','/auth/login',{**body,'role':'MANAGER'})
        self.assertEqual(status,422)
        self.assertNotIn(PASSWORD,json.dumps(data))
        for _ in range(10):
            self.assertEqual(self.request('POST','/auth/login',{**body,'password':'invalid'})[0],401)
        self.assertEqual(self.request('POST','/auth/login',body)[0],429)
        self.assertEqual(len(self.audit('LOGIN_FAILED')),10)

    def test_auth_audit_hidden_from_observer_events(self):
        observer,_,_=self.sign_in()
        manager,_,_=self.sign_in('manager-test')
        status,data,_=self.request('GET','/events?category=AUTH',cookie=observer)
        self.assertEqual((status,data['items']),(200,[]))
        status,data,_=self.request('GET','/events?category=AUTH',cookie=manager)
        self.assertEqual(status,200)
        self.assertEqual(len(data['items']),2)

    def test_ack_audit_failure_rolls_back_ack(self):
        aid=self.alarm();cookie,data,_=self.sign_in('manager-test')
        execute=self.db.execute
        def failed(sql,params=()):
            if sql.startswith('INSERT INTO blister.events '): raise RuntimeError('Test audit failure')
            return execute(sql,params)
        with patch.object(self.db,'execute',side_effect=failed):
            with self.assertRaisesRegex(RuntimeError,'Test audit failure'):
                self.request('POST','/alarms/'+aid+'/ack',cookie=cookie,csrf=data['csrf_token'])
        self.assertIsNone(self.db.alarm_instances[aid][9])
        self.assertEqual(self.audit('ALARM_ACKNOWLEDGED'),[])

    def test_schema_and_no_automatic_account_creation(self):
        sql=Path('database/migrations/006_auth.sql').read_text(encoding='utf-8')
        self.assertIn("role IN ('OBSERVER','MANAGER')",sql)
        self.assertIn('username TEXT NOT NULL UNIQUE',sql)
        self.assertIn('expires_at TIMESTAMPTZ NOT NULL',sql)
        self.assertNotIn('INSERT INTO blister.users',sql)
        source=Path('database/users.py').read_text(encoding='utf-8')
        self.assertIn('getpass.getpass',source)
        self.assertNotIn("add_argument('--password'",source)
