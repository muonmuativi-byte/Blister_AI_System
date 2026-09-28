"""Offline unit tests: real repository logic, in-memory cursor, no PostgreSQL writes."""
import copy
import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from backend.main import machine_runs, runs
from core.models import Frame, Inspection
from database.repository import create_run, finish_run, record_frame
from database.service import list_machine_runs
from gateway.main import build_frame
from gateway.plc.fake_plc import FakePLC
from vision.simulator import SimulatedVision


class MemoryDB:
    """Small SQL test double, not a PostgreSQL/schema integration test."""
    def __init__(self):
        self.now = datetime(2026, 9, 8, tzinfo=timezone.utc)
        self.collections, self.sessions, self.samples = {}, {}, {}
        self.products, self.calls, self.result = [], [], None
        self.events = {}
        self.alarm_instances, self.alarm_history = {}, []
        self.audit_events, self.connection_state = {}, {}

    @contextmanager
    def transaction(self, **kwargs):
        saved = copy.deepcopy((self.collections, self.sessions, self.samples, self.products, self.events, self.alarm_instances, self.alarm_history, self.audit_events, self.connection_state))
        try:
            yield self
        except Exception:
            self.collections, self.sessions, self.samples, self.products, self.events, self.alarm_instances, self.alarm_history, self.audit_events, self.connection_state = saved
            raise

    def fetchone(self):
        return self.result

    def fetchall(self):
        return self.result or []

    def execute(self, sql, params=()):
        sql = ' '.join(sql.split())
        self.calls.append((sql, params))
        self.result = None
        if sql.startswith('SELECT pg_advisory_xact_lock'):
            return
        if sql == 'SELECT clock_timestamp()':
            self.result = (self.now,)
        elif sql.startswith('SELECT source,flow_id,ended_at'):
            c = self.collections.get(params[0])
            self.result = (c['source'], c['flow'], c['ended']) if c else None
        elif sql.startswith('SELECT source,flow_id FROM'):
            c = self.collections.get(params[0])
            self.result = (c['source'], c['flow']) if c else None
        elif sql.startswith('SELECT ended_at FROM blister.runs'):
            c = self.collections.get(params[0])
            self.result = (c['ended'],) if c else None
        elif sql.startswith('INSERT INTO blister.runs'):
            rid, name, source, flow = params
            self.collections[rid] = dict(source=source, flow=flow, ended=None, name=name, started=self.now)
        elif sql.startswith('UPDATE blister.runs'):
            for rid, c in self.collections.items():
                match = (rid == params[0]) if len(params) == 1 else ((c['source'], c['flow']) == params)
                if match and c['ended'] is None:
                    c['ended'] = self.now
        elif sql.startswith('SELECT id,timestamp,payload FROM blister.samples'):
            s = self.samples.get(params)
            self.result = s[:3] if s else None
        elif sql.startswith('SELECT seq,timestamp,payload'):
            rows = [(seq, s[1], s[2]) for (rid, seq), s in self.samples.items() if rid == params[0]]
            self.result = max(rows, key=lambda r: r[0]) if rows else None
        elif sql.startswith('SELECT id FROM blister.machine_runs'):
            active = [sid for sid, s in self.sessions.items()
                      if (s['source'], s['flow']) == params and s['status'] == 'ACTIVE']
            if len(active) > 1:
                raise AssertionError('Duplicate ACTIVE sessions')
            self.result = (active[0],) if active else None
        elif sql.startswith('INSERT INTO blister.machine_runs'):
            sid, rid, source, flow, started, last = params
            self.sessions[sid] = dict(collection=rid, source=source, flow=flow, started=started,
                                      last=last, ended=None, status='ACTIVE', reason=None)
        elif sql.startswith('UPDATE blister.machine_runs'):
            if "status='INTERRUPTED'" in sql:
                reason, source, flow = params
                self.result = []
                for sid,s in self.sessions.items():
                    if (s['source'], s['flow']) == (source, flow) and s['status'] == 'ACTIVE':
                        s.update(status='INTERRUPTED', ended=s['last'], reason=reason)
                        self.result.append((sid,s['collection'],s['last']))
            elif "status='ENDED'" in sql:
                ended, sid = params
                self.sessions[sid].update(status='ENDED', ended=ended, reason='STOP')
            else:
                last, sid = params
                self.sessions[sid]['last'] = last
        elif sql.startswith('INSERT INTO blister.samples'):
            sid, rid, seq, timestamp, payload, machine_run_id = params
            self.samples[rid, seq] = (sid, timestamp, payload.adapted, machine_run_id)
        elif sql.startswith('INSERT INTO blister.product_events'):
            pid, sample_id, ordinal = params
            sample = next((s for s in self.samples.values() if s[0] == sample_id), None)
            if sample is None or sample[3] is None or self.sessions[sample[3]]['status'] != 'ACTIVE':
                raise ValueError('Product requires active machine run')
            if pid in self.events or (sample_id,ordinal) in self.events.values():
                raise ValueError('Duplicate product trigger')
            self.events[pid] = (sample_id,ordinal)
        elif sql.startswith('SELECT s.run_id,s.timestamp,r.source FROM blister.product_events'):
            pid, sample_id = params
            if pid in self.events and self.events[pid][0] == sample_id:
                for (rid, seq), s in self.samples.items():
                    if s[0] == sample_id:
                        self.result = (rid,s[1],self.collections[rid]['source'])
        elif sql.startswith('SELECT run_id,sample_id,timestamp,result,sorted_to,payload FROM blister.products'):
            row = next((p for p in self.products if p[0] == params[0]), None)
            self.result = (*row[1:-1], row[-1].adapted) if row else None
        elif sql.startswith('INSERT INTO blister.products'):
            if any(p[0] == params[0] for p in self.products):
                raise ValueError('Duplicate product ID')
            self.products.append(params)
        elif sql.startswith('INSERT INTO blister.events '):
            eid = params[0]
            if eid not in self.audit_events:
                rid,mid = params[6:8]
                if rid is not None and rid not in self.collections:
                    raise ValueError('Unknown collection')
                if mid is not None and (mid not in self.sessions or self.sessions[mid]['collection'] != rid):
                    raise ValueError('Machine run collection mismatch')
                self.audit_events[eid] = (*params[:-1],copy.deepcopy(params[-1].adapted),self.now)
                self.result = self.audit_events[eid]
        elif sql.startswith('SELECT event_id,timestamp,event_type,category,source,message'):
            if 'WHERE event_id=%s' in sql:
                self.result = self.audit_events.get(params[0])
            else:
                rows = list(self.audit_events.values())
                if "category<>'AUTH'" in sql: rows=[r for r in rows if r[3]!='AUTH']
                index = 0
                for field,op,column in (('timestamp','>=',1),('timestamp','<=',1),('category','=',3),
                        ('event_type','=',2),('source','=',4),('collection_run_id','=',6),('machine_run_id','=',7)):
                    if field+op+'%s' in sql:
                        value=params[index]; index+=1
                        rows=[r for r in rows if (r[column]>=value if op=='>=' else r[column]<=value if op=='<=' else r[column]==value)]
                if '(timestamp,event_id)<(%s,%s::uuid)' in sql:
                    boundary=params[index:index+2]
                    rows=[r for r in rows if (r[1],r[0])<boundary]
                    index+=2
                assert index==len(params)-1
                self.result=sorted(rows,key=lambda r:(r[1],r[0]),reverse=True)[:params[-1]]
        elif sql.startswith('SELECT connected,observed_at,collection_run_id FROM blister.event_connection_state'):
            self.result = self.connection_state.get(params)
        elif sql.startswith('INSERT INTO blister.event_connection_state'):
            source,flow,connected,observed,rid = params
            self.connection_state[source,flow]=(connected,observed,rid)
        elif sql.startswith('SELECT code,severity'):
            self.result = []
        elif 'FROM blister.alarm_instances' in sql:
            if 'WHERE alarm_instance_id=%s' in sql:
                self.result = self.alarm_instances.get(params[0])
            else:
                rows = [a for a in self.alarm_instances.values() if a[4:6] == params]
                if 'cleared_at IS NULL' in sql:
                    rows = [a for a in rows if a[11] is None]
                rows = sorted(rows,key=lambda a:(a[8],a[0]),reverse=True)
                self.result = rows[:100] if 'LIMIT 100' in sql else rows
        elif sql.startswith('INSERT INTO blister.alarm_instances'):
            aid,code,severity,description,source,flow,rid,mid,sample,raised,last,last_run = params
            if any(a[4:6]==(source,flow) and a[1]==code and a[11] is None for a in self.alarm_instances.values()):
                raise AssertionError('Duplicate active alarm')
            self.alarm_instances[aid] = (aid,code,severity,description,source,flow,rid,mid,raised,
                                         None,None,None,'KNOWN',last,last_run)
        elif sql.startswith('UPDATE blister.alarm_instances'):
            aid = params[-1]
            row = list(self.alarm_instances[aid])
            if 'acknowledged_at=clock_timestamp()' in sql:
                row[9:11] = [self.now,params[0]]
            elif 'SET cleared_at=' in sql:
                row[11] = params[0]
            elif "condition_quality='UNKNOWN'" in sql:
                row[12] = 'UNKNOWN'
            else:
                row[12:] = ['KNOWN',params[0],params[1]]
            self.alarm_instances[aid] = tuple(row)
            self.result = tuple(row) if 'RETURNING' in sql else None
        elif sql.startswith('INSERT INTO blister.alarm_events'):
            if any(e[-1]==params[-1] and e[6]==params[6] for e in self.alarm_history):
                raise AssertionError('Duplicate alarm transition')
            self.alarm_history.append(params)
        elif sql.startswith('SELECT id,timestamp,code,description,severity,event FROM blister.alarm_events'):
            self.result = [(i,e[2],e[3],e[5],e[4],e[6]) for i,e in reversed(list(enumerate(self.alarm_history,1)))
                           if e[0]==params[0]][:20]
        else:
            raise AssertionError('Unexpected SQL: ' + sql)


