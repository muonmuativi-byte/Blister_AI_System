"""Offline regressions. Never connect to PostgreSQL, PLC or Ollama."""
import ast
import asyncio
import copy
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import requests
from psycopg2 import OperationalError
from ai_agent.agent import ask_ai
from ai_agent.analytics_client import get_system_data
from ai_agent.context_builder import build_context
from database.service import empty_snapshot
from ai_agent.http_client import AIServiceError
from ai_agent.rule_engine import analyze_rules
from backend.main import ai_service_error_handler
from core.product_manager import ProductManager
from gateway.alarm_manager import check_alarm
from vision.vision_simulator import generate_vision_result
from vision.vision_trigger import inspect_product
from vision.vision_logger import save_vision_result
from vision.vision_batch_generator import generate_batch

DATA = {
    "machine_status": {"average_speed": 900, "samples": 10, "alarm_count": 0},
    "vision_status": {"total_checked": 10, "OK": 9, "NG": 1, "defects": {"Missing tablet": 1}},
}


class RegressionTests(unittest.TestCase):
    def setUp(self):
        # Any unexpected network or database use is a test failure.
        self.http = patch("requests.request", side_effect=AssertionError("Unexpected HTTP")).start()
        patch("psycopg2.connect", side_effect=AssertionError("Unexpected DB connection")).start()
        self.addCleanup(patch.stopall)

    def response(self, payload):
        response = Mock()
        response.json.return_value = payload
        return response

    def test_python_syntax(self):
        for folder in ("ai_agent", "backend", "core", "gateway", "vision"):
            for path in Path(folder).rglob("*.py"):
                ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))

    def test_gateway_critical_reaches_rules(self):
        alarm = check_alarm({"speed": 900, "alarm": 1})[0]
        result = analyze_rules({**DATA, "assessment_level": "CRITICAL",
            "current_machine": {"status": "FRESH", "alarm_assessment": {"status": "ASSESSED", "alarms": [alarm]}}})
        self.assertEqual(result["level"], "CRITICAL")
        self.assertTrue(any("CRITICAL" in s for s in result["warnings"]))

    def test_legacy_high_is_preserved_as_history_not_current_alarm(self):
        data = empty_snapshot()
        data['alarm_history'] = [{'severity': 'HIGH'}]
        with patch('ai_agent.context_builder.snapshot', return_value=data):
            context = build_context()
        self.assertEqual(context['alarm_history'], [{'severity': 'HIGH'}])
        self.assertEqual(analyze_rules(context)['level'], 'UNKNOWN')
        self.assertIsNone(context['current_machine']['alarm_assessment']['alarms'])

    def test_unknown_severity_is_not_healthy(self):
        data = empty_snapshot()
        data['alarm_history'] = [{'severity': 'unexpected'}]
        result = analyze_rules(data)
        self.assertEqual(result['level'], 'UNKNOWN')
        self.assertTrue(any('không mới' in s for s in result['warnings']))

    def test_offline_alarm_propagates_error(self):
        failure = OperationalError('offline')
        with patch('ai_agent.context_builder.snapshot', side_effect=failure):
            with self.assertRaises(OperationalError) as error:
                build_context()
        self.assertIs(error.exception, failure)
        self.http.assert_not_called()

    def test_alarm_empty_is_distinct(self):
        with patch('ai_agent.context_builder.snapshot', return_value=empty_snapshot()):
            context = build_context()
        self.assertEqual(context['alarm_history'], [])
        self.assertEqual(context['assessment_level'], 'UNKNOWN')
        self.assertIsNone(context['current_machine']['alarm_assessment']['alarms'])
        self.http.assert_not_called()

    def test_invalid_analytics_is_controlled_error(self):
        self.http.side_effect = None
        for data in ({"error": "unavailable"}, {**DATA, "vision_status": {}}):
            self.http.return_value = self.response(data)
            with self.assertRaises(AIServiceError):
                get_system_data()

    def test_inconsistent_totals_rejected(self):
        data = copy.deepcopy(DATA)
        data["vision_status"]["total_checked"] = 1
        self.http.side_effect = None
        self.http.return_value = self.response(data)
        with self.assertRaises(AIServiceError):
            get_system_data()

    def test_context_marks_history(self):
        data = empty_snapshot()
        data.update(machine_status=DATA['machine_status'],
                    run={'id': 'selected-run', 'source': 'SIMULATION'},
                    alarm_history=[{'event': 'CLEARED'}])
        with patch('ai_agent.context_builder.snapshot', return_value=data) as read:
            context = build_context('selected-run')
        read.assert_called_once_with('selected-run')
        self.assertIs(context, data)
        self.assertEqual(context['alarm_history'], [{'event': 'CLEARED'}])
        self.assertEqual(context['machine_status']['average_speed'], 900)
        self.assertIsNone(context['current_machine']['sample'])
        self.http.assert_not_called()

    def test_http_status_json_and_timeout_failures(self):
        for exc in (requests.HTTPError(), requests.Timeout(), ValueError()):
            with self.subTest(error=type(exc).__name__):
                self.http.side_effect = None
                response = self.response(None)
                if isinstance(exc, ValueError):
                    response.json.side_effect = exc
                else:
                    response.raise_for_status.side_effect = exc
                self.http.return_value = response
                with self.assertRaises(AIServiceError):
                    get_system_data()

    def test_ollama_timeout_and_response(self):
        with patch("ai_agent.agent.build_context", return_value={**DATA, "latest_alarm": {"status": "NO_ALARM"}}):
            self.http.side_effect = requests.Timeout()
            with self.assertRaises(AIServiceError) as error:
                ask_ai("Tình hình?")
            self.assertEqual(error.exception.status_code, 504)
            self.assertEqual(self.http.call_args.kwargs["timeout"], (3, 90))
            self.http.side_effect = None
            self.http.return_value = self.response({"response": "Thông tin lịch sử"})
            self.assertEqual(ask_ai("Tình hình?"), "Thông tin lịch sử")
            self.http.return_value = self.response({"error": "model missing"})
            with self.assertRaises(AIServiceError):
                ask_ai("Tình hình?")

    def test_empty_question_does_not_request_data(self):
        with self.assertRaises(AIServiceError):
            ask_ai("  ")
        self.http.assert_not_called()

    def test_error_handler_status(self):
        response = asyncio.run(ai_service_error_handler(None, AIServiceError("TEST", "Unavailable", 504)))
        self.assertEqual(response.status_code, 504)
        self.assertIn(b'"code":"TEST"', response.body)

    def test_ids_and_inspection_preserve_product(self):
        ids = {ProductManager().generate_product_id() for _ in range(100)}
        self.assertEqual(len(ids), 100)
        self.assertTrue(all(len(value) <= 50 for value in ids))
        with self.assertRaises(TypeError):
            generate_vision_result()
        self.assertEqual(generate_vision_result("existing-vial")["product_id"], "existing-vial")
        with patch("vision.vision_trigger.save_vision_result") as save:
            result = inspect_product("existing-vial")
            self.assertEqual(result["product_id"], "existing-vial")
            save.assert_called_once_with(result)

    def test_batch_has_unique_ids_without_db(self):
        with patch("vision.vision_batch_generator.save_vision_result") as save, patch("vision.vision_batch_generator.time.sleep"), patch("builtins.print"):
            product_ids = [ProductManager().generate_product_id() for _ in range(3)]
            generate_batch(product_ids)
            saved_ids = [call.args[0]["product_id"] for call in save.call_args_list]
            self.assertEqual(saved_ids, product_ids)

    def test_invalid_vision_rejected_before_connection(self):
        with self.assertRaises(ValueError):
            save_vision_result({"result": "OK"})
        with self.assertRaises(ValueError):
            generate_vision_result(" ")


if __name__ == "__main__":
    unittest.main()
