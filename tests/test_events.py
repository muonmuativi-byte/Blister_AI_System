"""Offline event producers and read contract, using repository transactions with a memory DB."""
import copy
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from core.models import Frame
from core.events import Event, EventActor
from core.settings import STALE_SECONDS
from database.events import record_event, list_events
from database.repository import create_run, finish_run, record_frame
from database.alarms import acknowledge_alarm
from backend.main import events, app, monitoring
from test_machine_runs import MemoryDB


class EventTests(unittest.TestCase):
    def setUp(self):
        self.db=MemoryDB()
        for module in ('database.repository','database.events','database.alarms'):
            patch(module+'.transaction',self.db.transaction).start()
        patch('psycopg2.connect',side_effect=AssertionError('Unexpected DB')).start()
        patch('requests.request',side_effect=AssertionError('Unexpected HTTP')).start()
        self.addCleanup(patch.stopall)
        self.rid=create_run(flow_id='events-test')
        self.seq=0

    def feed(self,running,*,connected=True,age=0,alarm=0):
        self.db.now+=timedelta(seconds=max(age,0)+1)
        available=dict(position_x=0,speed=1000,counter=self.seq,alarm=alarm,
                       running=running,servo_ready=None)
        unavailable=dict.fromkeys(available)
        frame=Frame(run_id=self.rid,seq=self.seq,timestamp=self.db.now-timedelta(seconds=age),
                    machine={**(available if connected else unavailable),'connected':connected})
        self.seq+=1
        record_frame(frame)
        return frame

    def of_type(self,event_type):
        return list_events(event_type=event_type)['items']

    def test_start_run_polls_stop_and_frame_retry_exactly_once(self):
        self.feed(False)
        start=self.feed(True)
        mid=next(iter(self.db.sessions))
        for _ in range(4): self.feed(True)
        before=copy.deepcopy(self.db.audit_events)
        self.assertFalse(record_frame(start))
        self.assertEqual(self.db.audit_events,before)
        stop=self.feed(False)
        self.feed(False)
        starts,ends=self.of_type('MACHINE_RUN_STARTED'),self.of_type('MACHINE_RUN_ENDED')
        self.assertEqual((len(starts),len(ends)),(1,1))
        self.assertNotEqual(starts[0]['event_id'],ends[0]['event_id'])
        self.assertEqual((starts[0]['timestamp'],ends[0]['timestamp']),(start.timestamp,stop.timestamp))
        for event in starts+ends:
            self.assertEqual(event['machine_run_id'],mid)
            self.assertEqual(event['collection_run_id'],self.rid)
            self.assertEqual(event['category'],'MACHINE')
            self.assertEqual(event['source'],'SIMULATION')
            self.assertIsNone(event['actor_id'])
            self.assertIsNone(event['actor_name'])

    def test_restart_interrupts_once_and_keeps_original_collection(self):
        self.feed(False); self.feed(True)
        old=self.rid
        mid=next(iter(self.db.sessions))
        last=self.db.now
        self.db.now+=timedelta(seconds=10)
        self.rid=create_run(flow_id='events-test'); self.seq=0
        create_run(flow_id='events-test',run_id=self.rid)
        finish_run(old)
        items=self.of_type('MACHINE_RUN_INTERRUPTED')
        self.assertEqual(len(items),1)
        self.assertEqual(items[0]['machine_run_id'],mid)
        self.assertEqual(items[0]['collection_run_id'],old)
        self.assertEqual(items[0]['metadata']['reason'],'RESTART')
        self.assertEqual(items[0]['metadata']['last_confirmed_run_at'],last.isoformat())
        self.assertGreater(items[0]['timestamp'],last)
        self.assertEqual(self.of_type('MACHINE_RUN_ENDED'),[])
        self.assertEqual(len(self.of_type('GATEWAY_STARTED')),2)
        self.assertEqual(self.of_type('GATEWAY_STOPPED'),[])  # Takeover does not prove old process stopped.

    def test_explicit_finish_idempotent_and_interrupt_reason(self):
        self.feed(False); self.feed(True)
        finish_run(self.rid); finish_run(self.rid)
        self.assertEqual(len(self.of_type('GATEWAY_STOPPED')),1)
        self.assertEqual(self.of_type('MACHINE_RUN_INTERRUPTED')[0]['metadata']['reason'],'COLLECTION_ENDED')
        self.assertEqual(self.of_type('MACHINE_RUN_ENDED'),[])

    def test_unknown_machine_interrupts_but_never_creates_false_stop(self):
        self.feed(False); self.feed(True)
        self.feed(None); self.feed(None)
        self.assertEqual(len(self.of_type('MACHINE_RUN_INTERRUPTED')),1)
        self.assertEqual(self.of_type('MACHINE_RUN_INTERRUPTED')[0]['metadata']['reason'],'DATA_GAP')
        self.assertEqual(self.of_type('MACHINE_RUN_ENDED'),[])

    def test_connection_transition_not_polling_and_restart_not_duplicate(self):
        self.feed(False); self.feed(False)
        self.feed(None,connected=False); self.feed(None,connected=False)
        self.assertEqual(len(self.of_type('DATA_SOURCE_DISCONNECTED')),1)
        self.feed(False)
        connected=self.of_type('DATA_SOURCE_CONNECTED')
        self.assertEqual(len(connected),2)
        self.assertTrue(connected[-1]['metadata']['initial_observation'])
        self.assertIsNone(connected[-1]['metadata']['previous_connected'])
        self.assertFalse(connected[0]['metadata']['initial_observation'])
        self.assertFalse(connected[0]['metadata']['previous_connected'])
        self.rid=create_run(flow_id='events-test'); self.seq=0
        self.feed(False)
        self.assertEqual(len(self.of_type('DATA_SOURCE_CONNECTED')),2)

    def test_stale_future_observation_does_not_invent_connection_change(self):
        self.feed(False)
        state=copy.deepcopy(self.db.connection_state)
        self.feed(None,connected=False,age=STALE_SECONDS+1)
        self.feed(None,connected=False,age=-2)
        self.assertEqual(self.db.connection_state,state)
        self.assertEqual(self.of_type('DATA_SOURCE_DISCONNECTED'),[])
        self.assertEqual(len(self.of_type('DATA_SOURCE_CONNECTED')),1)

    def test_alarm_events_and_ack_not_copied_into_generic_events(self):
        self.feed(False)
        self.feed(True,alarm=1)
        aid=next(iter(self.db.alarm_instances))
        acknowledge_alarm(aid,'test-principal')
        self.feed(True,alarm=0)
        self.assertEqual(len(self.db.alarm_history),2)
        self.assertEqual(list_events(category='ALARM')['items'],[])
        types={e[2] for e in self.db.audit_events.values()}
        self.assertNotIn('RAISED',types)
        self.assertNotIn('CLEARED',types)

    def test_internal_actor_and_immutable_idempotent_record(self):
        data=dict(event_id=uuid4(),timestamp=self.db.now,event_type='REPORT_EXPORTED',category='REPORT',
                  source='SYSTEM',message='Test-only internal event',actor=EventActor(id='test-principal',name='Test actor'),
                  metadata={'report_id':'test-only'})
        first=record_event(**data)
        before=copy.deepcopy(self.db.audit_events)
        self.db.now+=timedelta(seconds=5)
        self.assertEqual(record_event(**data),first)
        with self.assertRaisesRegex(ValueError,'immutable'):
            record_event(**{**data,'message':'Replacement forbidden'})
        self.assertEqual(self.db.audit_events,before)
        self.assertEqual(first['actor_id'],'test-principal')
        self.assertEqual(first['actor_name'],'Test actor')
        self.assertFalse(any(sql.startswith(('UPDATE blister.events ','DELETE FROM blister.events ')) for sql,_ in self.db.calls))

    def seed(self,count=7):
        stamp=self.db.now
        for i in range(count):
            record_event(event_id=UUID(int=i+1),timestamp=stamp,event_type='REPORT_EXPORTED',category='REPORT',
                         source='SYSTEM',message='Test page',metadata={'ordinal':i})
        return stamp

    def test_keyset_pagination_equal_timestamps_and_end_page(self):
        self.seed()
        seen=[]; cursor=None
        for _ in range(4):
            result=list_events(category='REPORT',limit=2,cursor=cursor)
            self.assertLessEqual(len(result['items']),2)
            seen.extend(UUID(e['event_id']).int for e in result['items'])
            cursor=result['next_cursor']
        self.assertEqual(seen,[7,6,5,4,3,2,1])
        self.assertIsNone(cursor)
        select=[params for sql,params in self.db.calls if 'ORDER BY timestamp DESC,event_id DESC LIMIT' in sql]
        self.assertTrue(all(p[-1]==3 for p in select))

    def test_time_category_type_source_and_machine_filters(self):
        self.feed(False); first=self.feed(True); end=self.feed(False)
        mid=next(iter(self.db.sessions))
        self.feed(True)
        data=events(start=first.timestamp,end=end.timestamp,category='MACHINE',machine_run_id=UUID(mid),source='SIMULATION')
        self.assertEqual([e['event_type'] for e in data['items']],['MACHINE_RUN_ENDED','MACHINE_RUN_STARTED'])
        exact=list_events(start=first.timestamp,end=first.timestamp,event_type='MACHINE_RUN_STARTED')
        self.assertEqual(len(exact['items']),1)
        self.assertEqual(exact['items'][0]['timestamp'],first.timestamp)
        self.assertEqual(list_events(source='REAL')['items'],[])
        self.assertEqual(list_events(collection_run_id=uuid4())['items'],[])
        self.assertTrue(all(e['collection_run_id']==self.rid for e in list_events(collection_run_id=self.rid)['items']))

    def test_invalid_limits_filters_and_cursors_rejected_before_db(self):
        self.seed()
        token=list_events(category='REPORT',limit=1)['next_cursor']
        bad=[{'limit':0},{'limit':201},{'limit':-1},{'limit':True},{'limit':1.5},
             {'start':datetime(2026,9,9)},{'start':self.db.now+timedelta(days=1),'end':self.db.now},
             {'category':'OTHER'},{'event_type':"x' OR 1=1"},{'cursor':'!not-base64!'},
             {'cursor':token,'category':'MACHINE'},{'cursor':'x'*1025}]
        with patch('database.events.transaction',side_effect=AssertionError('Validation must precede DB')):
            for values in bad:
                with self.subTest(values=values):
                    with self.assertRaises(ValueError): list_events(**values)
                    with self.assertRaises(HTTPException) as error: events(**values)
                    self.assertEqual(error.exception.status_code,422)

    def test_timestamps_normalized_and_metadata_validation(self):
        stamp=datetime(2026,9,9,7,tzinfo=timezone(timedelta(hours=7)))
        values=dict(timestamp=stamp,event_type='REPORT_EXPORTED',category='REPORT',source='SYSTEM',message='Test UTC')
        item=record_event(**values)
        encoded=jsonable_encoder(item)
        self.assertEqual(item['timestamp'],datetime(2026,9,9,tzinfo=timezone.utc))
        self.assertTrue(encoded['timestamp'].endswith('+00:00'))
        self.assertTrue(encoded['recorded_at'].endswith('+00:00'))
        for change in ({'timestamp':stamp.replace(tzinfo=None)},{'category':'ALARM'},
                       {'actor':{'id':' '}},{'metadata':{'large':'x'*8193}},{'metadata':{'bad':float('nan')}},
                       {'machine_run_id':uuid4()}):
            with self.assertRaises(ValueError): Event(**{**values,**change})

    def test_failed_audit_write_rolls_back_machine_and_frame(self):
        self.feed(False)
        before=copy.deepcopy((self.db.samples,self.db.sessions,self.db.audit_events,self.db.connection_state))
        execute=self.db.execute
        def fail(sql,params=()):
            if sql.startswith('INSERT INTO blister.events '): raise RuntimeError('Test audit unavailable')
            return execute(sql,params)
        with patch.object(self.db,'execute',side_effect=fail):
            with self.assertRaisesRegex(RuntimeError,'audit unavailable'): self.feed(True)
        self.assertEqual((self.db.samples,self.db.sessions,self.db.audit_events,self.db.connection_state),before)

    def test_schema_immutable_guards_and_api_read_only(self):
        sql=Path('database/migrations/005_event_audit.sql').read_text(encoding='utf-8')
        self.assertIn('BEFORE UPDATE OR DELETE ON blister.events',sql)
        self.assertIn('BEFORE TRUNCATE ON blister.events',sql)
        self.assertIn("RAISE EXCEPTION 'Event history is append-only'",sql)
        self.assertIn('FOREIGN KEY(machine_run_id,collection_run_id)',sql)
        self.assertIn('timestamp TIMESTAMPTZ NOT NULL',sql)
        self.assertNotIn('REFERENCES blister.users',sql)
        routes=[r for r in monitoring.routes if r.path=='/events']
        self.assertEqual(len(routes),1)
        self.assertEqual(routes[0].methods,{'GET'})
        params=app.openapi()['paths']['/events']['get']['parameters']
        limit=next(p for p in params if p['name']=='limit')['schema']
        self.assertEqual((limit['minimum'],limit['maximum'],limit['default']),(1,200,50))
