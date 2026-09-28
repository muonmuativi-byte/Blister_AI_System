"""Focused Vision source-selection and REAL-mode guard tests; no DB or hardware I/O."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from gateway.main import run
from gateway.plc.factory import PLCSource, configured_plc_source
from vision.factory import (
    VisionConfigurationError,
    VisionSource,
    configured_vision_source,
    create_vision,
)
from vision.simulator import CANONICAL_DEFECTS, SimulatedVision


class VisionRuntimeSelectionTests(unittest.TestCase):
    def test_absent_configuration_defaults_to_simulation(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIs(configured_vision_source(), VisionSource.SIMULATION)

    def test_explicit_simulation_creates_normalized_simulator(self):
        with patch.dict(os.environ, {'BLISTER_VISION_SOURCE':'SIMULATION'}, clear=True):
            source = configured_vision_source()
        with patch('vision.factory.SimulatedVision', wraps=SimulatedVision) as constructor:
            adapter = create_vision(source)
        self.assertIsInstance(adapter, SimulatedVision)
        constructor.assert_called_once_with()
        inspection = adapter.inspect('vision-runtime-product')
        self.assertEqual(inspection.source, 'SIMULATION')
        self.assertEqual(inspection.sorted_to, 'UNKNOWN')

    def test_invalid_present_values_fail_without_simulator_fallback(self):
        for value in ('TEST','LIVE','VISIONPRO','banana','','simulation'):
            with self.subTest(value=value), \
                 patch.dict(os.environ, {'BLISTER_VISION_SOURCE':value}, clear=True), \
                 patch('vision.factory.SimulatedVision') as constructor:
                with self.assertRaisesRegex(VisionConfigurationError, 'expected SIMULATION or REAL'):
                    create_vision(configured_vision_source())
                constructor.assert_not_called()

    def test_real_source_fails_actionably_without_simulator(self):
        with patch('vision.factory.SimulatedVision') as constructor:
            with self.assertRaisesRegex(
                    VisionConfigurationError,
                    'REAL Vision source was requested.*REAL Vision adapter is not implemented'):
                create_vision(VisionSource.REAL)
        constructor.assert_not_called()

    def test_real_gateway_fails_before_run_inspection_or_persistence(self):
        environment = {'BLISTER_PLC_SOURCE':'SIMULATION', 'BLISTER_VISION_SOURCE':'REAL'}
        with patch.dict(os.environ, environment, clear=True), \
             patch('gateway.main.create_run') as create_run, \
             patch('gateway.main.build_frame') as build_frame, \
             patch('gateway.main.process_frame') as process_frame, \
             patch('gateway.main.record_inspection') as record_inspection, \
             patch('vision.factory.SimulatedVision') as simulator:
            with self.assertRaises(VisionConfigurationError):
                run(count=1, interval=0)
        create_run.assert_not_called()
        build_frame.assert_not_called()
        process_frame.assert_not_called()
        record_inspection.assert_not_called()
        simulator.assert_not_called()

    def test_plc_and_vision_sources_are_independent(self):
        with patch.dict(os.environ, {
                'BLISTER_PLC_SOURCE':'REAL',
                'BLISTER_VISION_SOURCE':'SIMULATION',
        }, clear=True):
            self.assertIs(configured_plc_source(), PLCSource.REAL)
            self.assertIs(configured_vision_source(), VisionSource.SIMULATION)
            self.assertIsInstance(create_vision(configured_vision_source()), SimulatedVision)
        with patch.dict(os.environ, {
                'BLISTER_PLC_SOURCE':'SIMULATION',
                'BLISTER_VISION_SOURCE':'REAL',
        }, clear=True):
            self.assertIs(configured_plc_source(), PLCSource.SIMULATION)
            self.assertIs(configured_vision_source(), VisionSource.REAL)

    def test_v1a_contract_and_gateway_factory_boundary_remain_active(self):
        vision = create_vision(VisionSource.SIMULATION)
        results = [vision.inspect(f'canonical-{index}') for index in range(12)]
        self.assertEqual({item.defect_type for item in results if item.result == 'NG'},
                         set(CANONICAL_DEFECTS))
        source = Path('gateway/main.py').read_text(encoding='utf-8')
        self.assertNotIn('from vision.simulator import SimulatedVision', source)
        self.assertIn('configured_vision_source()', source)
        self.assertIn('create_vision(vision_source)', source)


if __name__ == '__main__':
    unittest.main()
