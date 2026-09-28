"""Focused normalized Vision contract tests; no database, network or hardware I/O."""
import unittest

from pydantic import ValidationError

from core.models import Inspection
from vision.interface import VisionInterface
from vision.simulator import CANONICAL_DEFECTS, SimulatedVision, simulate_sorting
from vision.vision_simulator import generate_vision_result


class VisionContractTests(unittest.TestCase):
    def test_interface_and_simulator_preserve_supplied_product_id(self):
        self.assertTrue(issubclass(SimulatedVision, VisionInterface))
        result = SimulatedVision(results=('OK',)).inspect('product-contract-1')
        self.assertEqual(result.product_id, 'product-contract-1')

    def test_ok_has_no_defect_and_simulation_source(self):
        result = SimulatedVision(results=('OK',)).inspect('product-ok')
        self.assertEqual((result.result, result.defect_type), ('OK', None))
        self.assertEqual(result.source, 'SIMULATION')
        self.assertEqual(result.sorted_to, 'UNKNOWN')

    def test_simulator_cycles_all_canonical_ng_defects(self):
        vision = SimulatedVision(results=('NG',))
        results = [vision.inspect(f'product-ng-{index}') for index in range(3)]
        self.assertEqual(tuple(item.defect_type for item in results), CANONICAL_DEFECTS)
        self.assertTrue(all(item.result == 'NG' for item in results))
        self.assertTrue(all(item.source == 'SIMULATION' for item in results))

    def test_misaligned_and_prose_defects_are_not_active_classes(self):
        for defect in ('MISALIGNED', 'Missing tablet'):
            with self.subTest(defect=defect), self.assertRaises(ValidationError):
                Inspection(product_id='invalid-defect', source='SIMULATION', result='NG',
                           defect_type=defect, inspection_time=0)

    def test_result_and_defect_consistency(self):
        with self.assertRaises(ValidationError):
            Inspection(product_id='ok-with-defect', result='OK', defect_type='MISSING', inspection_time=0)
        with self.assertRaises(ValidationError):
            Inspection(product_id='ng-without-defect', result='NG', inspection_time=0)
        for result in ('ERROR', 'TIMEOUT'):
            with self.subTest(result=result):
                item = Inspection(product_id=f'product-{result.lower()}', result=result, inspection_time=0)
                self.assertEqual((item.result, item.defect_type, item.sorted_to), (result, None, 'UNKNOWN'))

    def test_real_metadata_does_not_inherit_simulation_defaults(self):
        result = Inspection(product_id='real-result', source='REAL', result='OK', inspection_time=1)
        self.assertIsNone(result.camera_id)
        self.assertIsNone(result.model_version)

    def test_vision_result_is_not_sort_acknowledgement(self):
        inspected = SimulatedVision(results=('NG',)).inspect('product-sort')
        self.assertEqual(inspected.sorted_to, 'UNKNOWN')
        acknowledged = simulate_sorting(inspected)
        self.assertEqual(acknowledged.sorted_to, 'NG')
        self.assertEqual(inspected.sorted_to, 'UNKNOWN')
        with self.assertRaisesRegex(ValueError, 'SIMULATION'):
            simulate_sorting(Inspection(product_id='real-sort', source='REAL', result='OK', inspection_time=1))

    def test_legacy_simulator_emits_only_canonical_defect_codes(self):
        for _ in range(100):
            result = generate_vision_result('legacy-product')
            if result['result'] == 'OK':
                self.assertIsNone(result['defect_type'])
            else:
                self.assertIn(result['defect_type'], CANONICAL_DEFECTS)


if __name__ == '__main__':
    unittest.main()
