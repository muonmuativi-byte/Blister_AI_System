"""Binary API/workbook and report query regressions; no real DB or network."""
import asyncio
from datetime import datetime, timezone, timedelta
from io import BytesIO
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch, MagicMock
from urllib.parse import urlsplit
from uuid import uuid4
from openpyxl import load_workbook
from backend.main import app
from backend.excel import history_workbook, events_workbook, alarms_workbook, MIME
from core.settings import WEB_ORIGIN
from database.auth import InvalidSession
from database.reports import history_report, events_report, alarms_report, ReportTooLarge

NOW=datetime(2026,9,11,8,tzinfo=timezone.utc)
MID=uuid4();RID=uuid4()


def history_data():
    return {'generated_at':NOW,'machine_run':{'id':str(MID),'collection_run_id':str(RID),'source':'SIMULATION','status':'ENDED',
        'started_at':NOW-timedelta(seconds=10),'ended_at':NOW,'duration_seconds':10,'end_reason':'STOP'},
        'summary':{'total_checked':4,'OK':1,'NG':1,'ERROR':1,'TIMEOUT':1,'OK_rate_percent':50,'NG_rate_percent':50,'pending_count':0,'sorted_count':2,'sort_mismatch':0},
        'products':[{'timestamp':NOW,'product_id':'=HYPERLINK("bad")','result':'NG','defect_type':'@evil','sorted_to':'NG','inspection_time':0,'source':'SIMULATION','password':'NEVER_EXPORT'}],
        'telemetry':[{'timestamp':NOW,'source':'SIMULATION','connected':True,'running':True,'servo_ready':None,'speed':12}]}


async def request(path,authenticated=True,role='OBSERVER'):
    messages=[];route,_,query=path.partition('?')
    headers=[(b'host',urlsplit(WEB_ORIGIN).netloc.encode())]
    if authenticated:headers.append((b'cookie',b'scada_session=test-fixture'))
    scope={'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':'GET','scheme':'http','path':route,'raw_path':route.encode(),'query_string':query.encode(),'root_path':'','headers':headers,'client':('127.0.0.1',123),'server':('127.0.0.1',8000)}
    async def receive():return {'type':'http.request','body':b'','more_body':False}
    async def send(message):messages.append(message)
    def session(token):
        if not authenticated:raise InvalidSession()
        return SimpleNamespace(role=role,user_id='test-user',username='operator')
    with patch('backend.auth.get_session',side_effect=session):await app(scope,receive,send)
    head=next(m for m in messages if m['type']=='http.response.start')
    body=b''.join(m.get('body',b'') for m in messages if m['type']=='http.response.body')
    return head['status'],dict(head['headers']),body


