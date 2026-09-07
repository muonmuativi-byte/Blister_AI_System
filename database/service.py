"""One repeatable-read snapshot for dashboard, API and AI."""
from datetime import datetime, timezone
from database.connection import transaction
from core.settings import STALE_SECONDS

def list_runs():
    with transaction(readonly=True) as cur:
        cur.execute('SELECT id,name,source,started_at,ended_at FROM blister.runs ORDER BY started_at DESC LIMIT 100')
        return [dict(zip(('id','name','source','started_at','ended_at'), (str(r[0]),*r[1:]))) for r in cur.fetchall()]

def snapshot(run_id=None):
    with transaction(readonly=True) as cur:
        if run_id is None:
            cur.execute('SELECT id,name,source,started_at,ended_at FROM blister.runs ORDER BY started_at DESC LIMIT 1')
        else:
            cur.execute('SELECT id,name,source,started_at,ended_at FROM blister.runs WHERE id=%s', (str(run_id),))
        row = cur.fetchone()
        if row is None:
            if run_id is not None:
                raise LookupError('Run not found')
            return empty_snapshot()
        run = dict(zip(('id','name','source','started_at','ended_at'), (str(row[0]),*row[1:])))
        rid = run['id']
        cur.execute('SELECT clock_timestamp()')
        now = cur.fetchone()[0]
        cur.execute('SELECT id,timestamp,payload FROM blister.samples WHERE run_id=%s ORDER BY seq DESC LIMIT 1',(rid,))
        latest = cur.fetchone()
        cur.execute('SELECT code,severity,description,raised_at FROM blister.active_alarms WHERE run_id=%s ORDER BY severity,code',(rid,))
        active = [dict(zip(('alarm_code','severity','description','raised_at'),r)) for r in cur.fetchall()]
        current = {'status':'NO_DATA','sample':None,'age_seconds':None,'stale_after_seconds':STALE_SECONDS,
                   'source':run['source'],'running':None,'servo_ready':None,'alarm_assessment':{'status':'UNKNOWN','alarms':None}}
        if latest:
            sid, timestamp, payload = latest
            age = (now-timestamp).total_seconds()
            status = ('INVALID_TIMESTAMP' if age<0 else 'ENDED' if run['ended_at'] else
                      'STALE' if age>STALE_SECONDS else 'DISCONNECTED' if not payload['connected'] else 'FRESH')
            current.update(status=status, age_seconds=max(0,age),sample={'id':str(sid),'timestamp':timestamp,**payload})
            if status=='FRESH':
                current.update(running=payload['running'],servo_ready=payload['servo_ready'],
                               alarm_assessment={'status':'ASSESSED','alarms':active})
        cur.execute("""SELECT COUNT(*), AVG((payload->>'speed')::float) FILTER(WHERE (payload->>'connected')::boolean),
                           COUNT(*) FILTER(WHERE (payload->>'alarm')::int<>0)
                       FROM blister.samples WHERE run_id=%s""",(rid,))
        samples,avg,alarm_samples = cur.fetchone()
        cur.execute("""SELECT COUNT(*),COUNT(*) FILTER(WHERE result='OK'),COUNT(*) FILTER(WHERE result='NG'),
                           COUNT(*) FILTER(WHERE result='ERROR'),COUNT(*) FILTER(WHERE result='TIMEOUT'),
                           COUNT(*) FILTER(WHERE sorted_to<>'UNKNOWN'),
                           COUNT(*) FILTER(WHERE sorted_to<>'UNKNOWN' AND sorted_to<>result)
                       FROM blister.products WHERE run_id=%s""",(rid,))
        total,ok,ng,error,timeout,sorted_count,mismatch = cur.fetchone()
        cur.execute("SELECT payload->>'defect_type',count(*) FROM blister.products WHERE run_id=%s AND result='NG' GROUP BY 1",(rid,))
        defects = dict(cur.fetchall())
        cur.execute('SELECT id,timestamp,code,description,severity,event FROM blister.alarm_events WHERE run_id=%s ORDER BY id DESC LIMIT 20',(rid,))
        events = [dict(zip(('id','timestamp','alarm_code','description','severity','event'),r)) for r in cur.fetchall()]
        cur.execute('SELECT id,timestamp,result,sorted_to,payload FROM blister.products WHERE run_id=%s ORDER BY timestamp DESC,id DESC LIMIT 10',(rid,))
        products = [{'product_id':r[0],'timestamp':r[1],**r[4]} for r in cur.fetchall()]
        level = 'UNKNOWN' if current['status']!='FRESH' else 'CRITICAL' if any(a['severity']=='CRITICAL' for a in active) else 'WARNING' if active else 'NORMAL'
        return {'run':run,'as_of':now,'current_machine':current,'active_alarms':active,'alarm_history':events,
                'assessment_level':level,'machine_status':{'samples':samples,'average_speed':avg,'alarm_count':alarm_samples},
                'vision_status':{'total_checked':total,'OK':ok,'NG':ng,'ERROR':error,'TIMEOUT':timeout,'defects':defects,
                                 'sorted_count':sorted_count,'sort_mismatch':mismatch,
                                 'NG_rate_percent':round(100*ng/(ok+ng),2) if ok+ng else None},
                'products':products}

def empty_snapshot():
    return {'run':None,'as_of':datetime.now(timezone.utc),'assessment_level':'UNKNOWN',
            'current_machine':{'status':'NO_DATA','sample':None,'age_seconds':None,'stale_after_seconds':STALE_SECONDS,
                               'source':'UNKNOWN','running':None,'servo_ready':None,'alarm_assessment':{'status':'UNKNOWN','alarms':None}},
            'active_alarms':[],'alarm_history':[],'products':[],
            'machine_status':{'samples':0,'average_speed':None,'alarm_count':0},
            'vision_status':{'total_checked':0,'OK':0,'NG':0,'ERROR':0,'TIMEOUT':0,'defects':{},'sorted_count':0,'sort_mismatch':0,'NG_rate_percent':None}}
