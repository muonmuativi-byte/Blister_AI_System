"""Product lifecycle through the real repository/service with a memory-only DB double."""
import unittest
from datetime import timedelta
from unittest.mock import patch, Mock
from uuid import uuid4

from backend.main import app, monitoring, get_snapshot, production_summary, vision_result
from core.models import Frame, Inspection
from core.product_manager import product_manager
from core.product_tracking import ProductTracking
from database.repository import create_run, record_frame, finish_run
from database.products import pending_product_events, record_inspection
from database.service import snapshot
from gateway.main import build_frame, process_frame
from gateway.plc.fake_plc import FakePLC
from gateway.plc.interface import AdapterHealth, PLCInterface, ProductEvent
from vision.simulator import SimulatedVision, simulate_sorting
from ai_agent.context_builder import build_context
from ai_agent.rule_engine import analyze_rules
from psycopg2 import OperationalError
from test_machine_runs import MemoryDB


class ProductDB(MemoryDB):
    def selected_products(self, params):
        rid, mid, _ = params
        return [p for p in self.products if p[1] == rid and (mid is None or self.sample_for(p[2])[3] == mid)]

    def sample_for(self, sample_id):
        return next(s for s in self.samples.values() if s[0] == sample_id)

    def execute(self, sql, params=()):
        sql = ' '.join(sql.split())
        if sql.startswith('SELECT e.id,s.timestamp,r.source'):
            self.result = []
            for pid, (sid, ordinal) in self.events.items():
                if sid == params[0] and not any(p[0] == pid for p in self.products):
                    rid = next(rid for (rid, seq), s in self.samples.items() if s[0] == sid)
                    sample = self.sample_for(sid)
                    self.result.append((pid,sample[1],self.collections[rid]['source'],sample[3],rid))
        elif sql.startswith('SELECT collection_run_id FROM blister.machine_runs'):
            session = self.sessions.get(params[0])
            self.result = (session['collection'],) if session else None
        elif sql.startswith('SELECT id,name,source,started_at,ended_at,flow_id FROM blister.runs'):
            rid = params[0] if params else next(reversed(self.collections), None)
            c = self.collections.get(rid)
            self.result = (rid,c['name'],c['source'],c['started'],c['ended'],c['flow']) if c else None
        elif sql.startswith('SELECT id,timestamp,payload FROM blister.samples WHERE run_id=%s ORDER'):
            rows = [(seq,s) for (rid,seq),s in self.samples.items() if rid == params[0]]
            self.result = max(rows)[1][:3] if rows else None
        elif sql.startswith('SELECT COUNT(*), AVG'):
            rows = [s for (rid,seq),s in self.samples.items() if rid==params[0]]
            speeds = [s[2]['speed'] for s in rows if s[2]['connected'] and s[2]['speed'] is not None]
            self.result = (len(rows),sum(speeds)/len(speeds) if speeds else None,
                           sum(s[2]['alarm'] not in (None,0) for s in rows))
        elif sql.startswith('SELECT COUNT(*),COUNT(*) FILTER'):
            rows = self.selected_products(params)
            self.result = (len(rows),*(sum(p[4]==r for p in rows) for r in ('OK','NG','ERROR','TIMEOUT')),
                           sum(p[5]!='UNKNOWN' for p in rows),sum(p[5]!='UNKNOWN' and p[5]!=p[4] for p in rows))
        elif sql.startswith("SELECT p.payload->>'defect_type'"):
            defects = {}
            for row in self.selected_products(params):
                if row[4]=='NG':
                    key = row[-1].adapted['defect_type']
                    defects[key] = defects.get(key,0)+1
            self.result = list(defects.items())
        elif sql.startswith('SELECT p.id,p.timestamp,p.result,p.sorted_to,p.payload'):
            rows = sorted(self.selected_products(params),key=lambda p:(p[3],p[0]),reverse=True)[:10]
            self.result = [(p[0],p[3],p[4],p[5],p[6].adapted,p[2],self.sample_for(p[2])[3]) for p in rows]
        elif sql.startswith('SELECT COUNT(*) FROM blister.product_events'):
            rid,mid,_ = params
            samples = {s[0] for (r,seq),s in self.samples.items() if r==rid and (mid is None or s[3]==mid)}
            self.result = (sum(sid in samples and not any(p[0]==pid for p in self.products)
                               for pid,(sid,_) in self.events.items()),)
        else:
            return super().execute(sql,params)
        self.calls.append((sql,params))


