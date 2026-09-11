"""Run separately: python -m notifications.worker. No Gateway/FastAPI import hooks."""
import argparse
from datetime import datetime, timezone
import json
import logging
import threading
from uuid import uuid4
from database.connection import get_connection
from notifications.config import load_config
from notifications.smtp import send_alarm

log=logging.getLogger('blister.email')
# Dedicated session-level lock, unrelated to repository flow/interlock locks.
LOCK_KEYS=(1112295763,1162690889)
BATCH_SIZE=50


class AlarmWorker:
    def __init__(self,config,connection_factory=get_connection,sender=send_alarm):
        self.config=config;self.connection_factory=connection_factory;self.sender=sender
        self.connection=None;self.last_id=None

    def start(self):
        if self.config.state!='ENABLED':return self.config.state
        try:
            self.connection=self.connection_factory()
            self.connection.set_session(readonly=True,autocommit=True)
            with self.connection.cursor() as cur:
                cur.execute('SELECT pg_try_advisory_lock(%s,%s)',LOCK_KEYS)
                if not cur.fetchone()[0]:self.close();return 'ALREADY_RUNNING'
                # Deliberately do not replay old alarms or backlog after restart.
                cur.execute('SELECT COALESCE(MAX(id),0) FROM blister.alarm_events')
                self.last_id=cur.fetchone()[0]
            return 'ENABLED'
        except Exception:
            self.close();log.warning('Email worker UNAVAILABLE: database initialization failed');return 'UNAVAILABLE'

    def poll(self):
        if self.connection is None or self.last_id is None:return []
        with self.connection.cursor() as cur:
            cur.execute("""SELECT e.id,a.alarm_instance_id,a.code,a.severity,a.description,a.source,a.raised_at,a.machine_run_id
                FROM blister.alarm_events e JOIN blister.alarm_instances a ON a.alarm_instance_id=e.alarm_instance_id
                WHERE e.id>%s AND e.event='RAISED' ORDER BY e.id LIMIT %s""",(self.last_id,BATCH_SIZE))
            rows=cur.fetchall()
        outcomes=[]
        for row in rows:
            if row[0]<=self.last_id:continue
            self.last_id=row[0]  # Consume before SMTP. Failure is not retried on the next poll.
            alarm=dict(zip(('alarm_instance_id','code','severity','description','source','raised_at','machine_run_id'),row[1:]))
            if alarm['severity'] not in self.config.severities:continue
            try:result=self.sender(self.config,alarm)
            except Exception:
                log.warning('Email worker send failed; no automatic retry');result='NOTIFICATION_ERROR'
            outcomes.append(result)
        return outcomes

    def close(self):
        if self.connection is not None:
            try:self.connection.close()  # Releases the notification-only advisory lock.
            except Exception:pass
            self.connection=None
        self.last_id=None


def run(config,stop=None):
    if config.state!='ENABLED':
        log.info('Email %s: %s',config.state,config.reason);return 0 if config.state=='DISABLED' else 2
    worker=AlarmWorker(config);state=worker.start()
    if state!='ENABLED':log.warning('Email worker %s',state);return 2
    stop=stop or threading.Event()
    log.info('Email ENABLED: new RAISED only; no replay; one attempt per instance')
    try:
        while not stop.is_set():
            worker.poll()
            stop.wait(config.poll_seconds)
    except KeyboardInterrupt:pass
    except Exception:
        log.warning('Email worker UNAVAILABLE: read failed; stopped without retrying');return 2
    finally:worker.close()
    return 0


def main(argv=None):
    parser=argparse.ArgumentParser(description='Optional alarm email worker; no replay of old alarms.')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='Print safe configuration status only; no DB/SMTP connection')
    mode.add_argument('--test',action='store_true',help='Send exactly one SIMULATION/TEST message; no database writes')
    args=parser.parse_args(argv);config=load_config()
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    if args.check:
        print(json.dumps(config.public_status()));return 0 if config.state!='UNAVAILABLE' else 2
    if args.test:
        if config.state!='ENABLED':print(json.dumps(config.public_status()));return 2
        alarm={'alarm_instance_id':str(uuid4()),'code':'EMAIL_TEST','severity':'CRITICAL','description':'Local SMTP smoke test.',
               'source':'SIMULATION','raised_at':datetime.now(timezone.utc),'machine_run_id':None}
        result=send_alarm(config,alarm,test=True)
        print(json.dumps({'test':'SIMULATION/TEST','result':result}));return 0 if result=='SMTP_ACCEPTED' else 2
    return run(config)


if __name__=='__main__':raise SystemExit(main())
