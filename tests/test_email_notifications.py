"""Offline email policy tests: SMTP and database connections are test doubles."""
from datetime import datetime, timezone
import io
import smtplib
import threading
import unittest
from unittest.mock import MagicMock, Mock, patch
from uuid import uuid4

from notifications.config import EmailConfig, load_config
from notifications.smtp import alarm_message, send_alarm
from notifications.worker import AlarmWorker, main, run


def configured(**overrides):
    env = dict(BLISTER_EMAIL_ENABLED='true', SMTP_HOST='smtp.example.invalid',
               SMTP_FROM='scada@example.invalid', SMTP_TO='operator@example.invalid')
    env.update(overrides)
    return load_config(env)


def alarm(**overrides):
    value = dict(alarm_instance_id=str(uuid4()), code='PLC_ALARM', severity='CRITICAL',
                 description='Alarm condition', source='SIMULATION',
                 raised_at=datetime.now(timezone.utc), machine_run_id=str(uuid4()))
    value.update(overrides)
    return value


class Feed:
    """Committed alarm transition feed; rejects any SQL write."""
    def __init__(self):
        self.rows = []
        self.locked = False
        self.sessions = []

    def add(self, item, event='RAISED'):
        fields = ('alarm_instance_id', 'code', 'severity', 'description', 'source', 'raised_at', 'machine_run_id')
        self.rows.append((len(self.rows) + 1, event, tuple(item[k] for k in fields)))

    def connect(self):
        feed = self
        class Connection:
            owns_lock = False
            def set_session(self, **kwargs):
                feed.sessions.append(kwargs)
            def cursor(self):
                conn = self
                class Cursor:
                    def __enter__(self): return self
                    def __exit__(self, *args): pass
                    def execute(self, sql, params=()):
                        if sql.startswith('SELECT pg_try_advisory_lock'):
                            conn.owns_lock = not feed.locked
                            feed.locked = True
                            self.one = (conn.owns_lock,)
                        elif sql.startswith('SELECT COALESCE(MAX(id),0)'):
                            self.one = (max((r[0] for r in feed.rows), default=0),)
                        elif sql.startswith('SELECT e.id,'):
                            assert "e.event='RAISED'" in sql
                            self.many = [(r[0], *r[2]) for r in feed.rows if r[0] > params[0] and r[1] == 'RAISED'][:params[1]]
                        else:
                            raise AssertionError('Unexpected SQL or database write')
                    def fetchone(self): return self.one
                    def fetchall(self): return self.many
                return Cursor()
            def close(self):
                if self.owns_lock: feed.locked = False
                self.owns_lock = False
        return Connection()


class EmailTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch('psycopg2.connect', side_effect=AssertionError('Real DB forbidden')).start()
        patch('socket.socket.connect', side_effect=AssertionError('Real network forbidden')).start()
        self.smtp = patch('notifications.smtp.smtplib.SMTP').start()
        self.ssl = patch('notifications.smtp.smtplib.SMTP_SSL').start()
        self.client = self.smtp.return_value.__enter__.return_value
        self.client.send_message.return_value = {}
        self.ssl.return_value.__enter__.return_value.send_message.return_value = {}
        self.feed = Feed()

    def worker(self, config=None, sender=send_alarm):
        worker = AlarmWorker(config or configured(), self.feed.connect, sender)
        self.addCleanup(worker.close)
        self.assertEqual(worker.start(), 'ENABLED')
        return worker

    def test_disabled_missing_and_invalid_config_fail_closed(self):
        self.assertEqual(load_config({}).state, 'DISABLED')
        self.assertEqual(load_config({'BLISTER_EMAIL_ENABLED':'true'}).reason, 'MISSING_SMTP_CONFIG')
        for fields in ({'SMTP_PORT':'0'}, {'SMTP_TIMEOUT_SECONDS':'nan'}, {'SMTP_TIMEOUT_SECONDS':'31'},
                       {'SMTP_USE_SSL':'true'}, {'SMTP_USE_TLS':'false'}, {'SMTP_USERNAME':'user'},
                       {'SMTP_FROM':'not an address'}, {'SMTP_TO':'bad\r\nBcc: victim@example.invalid'},
                       {'SMTP_HOST':'smtp host'}, {'BLISTER_EMAIL_ENABLED':'maybe'},
                       {'BLISTER_EMAIL_SEVERITIES':'INFO'}, {'BLISTER_EMAIL_POLL_SECONDS':'0'}):
            with self.subTest(fields=tuple(fields)):
                self.assertEqual(configured(**fields).state, 'UNAVAILABLE')
        connector = Mock()
        worker = AlarmWorker(EmailConfig(), connector)
        self.assertEqual(worker.start(), 'DISABLED')
        self.assertEqual(worker.poll(), [])
        self.assertEqual(send_alarm(EmailConfig(), alarm()), 'DISABLED')
        connector.assert_not_called()
        self.smtp.assert_not_called()

    def test_config_and_message_do_not_include_secret_metadata(self):
        cfg = configured(SMTP_USERNAME='private-user', SMTP_PASSWORD='private-password')
        public = repr(cfg) + str(cfg.public_status())
        for secret in ('private-user', 'private-password', 'operator@example.invalid'):
            self.assertNotIn(secret, public)
        item = alarm(password='hidden-password', session_token='hidden-token', payload={'secret':'hidden-payload'})
        msg = alarm_message(cfg, item)
        body = msg.get_content()
        for secret in ('private-password', 'hidden-password', 'hidden-token', 'hidden-payload'):
            self.assertNotIn(secret, msg.as_string())
        for text in ('SOURCE: SIMULATION', item['machine_run_id'], item['description'], item['alarm_instance_id'], 'Raised time (UTC):'):
            self.assertIn(text, body)
        self.assertIn('SIMULATION', msg['Subject'])
        self.assertIn('REAL', alarm_message(cfg, alarm(source='REAL'))['Subject'])
        self.assertIn('UNKNOWN', alarm_message(cfg, alarm(source=None))['Subject'])

    def test_tls_timeout_and_single_send(self):
        cfg = configured(SMTP_USERNAME='example-user', SMTP_PASSWORD='example-password')
        self.assertEqual(send_alarm(cfg, alarm()), 'SMTP_ACCEPTED')
        self.assertEqual(self.smtp.call_args.kwargs['timeout'], 10)
        self.client.starttls.assert_called_once()
        self.client.login.assert_called_once_with('example-user', 'example-password')
        self.client.send_message.assert_called_once()
        names = [call[0] for call in self.client.method_calls]
        self.assertLess(names.index('starttls'), names.index('login'))
        self.assertEqual(self.client.send_message.call_args.kwargs['to_addrs'], ['operator@example.invalid'])

    def test_ssl_and_loopback_config(self):
        cfg = configured(SMTP_USE_TLS='false', SMTP_USE_SSL='true', SMTP_PORT='465')
        self.assertEqual(send_alarm(cfg, alarm()), 'SMTP_ACCEPTED')
        self.ssl.assert_called_once()
        self.ssl.return_value.__enter__.return_value.starttls.assert_not_called()
        self.smtp.assert_not_called()
        self.assertEqual(configured(SMTP_HOST='localhost', SMTP_USE_TLS='false').state, 'ENABLED')

    def test_new_instance_once_repeat_poll_then_second_instance(self):
        worker = self.worker()
        first = alarm()
        self.feed.add(first)
        self.assertEqual(worker.poll(), ['SMTP_ACCEPTED'])
        for _ in range(5): self.assertEqual(worker.poll(), [])
        self.feed.add(first, 'CLEARED')
        self.assertEqual(worker.poll(), [])
        second = alarm()
        self.feed.add(second)
        self.assertEqual(worker.poll(), ['SMTP_ACCEPTED'])
        self.assertEqual(self.client.send_message.call_count, 2)
        ids = [c.args[0]['Message-ID'] for c in self.client.send_message.call_args_list]
        self.assertNotEqual(*ids)
        self.assertEqual(self.feed.sessions, [{'readonly':True, 'autocommit':True}])

    def test_start_restart_skip_history_and_second_worker_is_excluded(self):
        self.feed.add(alarm())
        worker = self.worker()
        self.assertEqual(worker.poll(), [])
        other = AlarmWorker(configured(), self.feed.connect)
        self.assertEqual(other.start(), 'ALREADY_RUNNING')
        self.feed.add(alarm())
        self.assertEqual(worker.poll(), ['SMTP_ACCEPTED'])
        worker.close()
        self.feed.add(alarm())  # Downtime deliberately not replayed.
        restarted = self.worker()
        self.assertEqual(restarted.poll(), [])
        self.client.send_message.assert_called_once()

    def test_warning_is_opt_in(self):
        worker = self.worker()
        self.feed.add(alarm(severity='WARNING'))
        self.assertEqual(worker.poll(), [])
        worker.close()
        worker = self.worker(configured(BLISTER_EMAIL_SEVERITIES='CRITICAL,WARNING'))
        self.feed.add(alarm(severity='WARNING'))
        self.assertEqual(worker.poll(), ['SMTP_ACCEPTED'])

    def test_smtp_errors_are_redacted_consumed_and_not_retried(self):
        for exc, expected in ((TimeoutError('secret-reply'), 'TIMEOUT'),
                              (smtplib.SMTPAuthenticationError(535, b'secret-reply'), 'AUTH_FAILED'),
                              (smtplib.SMTPException('secret-reply'), 'SMTP_FAILED'),
                              (OSError('secret-reply'), 'NETWORK_ERROR')):
            with self.subTest(expected=expected):
                worker = self.worker()
                self.feed.add(alarm())
                self.client.send_message.side_effect = exc
                with self.assertLogs('blister.email', level='WARNING') as logs:
                    self.assertEqual(worker.poll(), [expected])
                self.assertNotIn('secret-reply', str(logs.output))
                self.assertEqual(worker.poll(), [])
                worker.close()
                restarted = self.worker()
                self.assertEqual(restarted.poll(), [])
                restarted.close()
        self.assertEqual(self.client.send_message.call_count, 4)

    def test_partial_refusal_is_not_retried(self):
        worker = self.worker()
        self.client.send_message.return_value = {'private-recipient': (550, b'private-reply')}
        self.feed.add(alarm())
        with self.assertLogs('blister.email', level='WARNING') as logs:
            self.assertEqual(worker.poll(), ['PARTIAL_REFUSAL'])
        self.assertNotIn('private-', str(logs.output))
        self.assertEqual(worker.poll(), [])
        self.client.send_message.assert_called_once()

    def test_bounded_batch_and_failed_sender_do_not_prevent_next_alarm(self):
        sender = Mock(side_effect=[RuntimeError('private'), *(['SMTP_ACCEPTED'] * 50)])
        worker = self.worker(sender=sender)
        for _ in range(51): self.feed.add(alarm())
        with self.assertLogs('blister.email', level='WARNING'):
            results = worker.poll()
        self.assertEqual(len(results), 50)
        self.assertEqual(results[0], 'NOTIFICATION_ERROR')
        self.assertEqual(worker.poll(), ['SMTP_ACCEPTED'])
        self.assertEqual(worker.poll(), [])
        self.assertEqual(sender.call_count, 51)

    def test_db_failure_stops_only_worker_and_redacts_error(self):
        worker = AlarmWorker(configured(), Mock(side_effect=RuntimeError('private-db')))
        with self.assertLogs('blister.email', level='WARNING') as logs:
            self.assertEqual(worker.start(), 'UNAVAILABLE')
        self.assertNotIn('private-db', str(logs.output))
        with patch('notifications.worker.AlarmWorker') as factory:
            instance = factory.return_value
            instance.start.return_value = 'ENABLED'
            instance.poll.side_effect = RuntimeError('private-db')
            with self.assertLogs('blister.email', level='WARNING') as logs:
                self.assertEqual(run(configured()), 2)
            instance.close.assert_called_once()
            instance.poll.assert_called_once()
            self.assertNotIn('private-db', str(logs.output))

    def test_cli_check_and_single_test_no_db(self):
        with patch('notifications.worker.load_config', return_value=configured()), patch('sys.stdout', new_callable=io.StringIO) as out:
            self.assertEqual(main(['--check']), 0)
            self.smtp.assert_not_called()
            self.assertIn('ENABLED', out.getvalue())
            self.assertEqual(main(['--test']), 0)
        self.client.send_message.assert_called_once()
        self.assertIn('SIMULATION/TEST', self.client.send_message.call_args.args[0]['Subject'])

    def test_slow_and_failed_smtp_cannot_rollback_alarm_lifecycle(self):
        from core.models import Frame
        from database.repository import create_run, record_frame
        from database.service import list_alarms
        from database.alarms import acknowledge_alarm
        from test_product_lifecycle import ProductDB
        db = ProductDB()
        for module in ('database.repository', 'database.alarms', 'database.service'):
            patch(module + '.transaction', db.transaction).start()
        rid = create_run(flow_id='email-test')
        record_frame(Frame(run_id=rid, seq=0, timestamp=db.now,
                           machine=dict(position_x=0, speed=1000, counter=0, alarm=1,
                                        connected=True, running=True, servo_ready=None)))
        item = list_alarms(rid)['items'][0]
        entered, release = threading.Event(), threading.Event()
        def slow_send(*args, **kwargs):
            entered.set()
            if not release.wait(5): raise AssertionError('Test synchronization timeout')
            raise TimeoutError('private SMTP detail')
        self.client.send_message.side_effect = slow_send
        worker = self.worker()
        self.feed.add(item)
        outcome = []
        thread = threading.Thread(target=lambda: outcome.extend(worker.poll()))
        thread.start()
        try:
            self.assertTrue(entered.wait(2))
            self.assertEqual(list_alarms(rid)['items'][0]['state'], 'ACTIVE_UNACKNOWLEDGED')
            ack = acknowledge_alarm(item['alarm_instance_id'], 'authenticated-test-manager')
            self.assertEqual(ack['state'], 'ACTIVE_ACKNOWLEDGED')
            self.assertIsNone(ack['cleared_at'])
        finally:
            release.set()
            thread.join(3)
        self.assertFalse(thread.is_alive())
        self.assertEqual(outcome, ['TIMEOUT'])
        self.assertEqual(list_alarms(rid)['items'][0]['state'], 'ACTIVE_ACKNOWLEDGED')
        self.assertEqual(worker.poll(), [])


if __name__ == '__main__':
    unittest.main()