class MachineRunTests(unittest.TestCase):
    def setUp(self):
        self.db = MemoryDB()
        patch('database.repository.transaction', self.db.transaction).start()
        patch('psycopg2.connect', side_effect=AssertionError('Unexpected DB')).start()
        patch('requests.request', side_effect=AssertionError('Unexpected HTTP')).start()
        self.addCleanup(patch.stopall)
        self.rid = create_run(flow_id='test-flow')
        self.seq = 0

    def feed(self, running, *, connected=True, age=0, product=False):
        self.db.now += timedelta(seconds=1)
        available = dict(position_x=0, speed=1000, counter=self.seq, alarm=0,
                         running=running, servo_ready=None)
        unavailable = dict.fromkeys(available)
        frame = Frame(run_id=self.rid, seq=self.seq, timestamp=self.db.now-timedelta(seconds=age),
                      machine={**(available if connected else unavailable), 'connected':connected},
                      products=[Inspection(product_id='P'+str(self.seq), result='OK', inspection_time=0)] if product else [])
        record_frame(frame)
        self.seq += 1
        return frame

    def test_stop_run_run_stop_and_retry_link_products_once(self):
        self.feed(False)
        self.feed(False)
        self.assertEqual(self.db.sessions, {})
        first = self.feed(True, product=True)
        sid = next(iter(self.db.sessions))
        self.assertFalse(record_frame(first))
        second = self.feed(True, product=True)
        self.assertEqual(len(self.db.sessions), 1)
        self.assertEqual(self.db.sessions[sid]['status'], 'ACTIVE')
        self.assertEqual(self.db.sessions[sid]['source'], 'SIMULATION')
        self.assertEqual(len(self.db.products), 2)
        for frame in (first, second):
            self.assertEqual(self.db.samples[self.rid, frame.seq][3], sid)
        stop = self.feed(False)
        session = self.db.sessions[sid]
        self.assertEqual((session['status'], session['reason']), ('ENDED', 'STOP'))
        self.assertEqual(session['started'], first.timestamp)
        self.assertEqual(session['ended'], stop.timestamp)
        self.assertIsNone(self.db.samples[self.rid, stop.seq][3])
        self.feed(False)
        self.assertEqual(len(self.db.sessions), 1)
        # Transactions acquire the flow lock before writing state.
        self.assertTrue(self.db.calls[0][0].startswith('SELECT pg_advisory_xact_lock'))

    def test_unknown_disconnected_and_first_run_do_not_open(self):
        self.feed(True)
        self.feed(None)
        self.feed(True, connected=False)
        self.feed(True)
        self.assertEqual(self.db.sessions, {})
        self.feed(False)
        self.feed(True)
        self.assertEqual(len(self.db.sessions), 1)

    def test_data_loss_interrupts_without_inventing_stop_or_new_run(self):
        self.feed(False)
        last = self.feed(True)
        lost = self.feed(None, connected=False)
        session = next(iter(self.db.sessions.values()))
        persisted = self.db.samples[self.rid,lost.seq][2]
        self.assertFalse(persisted['connected'])
        for field in ('position_x','speed','counter','alarm','running','servo_ready'):
            self.assertIsNone(persisted[field])
        self.assertEqual((session['status'], session['reason']), ('INTERRUPTED', 'DATA_GAP'))
        self.assertEqual(session['ended'], last.timestamp)
        self.feed(True)
        self.feed(True)
        self.assertEqual(len(self.db.sessions), 1)
        self.feed(False)
        self.feed(True)
        self.assertEqual(sum(s['status']=='ACTIVE' for s in self.db.sessions.values()), 1)

    def test_gap_and_future_timestamp_do_not_open(self):
        self.feed(False)
        self.db.now += timedelta(seconds=10)
        self.feed(True)
        self.assertEqual(self.db.sessions, {})
        # A future sample is also unknown, even if its running flag is true.
        self.feed(True, age=-1)
        self.assertEqual(self.db.sessions, {})

    def test_restart_interrupts_old_owner_and_requires_new_stop_run(self):
        self.feed(False)
        last = self.feed(True)
        old_rid = self.rid
        self.rid = create_run(flow_id='test-flow')
        self.seq = 0
        old = next(iter(self.db.sessions.values()))
        self.assertEqual((old['status'], old['reason']), ('INTERRUPTED', 'RESTART'))
        self.assertEqual(old['ended'], last.timestamp)
        self.feed(True)
        self.assertEqual(len(self.db.sessions), 1)
        self.feed(False)
        self.feed(True)
        finish_run(old_rid)  # A late old-process finally must not close the new session.
        self.assertEqual(sum(s['status']=='ACTIVE' for s in self.db.sessions.values()), 1)
        self.assertIsNone(self.db.collections[self.rid]['ended'])
        late = last.model_copy(update={'seq': 99, 'id': uuid4()})
        with self.assertRaisesRegex(ValueError, 'already ended'):
            record_frame(late)

    def test_finish_and_create_retry_are_idempotent(self):
        self.feed(False)
        self.feed(True)
        self.assertEqual(create_run(flow_id='test-flow', run_id=self.rid), self.rid)
        self.assertEqual(next(iter(self.db.sessions.values()))['status'], 'ACTIVE')
        finish_run(self.rid)
        finish_run(self.rid)
        session = next(iter(self.db.sessions.values()))
        self.assertEqual((session['status'], session['reason']), ('INTERRUPTED', 'COLLECTION_ENDED'))
        with self.assertRaises(ValueError):
            create_run(flow_id='test-flow', run_id=self.rid)

    def test_fake_plc_is_deterministic_without_address_mapping(self):
        plc, vision = FakePLC(), SimulatedVision()
        states = []
        for seq in range(22):
            frame = build_frame(self.rid, seq, plc, vision)
            states.append(frame.machine.running)
        self.assertEqual(states[:4], [False, False, True, True])
        self.assertEqual(states[18:22], [None, None, False, False])
        self.assertIsInstance(plc, FakePLC)

    def test_schema_enforces_active_flow_and_same_collection_link(self):
        # Static guard only; PostgreSQL DDL still requires isolated integration validation.
        sql = Path('database/migrations/002_machine_runs.sql').read_text(encoding='utf-8')
        self.assertIn('CREATE UNIQUE INDEX machine_runs_one_active_flow', sql)
        self.assertIn("WHERE status='ACTIVE'", sql)
        self.assertIn('FOREIGN KEY(machine_run_id,run_id)', sql)
        self.assertIn('REFERENCES blister.machine_runs(id,collection_run_id)', sql)