class ExcelTests(unittest.TestCase):
    def setUp(self):
        self.runner=asyncio.Runner();self.runner.get_loop();self.addCleanup(self.runner.close)
        patch('psycopg2.connect',side_effect=AssertionError('Unexpected DB')).start()
        patch('socket.socket.connect',side_effect=AssertionError('Unexpected network')).start()
        self.addCleanup(patch.stopall)

    def test_history_workbook_types_headers_and_formula_injection(self):
        wb=load_workbook(BytesIO(history_workbook(history_data())))
        self.assertEqual(wb.sheetnames,['Summary','Products','Telemetry'])
        summary=dict(wb['Summary'].iter_rows(min_row=6,values_only=True))
        self.assertEqual(summary['Machine run'],str(MID));self.assertEqual(summary['Total'],4)
        self.assertEqual(summary['OK rate'],0.5)
        rate=next(row[1] for row in wb['Summary'] if row[0].value=='OK rate')
        self.assertEqual(rate.number_format,'0.00%')
        self.assertEqual(wb['Products']['A6'].value,NOW.replace(tzinfo=None))
        self.assertEqual(wb['Products']['B6'].data_type,'s');self.assertEqual(wb['Products']['B6'].value,'=HYPERLINK("bad")')
        self.assertEqual(wb['Products']['F6'].value,0)
        self.assertEqual(wb['Products']['A5'].value,'Timestamp (UTC)')
        for sheet in wb:
            self.assertEqual(sheet.freeze_panes,'A6');self.assertTrue(sheet.auto_filter.ref)
            for row in sheet:
                for c in row:
                    self.assertNotEqual(c.data_type,'f');self.assertNotEqual(c.value,'NEVER_EXPORT')

    def test_empty_workbooks_remain_valid_and_omit_arbitrary_metadata(self):
        history=history_data();history['products']=[];history['telemetry']=[]
        wb=load_workbook(BytesIO(history_workbook(history)))
        self.assertIn('No records',wb['Products']['A4'].value);self.assertEqual(wb['Products'].max_row,5)
        event={'timestamp':NOW,'category':'AUTH','event_type':'LOGIN_SUCCESS','message':'Login','source':'SYSTEM',
               'metadata':{'password':'NEVER_EXPORT','session_token':'TOKEN_VALUE'},'actor_name':None}
        ew=load_workbook(BytesIO(events_workbook({'generated_at':NOW,'filters':{},'items':[event]})))
        values=str(list(ew['Events'].values))
        self.assertNotIn('NEVER_EXPORT',values);self.assertNotIn('TOKEN_VALUE',values)
        self.assertEqual(ew['Events']['F6'].value,'—')
        aw=load_workbook(BytesIO(alarms_workbook({'generated_at':NOW,'scope':None,'active':[],'history':[]})))
        self.assertEqual(aw.sheetnames,['Active','History']);self.assertIn('No records',aw['History']['A4'].value)

    def test_alarm_ack_and_clear_fields_are_distinct(self):
        alarm={'severity':'CRITICAL','state':'ACTIVE_ACKNOWLEDGED','code':'PLC_ALARM','description':'Alarm',
               'source':'SIMULATION','raised_at':NOW,'acknowledged_at':NOW,'acknowledged_by':'manager-id','cleared_at':None,'machine_run_id':str(MID)}
        wb=load_workbook(BytesIO(alarms_workbook({'generated_at':NOW,'scope':{'source':'SIMULATION','flow_id':'main'},'active':[alarm],'history':[{**alarm,'state':'CLOSED','cleared_at':NOW}]})))
        self.assertEqual(wb['Active']['B6'].value,'ACTIVE_ACKNOWLEDGED');self.assertEqual(wb['Active']['I6'].value,'—')
        self.assertEqual(wb['History']['B6'].value,'CLOSED');self.assertIsInstance(wb['History']['I6'].value,datetime)
        self.assertEqual(wb['Active']['H6'].value,'manager-id')

    def test_authenticated_endpoints_filename_mime_and_read_policy(self):
        for role in ('OBSERVER','MANAGER'):
            with patch('backend.reports.history_report',return_value=history_data()) as read:
                status,headers,body=self.runner.run(request('/exports/history.xlsx?machine_run_id='+str(MID),role=role))
                self.assertEqual(status,200);read.assert_called_once_with(MID)
                self.assertEqual(headers[b'content-type'].decode(),MIME)
                self.assertIn(str(MID).encode(),headers[b'content-disposition']);self.assertIn(b'.xlsx',headers[b'content-disposition'])
                self.assertEqual(headers[b'cache-control'],b'no-store');self.assertEqual(load_workbook(BytesIO(body)).sheetnames,['Summary','Products','Telemetry'])
            with patch('backend.reports.events_report',return_value={'generated_at':NOW,'filters':{},'items':[]}) as read:
                status,_,body=self.runner.run(request('/exports/events.xlsx?category=MACHINE&source=SIMULATION&event_type=MACHINE_RUN_ENDED&start=2026-09-01T00:00:00Z&machine_run_id='+str(MID),role=role))
                self.assertEqual(status,200);self.assertEqual(read.call_args.kwargs['include_auth'],role=='MANAGER')
                self.assertEqual(read.call_args.kwargs['machine_run_id'],MID);self.assertEqual(read.call_args.kwargs['category'],'MACHINE')
                self.assertEqual(load_workbook(BytesIO(body)).sheetnames,['Events'])
            with patch('backend.reports.alarms_report',return_value={'generated_at':NOW,'scope':None,'active':[],'history':[]}) as read:
                status,_,body=self.runner.run(request('/exports/alarms.xlsx?run_id='+str(RID),role=role))
                self.assertEqual(status,200);read.assert_called_once_with(RID)
                self.assertEqual(load_workbook(BytesIO(body)).sheetnames,['Active','History'])

    def test_unauthenticated_invalid_filter_and_oversized_exports(self):
        for path in ('/exports/history.xlsx?machine_run_id='+str(MID),'/exports/events.xlsx','/exports/alarms.xlsx'):
            self.assertEqual(self.runner.run(request(path,False))[0],401)
        for query in ('start=invalid','category=INVALID','start=2026-09-11T00:00:00Z&end=2026-09-01T00:00:00Z','start=2026-09-01T00:00:00'):
            self.assertEqual(self.runner.run(request('/exports/events.xlsx?'+query))[0],422)
        self.assertEqual(self.runner.run(request('/exports/history.xlsx?machine_run_id=invalid'))[0],422)
        with patch('backend.reports.history_report',side_effect=ReportTooLarge('Too many rows')):
            self.assertEqual(self.runner.run(request('/exports/history.xlsx?machine_run_id='+str(MID)))[0],413)
        with patch('backend.reports.history_report',side_effect=LookupError()):
            self.assertEqual(self.runner.run(request('/exports/history.xlsx?machine_run_id='+str(MID)))[0],404)

    def test_event_export_reuses_cursor_filter_role_in_one_readonly_transaction(self):
        cur=MagicMock();cur.fetchone.return_value=(NOW,)
        with patch('database.reports.transaction') as transaction,patch('database.reports.list_events',side_effect=[{'items':[{'event_id':'1'}],'next_cursor':'opaque'}, {'items':[{'event_id':'2'}],'next_cursor':None}]) as read:
            transaction.return_value.__enter__.return_value=cur
            data=events_report(include_auth=False,category='MACHINE',source='SIMULATION',start=NOW)
            transaction.assert_called_once_with(readonly=True)
            self.assertEqual(len(data['items']),2);self.assertEqual(read.call_args_list[1].kwargs['cursor'],'opaque')
            for call in read.call_args_list:
                self.assertIs(call.kwargs['_cursor'],cur);self.assertFalse(call.kwargs['include_auth'])
                self.assertEqual(call.kwargs['category'],'MACHINE');self.assertEqual(call.kwargs['start'],NOW)
        with patch('database.reports.transaction') as transaction:
            with self.assertRaises(ValueError):events_report(include_auth=False,start=NOW,end=NOW-timedelta(days=1))
            transaction.assert_not_called()

    def test_history_reuses_snapshot_and_scopes_telemetry_with_bound(self):
        cur=MagicMock();cur.fetchone.return_value=(MID,RID,'SIMULATION','main',NOW-timedelta(seconds=10),NOW,'ENDED','STOP',NOW)
        cur.fetchall.return_value=[(NOW,{'connected':False,'speed':999,'running':None,'password':'NEVER_EXPORT'})]
        with patch('database.reports.transaction') as transaction,patch('database.reports.snapshot',return_value={'as_of':NOW,'products':[],'vision_status':{'total_checked':0}}) as snap:
            transaction.return_value.__enter__.return_value=cur
            data=history_report(MID)
            transaction.assert_called_once_with(readonly=True);snap.assert_called_once_with(str(RID),MID,_cursor=cur,_product_limit=10001)
            self.assertEqual(cur.execute.call_args.args[1],(str(RID),str(MID),10001))
            self.assertIsNone(data['telemetry'][0]['speed']);self.assertNotIn('password',data['telemetry'][0])
        with patch('database.reports.transaction') as transaction,patch('database.reports.snapshot',return_value={'as_of':NOW,'products':[{}]*10001,'vision_status':{}}):
            transaction.return_value.__enter__.return_value=cur
            with self.assertRaises(ReportTooLarge):history_report(MID)

    def test_alarm_export_uses_same_scope_and_cleared_subset_as_ui(self):
        cur=MagicMock()
        with patch('database.reports.transaction') as transaction,patch('database.reports.list_alarms',side_effect=[{'as_of':NOW,'alarm_scope':{'source':'SIMULATION','flow_id':'main'},'items':[{'cleared_at':None}]},{'items':[{'cleared_at':None},{'cleared_at':NOW}]}]) as read:
            transaction.return_value.__enter__.return_value=cur
            result=alarms_report(RID)
            transaction.assert_called_once_with(readonly=True)
            self.assertEqual(len(result['active']),1);self.assertEqual(result['history'],[{'cleared_at':NOW}])
            self.assertEqual([c.args for c in read.call_args_list],[(RID,True),(RID,False)])
            self.assertTrue(all(c.kwargs['_cursor'] is cur for c in read.call_args_list))
