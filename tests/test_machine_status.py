import json
import asyncio
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

from psycopg2 import OperationalError
from backend.machine_status import build_machine_status, get_machine_status
from backend.main import machine_status, db_error_handler
from core.alarms import check_alarm
from ai_agent.agent import ask_ai
from ai_agent.rule_engine import analyze_rules


def sample(*, age=1, speed=1000, alarm=0, timestamp=None):
    return (7, timestamp or datetime(2026, 9, 7, tzinfo=timezone.utc), 10, speed, 5, alarm, age)


class MachineStatusTests(unittest.TestCase):
    def test_fresh_sample_not_average_or_confirmed_connection(self):
        data = build_machine_status(sample(speed=1450))
        self.assertEqual(data['sample']['speed'], 1450)
        self.assertEqual(data['status'], 'FRESH')
        self.assertEqual(data['source'], 'UNKNOWN')
        self.assertIsNone(data['running'])
        self.assertEqual(data['alarm_assessment']['alarms'][0]['alarm_code'], 'HIGH_SPEED')

    def test_stale_alarm_not_presented_as_current(self):
        data = build_machine_status(sample(age=6, alarm=1))
        self.assertEqual(data['status'], 'STALE')
        self.assertIsNone(data['alarm_assessment']['alarms'])
        self.assertEqual(data['sample']['alarm'], 1)  # Evidence retained as old data.

    def test_boundary_and_decimal_age(self):
        self.assertEqual(build_machine_status(sample(age=Decimal('5.0')))['status'], 'FRESH')
        self.assertEqual(build_machine_status(sample(age=Decimal('5.001')))['status'], 'STALE')

    def test_empty_is_not_zero_speed(self):
        data = build_machine_status(None)
        self.assertEqual(data['status'], 'NO_DATA')
        self.assertIsNone(data['sample'])

    def test_bad_timestamp_is_not_fresh(self):
        for age in (-1, None, float('nan')):
            with self.subTest(age=age):
                self.assertEqual(build_machine_status(sample(age=age))['status'], 'INVALID_TIMESTAMP')
        row = list(sample()); row[1] = None
        self.assertEqual(build_machine_status(row)['status'], 'INVALID_TIMESTAMP')

    def test_bad_values_fail_closed(self):
        for row in (sample(speed=None), sample(speed=float('nan')), sample(alarm=9)):
            self.assertEqual(build_machine_status(row)['status'], 'INVALID_DATA')

    def test_stop_and_unknown_run_do_not_emit_low_speed(self):
        for running in (None, False):
            self.assertEqual(check_alarm({'speed': 0, 'alarm': 0, 'running': running}), [])
        self.assertEqual(check_alarm({'speed': 0, 'alarm': 0, 'running': True})[0]['alarm_code'], 'LOW_SPEED')

    def test_read_query_explicit_and_closes_connection(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = sample()
        with patch('backend.machine_status.get_connection', return_value=connection):
            self.assertEqual(get_machine_status()['status'], 'FRESH')
        sql = cursor.execute.call_args.args[0]
        self.assertNotIn('SELECT *', sql)
        self.assertIn('CURRENT_TIMESTAMP', sql)
        connection.close.assert_called_once()

    def test_query_failure_closes_and_endpoint_returns_503(self):
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value.execute.side_effect = OperationalError()
        with patch('database.connection.get_connection', return_value=connection):
            with self.assertRaises(OperationalError) as error:
                machine_status()
        response = asyncio.run(db_error_handler(None, error.exception))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(json.loads(response.body)['error']['code'], 'DATABASE_UNAVAILABLE')
        connection.close.assert_called_once()

    def test_ai_rejects_malformed_fresh_status(self):
        context = {'vision_status': {'total_checked': 0, 'OK': 0, 'NG': 0},
                   'current_machine': {'status': 'FRESH'}}
        # Local malformed data must fail before inference; no HTTP parser remains.
        with patch('requests.request', side_effect=AssertionError('Unexpected HTTP')) as http:
            with self.assertRaises(KeyError):
                ask_ai('Check status', context=context)
        http.assert_not_called()

    def test_ai_marks_stale_and_fresh_alarms_separately(self):
        context = {'vision_status': {'total_checked': 1, 'OK': 1, 'NG': 0, 'defects': {}},
                   'latest_alarm': {'status': 'NO_ALARM'}, 'current_machine': build_machine_status(sample(age=9))}
        self.assertTrue(any('không mới' in w for w in analyze_rules(context)['warnings']))
        context['current_machine'] = build_machine_status(sample(alarm=1))
        self.assertIn('Cảnh báo đang lưu: PLC_ALARM (CRITICAL)', analyze_rules(context)['warnings'])


if __name__ == '__main__':
    unittest.main()
