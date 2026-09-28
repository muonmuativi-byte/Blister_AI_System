"""Focused PLC source-selection and REAL-mode guard tests; no DB or hardware I/O."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from gateway.main import run
from gateway.plc.factory import (
    PLCConfigurationError,
    PLCSource,
    configured_plc_source,
    create_plc,
)
from gateway.plc.fake_plc import FakePLC


class PLCRuntimeSelectionTests(unittest.TestCase):
    def test_absent_configuration_defaults_to_simulation(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIs(configured_plc_source(), PLCSource.SIMULATION)

    def test_explicit_simulation_creates_fake_plc(self):
        with patch.dict(os.environ, {'BLISTER_PLC_SOURCE':'SIMULATION'}, clear=True):
            source = configured_plc_source()
        with patch('gateway.plc.factory.FakePLC', wraps=FakePLC) as constructor:
            adapter = create_plc(source)
        self.assertIsInstance(adapter, FakePLC)
        constructor.assert_called_once_with()

    def test_invalid_present_values_fail_without_fake_fallback(self):
        for value in ('TEST','LIVE','MITSUBISHI_REAL','banana','','simulation'):
            with self.subTest(value=value), \
                 patch.dict(os.environ, {'BLISTER_PLC_SOURCE':value}, clear=True), \
                 patch('gateway.plc.factory.FakePLC') as constructor:
                with self.assertRaisesRegex(PLCConfigurationError, 'expected SIMULATION or REAL'):
                    create_plc(configured_plc_source())
                constructor.assert_not_called()

    def test_real_source_fails_actionably_without_fake_adapter(self):
        with patch('gateway.plc.factory.FakePLC') as constructor:
            with self.assertRaisesRegex(
                    PLCConfigurationError,
                    'REAL PLC mode was requested.*real PLC adapter is not implemented'):
                create_plc(PLCSource.REAL)
        constructor.assert_not_called()

    def test_real_gateway_fails_before_collection_or_frame_creation(self):
        with patch.dict(os.environ, {'BLISTER_PLC_SOURCE':'REAL'}, clear=True), \
             patch('gateway.main.create_run') as create_run, \
             patch('gateway.main.build_frame') as build_frame, \
             patch('gateway.plc.factory.FakePLC') as fake:
            with self.assertRaises(PLCConfigurationError):
                run(count=1, interval=0)
        create_run.assert_not_called()
        build_frame.assert_not_called()
        fake.assert_not_called()

    def test_factory_preserves_unavailable_health_contract(self):
        plc = create_plc(PLCSource.SIMULATION)
        for _ in range(18):
            plc.read_data()
        last_success = plc.get_health().last_success_at
        disconnected = plc.read_data()
        self.assertEqual(plc.get_health().state, 'DISCONNECTED')
        self.assertEqual(plc.get_health().last_success_at, last_success)
        self.assertFalse(disconnected['connected'])
        for field in ('position_x','speed','counter','alarm','running','servo_ready'):
            self.assertIsNone(disconnected[field])
        self.assertIsNone(plc.read_product_event())

    def test_gateway_uses_factory_and_keeps_vision_selection_independent(self):
        source = Path('gateway/main.py').read_text(encoding='utf-8')
        factory = Path('gateway/plc/factory.py').read_text(encoding='utf-8')
        vision_factory = Path('vision/factory.py').read_text(encoding='utf-8')
        self.assertNotIn('from gateway.plc.fake_plc import FakePLC', source)
        self.assertIn('create_plc(plc_source)', source)
        self.assertIn('source=plc_source.value', source)
        self.assertIn('create_vision(vision_source)', source)
        self.assertNotIn('BLISTER_VISION_SOURCE', factory)
        self.assertNotIn('BLISTER_PLC_SOURCE', vision_factory)


if __name__ == '__main__':
    unittest.main()