class MachineRunApiTests(unittest.TestCase):
    def test_list_and_existing_runs_keep_separate_semantics(self):
        from unittest.mock import MagicMock
        now = datetime(2026, 9, 8, tzinfo=timezone.utc)
        cursor = MagicMock()
        cursor.fetchall.return_value = [
            (uuid4(), uuid4(), 'SIMULATION', 'test-flow', now, now+timedelta(seconds=3), 'ENDED', 'STOP', now),
            (uuid4(), uuid4(), 'SIMULATION', 'test-flow', now, now, 'INTERRUPTED', 'RESTART', now),
            (uuid4(), uuid4(), 'SIMULATION', 'test-flow', now, None, 'ACTIVE', None, now)]
        with patch('database.service.transaction') as transaction, \
             patch('psycopg2.connect', side_effect=AssertionError('Unexpected DB')):
            transaction.return_value.__enter__.return_value = cursor
            items = list_machine_runs()
        transaction.assert_called_once_with(readonly=True)
        self.assertEqual([i['duration_seconds'] for i in items], [3, None, None])
        self.assertEqual(items[0]['source'], 'SIMULATION')
        with patch('backend.main.list_machine_runs', return_value=items) as read:
            self.assertIs(machine_runs(None), items)
        read.assert_called_once_with(None, start=None, end=None)
        old = [{'id': 'collection', 'name': 'Simulation', 'source': 'SIMULATION', 'started_at': now, 'ended_at': None}]
        with patch('backend.main.list_runs', return_value=old):
            self.assertIs(runs(), old)


