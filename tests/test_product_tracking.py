"""Focused pure-domain product tracking tests; no DB, network or hardware I/O."""
import unittest

from pydantic import ValidationError

from core.models import Inspection
from core.product_tracking import ProductTracking
from vision.simulator import simulate_sorting


class ProductTrackingTests(unittest.TestCase):
    def test_new_product_starts_created_then_inspection_pending_is_idempotent(self):
        created = ProductTracking(product_id='BL-created')
        self.assertEqual(created.state, 'CREATED')
        self.assertIsNone(created.inspection)
        pending = created.begin_inspection()
        self.assertEqual(pending.state, 'INSPECTION_PENDING')
        self.assertIs(pending.begin_inspection(), pending)
        self.assertEqual((created.product_id, pending.product_id), ('BL-created', 'BL-created'))

    def test_completion_requires_pending_state_and_matching_product(self):
        created = ProductTracking(product_id='BL-match')
        result = Inspection(product_id='BL-match', result='OK')
        with self.assertRaisesRegex(ValueError, 'INSPECTION_PENDING'):
            created.complete_inspection(result)
        pending = created.begin_inspection()
        with self.assertRaisesRegex(ValueError, 'preserve Product ID'):
            pending.complete_inspection(Inspection(product_id='BL-other', result='OK'))

    def test_ok_and_ng_follow_distinct_process_paths(self):
        ok = ProductTracking(product_id='BL-ok').begin_inspection().complete_inspection(
            Inspection(product_id='BL-ok', result='OK'))
        ng = ProductTracking(product_id='BL-ng').begin_inspection().complete_inspection(
            Inspection(product_id='BL-ng', result='NG', defect_type='MISSING'))
        self.assertEqual(ok.state, 'NO_ACTION_REQUIRED')
        self.assertEqual(ng.state, 'ACTION_PENDING')
        self.assertEqual((ok.inspection.result, ng.inspection.result), ('OK', 'NG'))
        self.assertEqual((ok.inspection.sorted_to, ng.inspection.sorted_to), ('UNKNOWN', 'UNKNOWN'))

    def test_routing_intent_is_separate_and_idempotent_for_every_result(self):
        cases = (
            ('OK', None, 'NO_ACTION_REQUIRED', 'PASS_THROUGH'),
            ('NG', 'MISSING', 'ACTION_PENDING', 'BIN_1'),
            ('NG', 'BROKEN', 'ACTION_PENDING', 'BIN_2'),
            ('NG', 'WRONG_MODEL', 'ACTION_PENDING', 'BIN_3'),
            ('ERROR', None, 'EXCEPTION', 'UNRESOLVED'),
            ('TIMEOUT', None, 'EXCEPTION', 'UNRESOLVED'),
        )
        for index, (result, defect, state, intent) in enumerate(cases):
            with self.subTest(result=result, defect=defect):
                product_id = f'BL-route-{index}'
                completed = ProductTracking(product_id=product_id).begin_inspection().complete_inspection(
                    Inspection(product_id=product_id, result=result, defect_type=defect))
                self.assertEqual(completed.state, state)
                self.assertIsNone(completed.routing_intent)
                routed = completed.assign_routing_intent()
                self.assertEqual((routed.product_id, routed.state, routed.routing_intent),
                                 (product_id, state, intent))
                self.assertEqual(routed.inspection.sorted_to, 'UNKNOWN')
                self.assertIs(routed.assign_routing_intent(), routed)

    def test_all_ng_defects_remain_classification_not_state_names(self):
        states = []
        for defect in ('MISSING', 'BROKEN', 'WRONG_MODEL'):
            product_id = 'BL-' + defect.lower()
            tracked = ProductTracking(product_id=product_id).begin_inspection().complete_inspection(
                Inspection(product_id=product_id, result='NG', defect_type=defect))
            states.append(tracked.state)
            self.assertEqual(tracked.inspection.defect_type, defect)
            self.assertNotEqual(tracked.state, defect)
        self.assertEqual(states, ['ACTION_PENDING'] * 3)

    def test_error_and_timeout_are_exception_paths_not_ng(self):
        for result in ('ERROR', 'TIMEOUT'):
            with self.subTest(result=result):
                product_id = 'BL-' + result.lower()
                tracked = ProductTracking(product_id=product_id).begin_inspection().complete_inspection(
                    Inspection(product_id=product_id, result=result))
                self.assertEqual(tracked.state, 'EXCEPTION')
                self.assertEqual(tracked.inspection.result, result)
                self.assertIsNone(tracked.inspection.defect_type)
                self.assertEqual(tracked.inspection.sorted_to, 'UNKNOWN')

    def test_vision_result_and_simulated_ack_do_not_claim_physical_completion(self):
        raw = Inspection(product_id='BL-sort', source='SIMULATION', result='NG',
                         defect_type='BROKEN')
        acknowledged = simulate_sorting(raw)
        self.assertEqual(acknowledged.sorted_to, 'NG')
        pending = ProductTracking(product_id='BL-sort').begin_inspection()
        with self.assertRaisesRegex(ValueError, 'physical sort acknowledgement'):
            pending.complete_inspection(acknowledged)
        tracked = pending.complete_inspection(raw)
        self.assertEqual(tracked.state, 'ACTION_PENDING')
        self.assertFalse(hasattr(tracked, 'target_bin'))

    def test_same_completion_is_idempotent_conflict_and_backward_move_are_rejected(self):
        pending = ProductTracking(product_id='BL-retry').begin_inspection()
        result = Inspection(product_id='BL-retry', result='OK')
        completed = pending.complete_inspection(result)
        self.assertIs(completed.complete_inspection(result), completed)
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            completed.complete_inspection(Inspection(product_id='BL-retry', result='ERROR'))
        with self.assertRaisesRegex(ValueError, 'cannot begin'):
            completed.begin_inspection()

    def test_direct_invalid_states_rejected_and_products_are_independent(self):
        with self.assertRaises(ValidationError):
            ProductTracking(product_id='BL-invalid', state='NO_ACTION_REQUIRED')
        with self.assertRaises(ValidationError):
            ProductTracking(product_id='BL-invalid', state='ACTION_PENDING',
                            inspection=Inspection(product_id='BL-invalid', result='OK'))
        with self.assertRaisesRegex(ValidationError, 'Routing intent conflicts'):
            ProductTracking(product_id='BL-invalid', state='NO_ACTION_REQUIRED',
                            inspection=Inspection(product_id='BL-invalid', result='OK'),
                            routing_intent='BIN_1')
        with self.assertRaisesRegex(ValueError, 'completed Inspection'):
            ProductTracking(product_id='BL-pending').assign_routing_intent()
        first = ProductTracking(product_id='BL-first').begin_inspection()
        second = ProductTracking(product_id='BL-second')
        self.assertEqual((first.state, second.state), ('INSPECTION_PENDING', 'CREATED'))
        self.assertEqual((first.product_id, second.product_id), ('BL-first', 'BL-second'))


if __name__ == '__main__':
    unittest.main()
