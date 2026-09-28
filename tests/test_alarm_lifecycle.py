"""Alarm repository + snapshot contract tests with a memory-only transaction double."""
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from core.models import Frame
from core.settings import STALE_SECONDS
from database.repository import create_run, record_frame, finish_run
from database.alarms import acknowledge_alarm
from database.service import snapshot, list_alarms
from backend.main import app, monitoring, active_alarms, alarm_instances_history, alarm_history, latest_alarm
from ai_agent.rule_engine import analyze_rules
from test_product_lifecycle import ProductDB


class AlarmLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.db = ProductDB()
        for module in ('database.repository','database.alarms','database.service'):
            patch(module+'.transaction',self.db.transaction).start()
        patch('psycopg2.connect',side_effect=AssertionError('Unexpected DB')).start()
        patch('requests.request',side_effect=AssertionError('Unexpected HTTP')).start()
        self.addCleanup(patch.stopall)
        self.rid = create_run(flow_id='alarm-test')
        self.seq = 0

    def feed(self, alarm=0, *, speed=1000, running=True, connected=True, age=0):
        # Advance beyond the prior timestamp even when sending a stale frame.
        self.db.now += timedelta(seconds=max(age,0)+1)
        available=dict(position_x=0,speed=speed,counter=self.seq,alarm=alarm,
                       running=running,servo_ready=None)
        unavailable=dict.fromkeys(available)
        frame = Frame(run_id=self.rid,seq=self.seq,timestamp=self.db.now-timedelta(seconds=age),
                      machine={**(available if connected else unavailable),'connected':connected})
        self.seq += 1
        record_frame(frame)
        return frame

    def one(self, code='PLC_ALARM'):
        return next(a for a in list_alarms(self.rid)['items'] if a['code']==code)

    def transitions(self, code='PLC_ALARM'):
        return [e[6] for e in self.db.alarm_history if e[3]==code]

    def test_raise_once_across_polls_and_frame_retry(self):
        self.feed(0,running=False)
        first = self.feed(1)
        aid = self.one()['alarm_instance_id']
        for _ in range(8):
            self.feed(1)
        self.assertFalse(record_frame(first))
        self.assertEqual(self.transitions(),['RAISED'])
        self.assertEqual(len(self.db.alarm_instances),1)
        self.assertEqual(self.one()['alarm_instance_id'],aid)
        self.assertEqual(self.one()['state'],'ACTIVE_UNACKNOWLEDGED')

    def test_ack_persists_without_clear_and_retry_keeps_original_actor(self):
        self.feed(1)
        alarm = self.one()
        ack = acknowledge_alarm(alarm['alarm_instance_id'],'test-principal-42')
        self.assertEqual(ack['acknowledged_at'],self.db.now)
        self.assertEqual(ack['acknowledged_by'],'test-principal-42')
        self.assertEqual(ack['state'],'ACTIVE_ACKNOWLEDGED')
        self.assertIsNone(ack['cleared_at'])
        self.feed(1)
        retried = acknowledge_alarm(alarm['alarm_instance_id'],'another-test-principal')
        self.assertEqual(retried['acknowledged_at'],ack['acknowledged_at'])
        self.assertEqual(retried['acknowledged_by'],ack['acknowledged_by'])
        self.assertIsNone(self.one()['cleared_at'])
        self.assertEqual(self.transitions(),['RAISED'])
        cleared = self.feed(0)
        item = list_alarms(self.rid,False)['items'][0]
        self.assertEqual(item['state'],'CLOSED')
        self.assertEqual(item['cleared_at'],cleared.timestamp)
        self.assertEqual(item['acknowledged_by'],'test-principal-42')

    def test_clear_then_reraise_new_instance_and_ack_after_clear(self):
        self.feed(1)
        aid = self.one()['alarm_instance_id']
        clear = self.feed(0)
        self.assertEqual(list_alarms(self.rid)['items'],[])
        history = list_alarms(self.rid,False)['items']
        self.assertEqual(history[0]['cleared_at'],clear.timestamp)
        self.assertEqual(history[0]['state'],'CLEARED_UNACKNOWLEDGED')
        self.assertEqual(acknowledge_alarm(aid,'test-principal')['state'],'CLOSED')
        self.feed(1)
        self.assertNotEqual(self.one()['alarm_instance_id'],aid)
        self.assertIsNone(self.one()['acknowledged_at'])
        self.assertEqual(self.transitions(),['RAISED','CLEARED','RAISED'])
        self.assertEqual(len(self.db.alarm_instances),2)

    def test_restart_preserves_instance_ack_and_origin_machine_run(self):
        self.feed(running=False)
        self.feed(1)
        old = self.one()
        self.assertIsNotNone(old['machine_run_id'])
        acknowledge_alarm(old['alarm_instance_id'],'test-principal')
        self.rid = create_run(flow_id='alarm-test')
        self.seq = 0
        self.assertEqual(self.one()['condition_quality'],'UNKNOWN')
        self.feed(1)  # First RUN after restart must not invent a new machine run.
        current = self.one()
        self.assertEqual(current['alarm_instance_id'],old['alarm_instance_id'])
        self.assertEqual(current['machine_run_id'],old['machine_run_id'])
        self.assertEqual(current['collection_run_id'],old['collection_run_id'])
        self.assertEqual(current['last_observed_run_id'],self.rid)
        self.assertEqual(current['condition_quality'],'KNOWN')
        self.assertEqual(current['state'],'ACTIVE_ACKNOWLEDGED')
        self.assertEqual(self.transitions(),['RAISED'])
        self.feed(0)
        self.assertEqual(self.transitions(),['RAISED','CLEARED'])

    def test_unknown_stale_disconnected_never_clear_device_faults(self):
        self.feed(1,speed=1500)
        ids = {a['code']:a['alarm_instance_id'] for a in list_alarms(self.rid)['items']}
        for args in ({'running':None},{'age':STALE_SECONDS+1},{'connected':False,'running':None}):
            with self.subTest(args=args):
                self.feed(0,**args)
                self.assertIsNone(self.one()['cleared_at'])
                self.assertEqual(self.one()['condition_quality'],'UNKNOWN')
                self.assertEqual(self.one('HIGH_SPEED')['alarm_instance_id'],ids['HIGH_SPEED'])
                self.assertEqual(snapshot(self.rid)['assessment_level'],'UNKNOWN')
                self.assertEqual(self.transitions(),['RAISED'])
                self.assertEqual(analyze_rules(snapshot(self.rid))['level'],'UNKNOWN')
        self.assertIsNone(self.one('CONNECTION_LOST')['machine_run_id'])
        self.feed(0)
        self.assertEqual(list_alarms(self.rid)['items'],[])
        self.assertEqual(self.transitions(),['RAISED','CLEARED'])

    def test_individually_unavailable_values_remain_unknown_in_snapshot(self):
        self.feed(1,speed=1500)
        ids = {a['code']:a['alarm_instance_id'] for a in list_alarms(self.rid)['items']}
        self.feed(None,speed=None,running=True)
        current = snapshot(self.rid)['current_machine']
        self.assertEqual(current['status'],'FRESH')
        self.assertIsNone(current['sample']['speed'])
        self.assertIsNone(current['sample']['alarm'])
        self.assertEqual(current['alarm_assessment'],{'status':'UNKNOWN','alarms':None})
        active = {a['code']:a for a in list_alarms(self.rid)['items']}
        self.assertEqual(set(active),{'HIGH_SPEED','PLC_ALARM'})
        self.assertEqual({code:item['alarm_instance_id'] for code,item in active.items()},ids)
        self.assertTrue(all(item['condition_quality']=='UNKNOWN' for item in active.values()))

    def test_silent_gateway_stale_reads_and_collection_end_do_not_clear(self):
        self.feed(1)
        self.db.now += timedelta(seconds=STALE_SECONDS+1)
        self.assertEqual(self.one()['condition_quality'],'UNKNOWN')
        self.assertEqual(snapshot(self.rid)['current_machine']['status'],'STALE')
        finish_run(self.rid)
        self.assertEqual(snapshot(self.rid)['assessment_level'],'UNKNOWN')
        self.assertIsNone(self.one()['cleared_at'])
        self.assertEqual(self.transitions(),['RAISED'])

    def test_warning_critical_source_and_optional_machine_relation(self):
        self.feed(running=False)
        self.feed(1,speed=1500)
        high, plc = self.one('HIGH_SPEED'),self.one()
        self.assertEqual((high['severity'],plc['severity']),('WARNING','CRITICAL'))
        self.assertEqual(plc['source'],'SIMULATION')
        self.assertEqual(plc['machine_run_id'],next(iter(self.db.sessions)))
        self.assertEqual(snapshot(self.rid)['assessment_level'],'CRITICAL')
        self.feed(0,speed=200)
        self.assertEqual(self.one('LOW_SPEED')['severity'],'WARNING')
        self.assertEqual(snapshot(self.rid)['assessment_level'],'WARNING')
        self.feed(0,speed=0,running=False)
        self.assertEqual(list_alarms(self.rid)['items'],[])
        self.assertEqual(snapshot(self.rid)['assessment_level'],'NORMAL')  # Assessment, never alarm severity.
        self.feed(1,running=False)
        self.assertIsNone(self.one()['machine_run_id'])

    def test_source_and_flow_isolation(self):
        self.feed(1)
        first = self.one()
        for source,flow in (('REAL','alarm-test'),('SIMULATION','other-flow')):
            self.rid = create_run(source=source,flow_id=flow)
            self.seq = 0
            self.feed(1)
            current = self.one()
            self.assertNotEqual(current['alarm_instance_id'],first['alarm_instance_id'])
            self.assertEqual(current['source'],source)
        self.assertEqual(len(self.db.alarm_instances),3)

    def test_invalid_timestamp_and_unknown_severity_are_not_healthy(self):
        self.feed(1)
        self.feed(0,age=-2)
        self.assertIsNone(self.one()['cleared_at'])
        self.assertEqual(snapshot(self.rid)['assessment_level'],'UNKNOWN')
        row = list(next(iter(self.db.alarm_instances.values())))
        row[2] = 'unexpected'  # Defensive reader for corrupt/legacy data; new DDL rejects this.
        self.db.alarm_instances[row[0]] = tuple(row)
        self.assertEqual(self.one()['severity'],'UNKNOWN')
        self.assertEqual(self.one()['condition_quality'],'UNKNOWN')

    def test_ack_requires_principal_no_public_write_endpoint(self):
        self.feed(1)
        aid = self.one()['alarm_instance_id']
        for principal in (None,'','  ','x'*201):
            with self.assertRaises(ValueError):
                acknowledge_alarm(aid,principal)
        with self.assertRaises(LookupError):
            acknowledge_alarm(uuid4(),'test-principal')
        self.assertIsNone(self.one()['acknowledged_at'])
        for route in monitoring.routes:
            if 'alarm' in route.path and not route.path.endswith('/ack'):
                self.assertEqual(route.methods,{'GET'})

    def test_new_apis_and_legacy_event_history_remain_distinct(self):
        self.feed(1)
        self.feed(0)
        self.assertEqual(active_alarms(self.rid)['items'],[])
        history = alarm_instances_history(self.rid)
        self.assertEqual(len(history['items']),1)
        self.assertEqual(history['items'][0]['state'],'CLEARED_UNACKNOWLEDGED')
        self.assertEqual(history['history_limit'],100)
        self.assertEqual(history['alarm_scope'],{'source':'SIMULATION','flow_id':'alarm-test'})
        old = alarm_history(self.rid)
        self.assertEqual([e['event'] for e in old],['CLEARED','RAISED'])
        self.assertEqual(latest_alarm(self.rid),old[0])
        self.assertEqual(snapshot(self.rid)['alarm_history'],old)
        self.assertEqual(old[0]['source'],'SIMULATION')
        with self.assertRaises(LookupError):
            list_alarms(uuid4())

    def test_failed_event_write_rolls_back_sample_and_instance(self):
        execute = self.db.execute
        def fail_event(sql,params=()):
            if 'INSERT INTO blister.alarm_events' in sql:
                raise RuntimeError('simulated write failure')
            return execute(sql,params)
        with patch.object(self.db,'execute',side_effect=fail_event):
            with self.assertRaisesRegex(RuntimeError,'write failure'):
                self.feed(1)
        self.assertEqual(self.db.samples,{})
        self.assertEqual(self.db.alarm_instances,{})
        self.assertEqual(self.db.alarm_history,[])

    def test_migration_preserves_history_and_enforces_active_uniqueness(self):
        sql = Path('database/migrations/004_alarm_lifecycle.sql').read_text(encoding='utf-8')
        self.assertIn('ON blister.alarm_instances(source,flow_id,code) WHERE cleared_at IS NULL',sql)
        self.assertIn("severity IN ('WARNING','CRITICAL')",sql)
        self.assertIn('FOREIGN KEY(machine_run_id,collection_run_id)',sql)
        self.assertIn('acknowledged_at IS NULL) = (acknowledged_by IS NULL)',sql)
        self.assertIn('FROM blister.active_alarms a JOIN blister.runs',sql)
        self.assertNotIn('DROP TABLE',sql)
        self.assertNotIn('DELETE FROM',sql)