class MachineRunTimeFilterTests(unittest.TestCase):
    def test_time_filters_are_parameterized_before_limit_in_readonly_query(self):
        from unittest.mock import MagicMock
        start=datetime(2026,9,1,tzinfo=timezone.utc)
        end=start+timedelta(days=1)
        collection=uuid4()
        cursor=MagicMock();cursor.fetchall.return_value=[]
        with patch('database.service.transaction') as transaction:
            transaction.return_value.__enter__.return_value=cursor
            self.assertEqual(list_machine_runs(collection,start=start,end=end),[])
        transaction.assert_called_once_with(readonly=True)
        sql,params=cursor.execute.call_args.args
        self.assertEqual(params,(str(collection),str(collection),start,start,end,end))
        self.assertIn('started_at >= %s::timestamptz',sql)
        self.assertIn('started_at <= %s::timestamptz',sql)
        self.assertIn('ORDER BY started_at DESC,id DESC LIMIT 100',sql)

    def test_invalid_time_range_rejected_before_database_access(self):
        start=datetime(2026,9,1,tzinfo=timezone.utc)
        with patch('database.service.transaction') as transaction:
            for kwargs in ({'start':start.replace(tzinfo=None)}, {'end':start.replace(tzinfo=None)},
                           {'start':start,'end':start-timedelta(seconds=1)}):
                with self.assertRaises(ValueError):list_machine_runs(**kwargs)
            transaction.assert_not_called()

    def test_api_preserves_filters_and_returns_422_for_invalid_range(self):
        from fastapi import HTTPException
        start=datetime(2026,9,1,tzinfo=timezone.utc)
        with patch('backend.main.list_machine_runs',return_value=[]) as read:
            self.assertEqual(machine_runs(None,start,start),[])
            read.assert_called_once_with(None,start=start,end=start)
        with patch('backend.main.list_machine_runs',side_effect=ValueError('invalid')):
            with self.assertRaises(HTTPException) as caught:machine_runs(None,start,start-timedelta(days=1))
            self.assertEqual(caught.exception.status_code,422)
