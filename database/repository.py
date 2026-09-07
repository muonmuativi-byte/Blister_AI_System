"""Atomic, idempotent frame writes. All new data lives in schema blister."""
from uuid import uuid4
from psycopg2.extras import Json
from database.connection import transaction
from core.models import Frame
from core.alarms import check_alarm
from database.products import create_product_event, persist_inspection
from database.machine_runs import lock_flow, lock_collection_flow, interrupt_runs, record_machine_state

def create_run(name='Mô phỏng', source='SIMULATION', run_id=None, flow_id='main'):
    if source not in ('SIMULATION', 'REAL') or not isinstance(flow_id, str) or not flow_id.strip():
        raise ValueError('Source and machine flow identity are required')
    run_id = str(run_id or uuid4())
    with transaction() as cur:
        lock_flow(cur, source, flow_id)
        cur.execute('SELECT source,flow_id,ended_at FROM blister.runs WHERE id=%s', (run_id,))
        existing = cur.fetchone()
        if existing:
            if existing != (source, flow_id, None):
                raise ValueError('Collection identity conflicts or has already ended')
            return run_id
        # A new producer takes over this logical flow. Old writers are fenced by ended_at.
        interrupt_runs(cur, source, flow_id, 'RESTART')
        cur.execute('UPDATE blister.runs SET ended_at=clock_timestamp() WHERE source=%s AND flow_id=%s AND ended_at IS NULL',
                    (source,flow_id))
        cur.execute('INSERT INTO blister.runs(id,name,source,flow_id) VALUES(%s,%s,%s,%s)',
                    (run_id,name,source,flow_id))
    return run_id

def finish_run(run_id):
    with transaction() as cur:
        source, flow_id = lock_collection_flow(cur, str(run_id))
        # An old process finishing must never interrupt the new owner's session.
        cur.execute('SELECT ended_at FROM blister.runs WHERE id=%s FOR UPDATE', (str(run_id),))
        if cur.fetchone()[0] is not None:
            return
        interrupt_runs(cur, source, flow_id, 'COLLECTION_ENDED')
        cur.execute('UPDATE blister.runs SET ended_at=clock_timestamp() WHERE id=%s', (str(run_id),))

def record_frame(data):
    frame = data if isinstance(data, Frame) else Frame.model_validate(data)
    run_id, frame_id = str(frame.run_id), str(frame.id)
    machine = {**frame.machine.model_dump(), 'product_event': frame.product_event}
    with transaction() as cur:
        source, flow_id = lock_collection_flow(cur, run_id)
        # Serialize writers in the run; state transitions and all product rows commit together.
        cur.execute('SELECT ended_at FROM blister.runs WHERE id=%s FOR UPDATE', (run_id,))
        run = cur.fetchone()
        if run is None:
            raise ValueError('Unknown run')
        cur.execute('SELECT id,timestamp,payload FROM blister.samples WHERE run_id=%s AND seq=%s', (run_id,frame.seq))
        existing = cur.fetchone()
        if existing:
            if str(existing[0]) != frame_id or existing[1] != frame.timestamp or existing[2] != machine:
                raise ValueError('Sequence already belongs to a different frame')
            for product in frame.products:
                persist_inspection(cur, frame_id, product)
            return False  # Retry after a lost commit acknowledgement.
        if run[0] is not None:
            raise ValueError('Run already ended')
        cur.execute('SELECT seq,timestamp,payload FROM blister.samples WHERE run_id=%s ORDER BY seq DESC LIMIT 1', (run_id,))
        previous = cur.fetchone()
        if previous and (frame.seq <= previous[0] or frame.timestamp < previous[1]):
            raise ValueError('Out-of-order frame')
        machine_run_id = record_machine_state(cur, frame, previous, source, flow_id)
        if frame.products and machine_run_id is None:
            raise ValueError('Products require an active machine run at the trigger')
        cur.execute('INSERT INTO blister.samples(id,run_id,seq,timestamp,payload,machine_run_id) VALUES(%s,%s,%s,%s,%s,%s)',
                    (frame_id,run_id,frame.seq,frame.timestamp,Json(machine),machine_run_id))
        if frame.product_event and machine_run_id is not None:
            create_product_event(cur, frame_id)
        for ordinal, product in enumerate(frame.products):
            create_product_event(cur, frame_id, ordinal, product.product_id)
            persist_inspection(cur, frame_id, product)
        cur.execute('SELECT code,severity,description,raised_at FROM blister.active_alarms WHERE run_id=%s', (run_id,))
        active = {r[0]: {'severity':r[1], 'description':r[2]} for r in cur.fetchall()}
        if machine['connected']:
            desired = {a['alarm_code']: a for a in check_alarm(machine)}
        else:
            # Communication loss never clears an unresolved device fault.
            desired = {code: {'alarm_code':code, **a} for code,a in active.items()}
            desired['CONNECTION_LOST'] = {'alarm_code':'CONNECTION_LOST','severity':'CRITICAL','description':'Gateway cannot read device'}
        for code in active.keys() - desired.keys():
            a = active[code]
            cur.execute('DELETE FROM blister.active_alarms WHERE run_id=%s AND code=%s', (run_id,code))
            cur.execute('INSERT INTO blister.alarm_events(run_id,sample_id,timestamp,code,severity,description,event) VALUES(%s,%s,%s,%s,%s,%s,%s)',
                        (run_id,frame_id,frame.timestamp,code,a['severity'],a['description'],'CLEARED'))
        for code in desired.keys() - active.keys():
            a = desired[code]
            cur.execute('INSERT INTO blister.active_alarms(run_id,code,severity,description,raised_at) VALUES(%s,%s,%s,%s,%s)',
                        (run_id,code,a['severity'],a['description'],frame.timestamp))
            cur.execute('INSERT INTO blister.alarm_events(run_id,sample_id,timestamp,code,severity,description,event) VALUES(%s,%s,%s,%s,%s,%s,%s)',
                        (run_id,frame_id,frame.timestamp,code,a['severity'],a['description'],'RAISED'))
    return True