class ScriptPLC(PLCInterface):
    def __init__(self, states):
        self.states = iter(states)
        self._pending_product_event = None

    def read_data(self):
        running, has_product_event = next(self.states)
        self._pending_product_event = ProductEvent() if has_product_event else None
        return dict(position_x=0,speed=1000,counter=123,alarm=0,connected=True,
                    running=running,servo_ready=True)

    def read_product_event(self):
        event = self._pending_product_event
        self._pending_product_event = None
        return event

    def get_health(self):
        return AdapterHealth('CONNECTED')


class ProductLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.db = ProductDB()
        for module in ('database.repository','database.products','database.service'):
            patch(module+'.transaction', self.db.transaction).start()
        patch('psycopg2.connect', side_effect=AssertionError('Unexpected DB')).start()
        patch('requests.request', side_effect=AssertionError('Unexpected HTTP')).start()
        self.addCleanup(patch.stopall)
        self.rid = create_run(flow_id='product-test')
        self.seq = 0
        self.vision = SimulatedVision(results=('OK','NG','OK'))

    def frame(self, running, event=False, connected=True):
        self.db.now += timedelta(seconds=1)
        available = dict(position_x=0,speed=1000,counter=123,alarm=0,
                         running=running,servo_ready=None)
        unavailable = dict.fromkeys(available)
        frame = Frame(run_id=self.rid,seq=self.seq,timestamp=self.db.now,
                      machine={**(available if connected else unavailable),'connected':connected},product_event=event)
        self.seq += 1
        return frame

    def feed(self, running, event=False, connected=True):
        frame = self.frame(running,event,connected)
        process_frame(frame,self.vision)
        return frame

    def test_stop_run_three_products_stop_and_consistent_public_summaries(self):
        plc = ScriptPLC([(False,False),(True,True),(True,True),(True,True),(False,True)])
        frames = []
        for i in range(5):
            frame = build_frame(self.rid,i,plc,self.vision)
            self.db.now = frame.timestamp
            process_frame(frame,self.vision)
            frames.append(frame)
        mid = next(iter(self.db.sessions))
        data = get_snapshot(machine_run_id=mid)
        v = data['vision_status']
        self.assertEqual((v['total_checked'],v['OK'],v['NG'],v['ERROR'],v['TIMEOUT']), (3,2,1,0,0))
        self.assertEqual((v['OK_rate_percent'],v['NG_rate_percent']), (66.67,33.33))
        self.assertEqual(v['pending_count'],0)
        self.assertEqual(len(self.db.events),3)
        self.assertEqual(len({p[0] for p in self.db.products}),3)
        self.assertEqual(self.vision.count,3)
        for product in data['products']:
            self.assertEqual(product['machine_run_id'],mid)
            self.assertEqual(product['collection_run_id'],self.rid)
            self.assertEqual(product['source'],'SIMULATION')
            self.assertEqual(product['result'],product['sorted_to'])
            self.assertIsNone(product['inspection_time'])
        endpoints = {r.path:r.endpoint for r in monitoring.routes if hasattr(r,'endpoint')}
        production = endpoints['/production-summary'](machine_run_id=mid)
        vision = endpoints['/vision-summary'](machine_run_id=mid)
        self.assertEqual(production,vision)
        self.assertEqual(production['total_product'],3)
        self.assertEqual(production['total_checked'],v['total_checked'])
        self.assertEqual(vision_result(machine_run_id=mid),data['products'])
        self.assertEqual(build_context(self.rid)['vision_status'],v)
        for frame in frames:
            process_frame(frame,self.vision)
        self.assertEqual(len(self.db.products),3)
        self.assertEqual(self.vision.count,3)

    def test_trigger_assigns_one_stable_product_id_preserved_by_all_results(self):
        self.vision = SimulatedVision(results=('ERROR','TIMEOUT','NG','NG','NG'))
        self.feed(False)
        with patch.object(self.vision, 'inspect', wraps=self.vision.inspect) as inspect:
            for _ in range(5):
                self.feed(True, True)

        product_ids = list(self.db.events)
        self.assertEqual(len(product_ids), 5)
        self.assertEqual(len(set(product_ids)), 5)
        self.assertTrue(all(pid.startswith('BL') and pid.strip() == pid for pid in product_ids))
        self.assertEqual([call.args[0] for call in inspect.call_args_list], product_ids)
        self.assertEqual([row[0] for row in self.db.products], product_ids)
        self.assertEqual([row[6].adapted['product_id'] for row in self.db.products], product_ids)
        self.assertEqual([row[4] for row in self.db.products],
                         ['ERROR','TIMEOUT','NG','NG','NG'])
        self.assertEqual([row[6].adapted['defect_type'] for row in self.db.products[2:]],
                         ['MISSING','BROKEN','WRONG_MODEL'])

    def test_runtime_tracking_precedes_simulated_ack_for_all_result_paths(self):
        self.vision = SimulatedVision(results=('OK','NG','NG','NG','ERROR','TIMEOUT'))
        self.feed(False)
        events = []
        original_begin = ProductTracking.begin_inspection
        original_complete = ProductTracking.complete_inspection
        original_route = ProductTracking.assign_routing_intent
        original_inspect = self.vision.inspect

        def begin(tracking):
            events.append(('begin', tracking.state))
            pending = original_begin(tracking)
            events.append(('pending', pending.state))
            return pending

        def inspect(product_id):
            events.append(('vision', product_id))
            return original_inspect(product_id)

        def complete(tracking, inspection):
            events.append(('complete', tracking.state, inspection.sorted_to))
            return original_complete(tracking, inspection)

        def route(tracking):
            events.append(('route', tracking.state, tracking.inspection.sorted_to,
                           tracking.routing_intent))
            return original_route(tracking)

        def sort(inspection):
            events.append(('sort', inspection.result, inspection.sorted_to))
            return simulate_sorting(inspection)

        tracked = []
        with patch.object(ProductTracking, 'begin_inspection', begin), \
             patch.object(ProductTracking, 'complete_inspection', complete), \
             patch.object(ProductTracking, 'assign_routing_intent', route), \
             patch.object(self.vision, 'inspect', side_effect=inspect), \
             patch('gateway.main.simulate_sorting', side_effect=sort):
            for _ in range(6):
                tracked.extend(process_frame(self.frame(True,True),self.vision))

        self.assertEqual([item.state for item in tracked],
                         ['NO_ACTION_REQUIRED','ACTION_PENDING','ACTION_PENDING',
                          'ACTION_PENDING','EXCEPTION','EXCEPTION'])
        self.assertEqual([item.inspection.result for item in tracked],
                         ['OK','NG','NG','NG','ERROR','TIMEOUT'])
        self.assertEqual([item.inspection.defect_type for item in tracked[1:4]],
                         ['MISSING','BROKEN','WRONG_MODEL'])
        self.assertEqual([item.routing_intent for item in tracked],
                         ['PASS_THROUGH','BIN_1','BIN_2','BIN_3','UNRESOLVED','UNRESOLVED'])
        self.assertTrue(all(item.inspection.sorted_to == 'UNKNOWN' for item in tracked))
        for index in range(0, len(events), 6):
            step = events[index:index + 6]
            self.assertEqual([item[0] for item in step],
                             ['begin','pending','vision','complete','route','sort'])
            self.assertEqual((step[0][1],step[1][1],step[3][1],step[3][2],
                              step[4][2],step[4][3],step[5][2]),
                             ('CREATED','INSPECTION_PENDING','INSPECTION_PENDING',
                              'UNKNOWN','UNKNOWN',None,'UNKNOWN'))
        self.assertEqual([row[5] for row in self.db.products],
                         ['OK','NG','NG','NG','UNKNOWN','UNKNOWN'])
        self.assertTrue(all(not hasattr(item, 'target_bin') for item in tracked))

    def test_fake_plc_multi_product_simulation_keeps_lifecycles_independent(self):
        plc = FakePLC()
        vision = SimulatedVision(results=('OK','NG','NG','NG','ERROR','TIMEOUT'))
        tracked = []
        for seq in range(13):
            frame = build_frame(self.rid,seq,plc,vision)
            self.db.now = frame.timestamp
            tracked.extend(process_frame(frame,vision))

        self.assertEqual(len(tracked),6)
        product_ids = [item.product_id for item in tracked]
        self.assertEqual(len(set(product_ids)),6)
        self.assertEqual(product_ids,[row[0] for row in self.db.products])
        self.assertEqual([item.inspection.product_id for item in tracked],product_ids)
        self.assertEqual([item.state for item in tracked],
                         ['NO_ACTION_REQUIRED','ACTION_PENDING','ACTION_PENDING',
                          'ACTION_PENDING','EXCEPTION','EXCEPTION'])
        self.assertEqual([item.routing_intent for item in tracked],
                         ['PASS_THROUGH','BIN_1','BIN_2','BIN_3','UNRESOLVED','UNRESOLVED'])
        self.assertEqual([item.inspection.defect_type for item in tracked],
                         [None,'MISSING','BROKEN','WRONG_MODEL',None,None])
        self.assertEqual([row[5] for row in self.db.products],
                         ['OK','NG','NG','NG','UNKNOWN','UNKNOWN'])
        self.assertTrue(all(item.inspection.sorted_to == 'UNKNOWN' for item in tracked))

    def test_no_product_id_before_confirmed_run_or_without_event(self):
        with patch.object(product_manager,'generate_product_id',wraps=product_manager.generate_product_id) as ids:
            self.feed(True,True)  # No observed STOP->RUN yet.
            self.feed(None,True,False)
            self.feed(False,True)
            self.feed(True,False)  # Active machine run, but no product trigger.
            self.assertEqual(len(self.db.sessions),1)
            self.assertEqual(self.db.events,{})
            ids.assert_not_called()
            self.feed(True,True)
            ids.assert_called_once()
            self.feed(False,True)
            self.assertEqual(ids.call_count,1)
        self.assertEqual(self.vision.count,1)

    def test_id_preserved_and_error_timeout_sorting_mismatch_detected(self):
        self.vision = SimulatedVision(results=('ERROR','TIMEOUT','OK','NG'))
        self.feed(False)
        self.feed(True,True)
        self.feed(True,True)
        frame = self.frame(True,True)
        record_frame(frame)
        event = pending_product_events(frame.id)[0]
        result = self.vision.inspect(event['product_id'])
        self.assertEqual(result.product_id,event['product_id'])
        record_inspection(frame.id,simulate_sorting(result, sorted_to='NG'))
        self.feed(True,True)
        data = snapshot(self.rid)
        v = data['vision_status']
        self.assertEqual(v['total_checked'],sum(v[k] for k in ('OK','NG','ERROR','TIMEOUT')))
        self.assertEqual((v['ERROR'],v['TIMEOUT'],v['OK'],v['NG']), (1,1,1,1))
        self.assertEqual((v['OK_rate_percent'],v['NG_rate_percent']), (50,50))
        self.assertEqual(v['sort_mismatch'],1)
        for p in data['products']:
            if p['result'] in ('ERROR','TIMEOUT'):
                self.assertEqual(p['sorted_to'],'UNKNOWN')
        self.assertTrue(any('lỗi/quá hạn' in w for w in analyze_rules(data)['warnings']))
        self.assertTrue(any('phân loại khác' in w for w in analyze_rules(data)['warnings']))

    def test_result_retry_no_double_count_and_conflict_rejected(self):
        self.feed(False)
        frame = self.frame(True,True)
        record_frame(frame)
        event = pending_product_events(frame.id)[0]
        data = simulate_sorting(self.vision.inspect(event['product_id']))
        self.assertTrue(record_inspection(frame.id,data))
        self.assertFalse(record_inspection(frame.id,data))
        conflict = data.model_copy(update={'sorted_to':'NG'})
        with self.assertRaisesRegex(ValueError,'Conflicting'):
            record_inspection(frame.id,conflict)
        with self.assertRaisesRegex(ValueError,'matching product trigger'):
            record_inspection(uuid4(),data)
        self.assertEqual(snapshot(self.rid)['vision_status']['total_checked'],1)

    def test_db_retry_keeps_cached_result_and_trigger_id(self):
        self.feed(False)
        frame = self.frame(True,True)
        cache = {}
        with patch('gateway.main.record_inspection',side_effect=OperationalError('offline')):
            with self.assertRaises(OperationalError):
                process_frame(frame,self.vision,cache)
        pid = next(iter(cache))
        tracking, acknowledged = cache[pid]
        self.assertEqual(tracking.state,'NO_ACTION_REQUIRED')
        self.assertEqual(tracking.routing_intent,'PASS_THROUGH')
        self.assertEqual(tracking.inspection.sorted_to,'UNKNOWN')
        self.assertEqual(acknowledged.sorted_to,'OK')
        self.assertEqual(len(self.db.events),1)
        self.assertEqual(self.vision.count,1)
        self.assertEqual(snapshot(self.rid)['vision_status']['pending_count'],1)
        completed = process_frame(frame,self.vision,cache)
        self.assertIs(completed[0],tracking)
        self.assertEqual(self.db.products[0][0],pid)
        self.assertEqual(self.vision.count,1)
        self.assertEqual(cache,{})
        self.assertEqual(snapshot(self.rid)['vision_status']['pending_count'],0)

    def test_retry_cache_rejects_another_products_lifecycle(self):
        self.feed(False)
        frame = self.frame(True,True)
        record_frame(frame)
        product_id = pending_product_events(frame.id)[0]['product_id']
        other_raw = Inspection(product_id='BL-other-cache',source='SIMULATION',result='OK')
        other_tracking = ProductTracking(product_id=other_raw.product_id).begin_inspection()
        other_tracking = other_tracking.complete_inspection(other_raw).assign_routing_intent()
        cache = {product_id:(other_tracking,simulate_sorting(other_raw))}
        with self.assertRaisesRegex(ValueError,'Cached product lifecycle'):
            process_frame(frame,self.vision,cache)
        self.assertEqual(self.vision.count,0)
        self.assertEqual(snapshot(self.rid)['vision_status']['pending_count'],1)

    def test_late_result_uses_original_trigger_after_stop(self):
        self.feed(False)
        frame = self.frame(True,True)
        record_frame(frame)
        event = pending_product_events(frame.id)[0]
        self.feed(False)
        finish_run(self.rid)
        record_inspection(frame.id,simulate_sorting(self.vision.inspect(event['product_id'])))
        self.assertEqual(snapshot(machine_run_id=event['machine_run_id'])['vision_status']['total_checked'],1)

    def test_vision_exceptions_are_terminal_results_wrong_id_stays_pending(self):
        self.feed(False)
        for exc,status in ((TimeoutError(),'TIMEOUT'),(RuntimeError(),'ERROR')):
            frame = self.frame(True,True)
            completed = process_frame(frame,Mock(inspect=Mock(side_effect=exc)))
            self.assertEqual(completed[0].state,'EXCEPTION')
            self.assertEqual(completed[0].inspection.result,status)
            self.assertEqual(completed[0].inspection.sorted_to,'UNKNOWN')
            self.assertEqual(self.db.products[-1][4:6],(status,'UNKNOWN'))
        frame = self.frame(True,True)
        wrong = Inspection(product_id='wrong',source='SIMULATION',result='OK',inspection_time=0)
        with self.assertRaisesRegex(ValueError,'preserve product ID'):
            process_frame(frame,Mock(inspect=Mock(return_value=wrong)))
        self.assertEqual(snapshot(self.rid)['vision_status']['pending_count'],1)

    def test_filter_second_machine_run_and_reject_wrong_collection(self):
        self.feed(False)
        self.feed(True,True)
        self.feed(False)
        first = next(iter(self.db.sessions))
        self.feed(True,True)
        second = next(reversed(self.db.sessions))
        self.feed(True,True)
        self.assertEqual(snapshot(machine_run_id=first)['vision_status']['total_checked'],1)
        self.assertEqual(snapshot(machine_run_id=second)['vision_status']['total_checked'],2)
        self.assertEqual(snapshot(self.rid)['vision_status']['total_checked'],3)
        with self.assertRaises(LookupError):
            snapshot(str(uuid4()),machine_run_id=first)
        with self.assertRaises(LookupError):
            snapshot(machine_run_id=str(uuid4()))

    def test_changed_sample_retry_and_invalid_source_rejected(self):
        self.feed(False)
        frame = self.frame(True,True)
        record_frame(frame)
        changed = frame.model_copy(update={'product_event':False})
        with self.assertRaises(ValueError):
            record_frame(changed)
        event = pending_product_events(frame.id)[0]
        wrong = Inspection(product_id=event['product_id'],source='REAL',result='OK',inspection_time=0)
        with self.assertRaisesRegex(ValueError,'source conflicts'):
            record_inspection(frame.id,wrong)
        self.assertEqual(snapshot(self.rid)['vision_status']['total_checked'],0)

    def test_only_failed_results_have_no_quality_rate(self):
        self.vision = SimulatedVision(results=('ERROR','TIMEOUT'))
        self.feed(False)
        self.feed(True,True)
        self.feed(True,True)
        v = production_summary(self.rid)
        self.assertEqual(v['total_product'],2)
        self.assertIsNone(v['OK_rate_percent'])
        self.assertIsNone(v['NG_rate_percent'])


    def test_precompleted_product_without_machine_run_is_rejected(self):
        frame = self.frame(True)
        frame = frame.model_copy(update={'products': [Inspection(product_id='orphan', result='OK', inspection_time=0)]})
        with self.assertRaisesRegex(ValueError, 'active machine run'):
            record_frame(frame)
        self.assertEqual(self.db.events, {})
        self.assertEqual(self.db.products, [])
        self.assertEqual(self.db.samples, {})
