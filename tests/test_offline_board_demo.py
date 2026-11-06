"""Small P2 adapter tests. All pixels/geometry below are synthetic, never physical evidence."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from vision.calibration import core as c
from vision.offline_board_demo import map_result


class OfflineBoardDemoTests(unittest.TestCase):
    def setUp(self):
        self.frame = np.zeros((960, 1280, 3), dtype=np.uint8)
        board = c.grid(15, 9, cell_width_mm=6, cell_height_mm=7)
        # REAL exercises artifact guards only; synthetic fixture is never written to disk.
        self.cal = c.fit_plane(board * 10 + [200, 200], board, (1280, 960),
                               "REAL", "SYNTHETIC_TEST_ONLY", "SYNTHETIC_TEST_ONLY", None)

    def result(self, bbox=(500., 400., 700., 600.)):
        array = np.array(bbox)
        box = SimpleNamespace(cls=[0], conf=[.8], xyxy=[SimpleNamespace(cpu=lambda: SimpleNamespace(numpy=lambda: array))])
        return SimpleNamespace(orig_img=self.frame.copy(), orig_shape=(960, 1280), names={0: "Blister"}, boxes=[box])

    def test_original_center_maps_without_second_scaling_or_network(self):
        with patch('socket.socket.connect', side_effect=AssertionError('No network')):
            d = map_result(self.frame, self.result(), self.cal, 'SYNTHETIC_TEST_ONLY')[0]
        np.testing.assert_allclose(d['center_px'], [600, 500])
        np.testing.assert_allclose(d['board_projection_mm'], [40, 30], atol=1e-5)
        self.assertEqual(d['projection_status'], 'PROVISIONAL')
        self.assertEqual(d['quality_status'], 'NOT_EVALUATED')
        self.assertTrue(d['center_in_calibration_roi'])
        self.assertTrue(d['bbox_fully_inside_calibration_roi'])
        self.assertTrue(d['bbox_in_image_bounds'])
        self.assertEqual(d['roi_decision'], 'PASS')
        self.assertEqual(d['image_clipping_status'], 'NO_BBOX_EDGE_CONTACT')
        self.assertIsNone(d['image_clipped'])  # No edge contact is not proof of an intact object.
        self.assertFalse(d['calibration_prediction']['calibration_valid'])
        self.assertFalse(d['calibration_prediction']['machine_ready'])

    def test_outside_roi_has_no_board_coordinates(self):
        d = map_result(self.frame, self.result((5, 5, 25, 25)), self.cal, 'SYNTHETIC_TEST_ONLY')[0]
        self.assertIsNone(d['board_projection_mm'])
        self.assertEqual(d['projection_status'], 'REJECTED')
        self.assertFalse(d['center_in_calibration_roi'])
        self.assertFalse(d['bbox_fully_inside_calibration_roi'])
        self.assertEqual(d['roi_decision'], 'REJECT')

    def test_center_inside_but_bbox_crosses_roi_retains_diagnostic_projection(self):
        # SIMULATED TEST CASE: ROI x=200..1040; bbox center x=250 is inside, left edge is outside.
        d = map_result(self.frame, self.result((100, 300, 400, 500)), self.cal, 'SYNTHETIC_TEST_ONLY')[0]
        self.assertTrue(d['center_in_calibration_roi'])
        self.assertFalse(d['bbox_fully_inside_calibration_roi'])
        self.assertEqual(d['roi_decision'], 'REJECT')
        self.assertIn('BBOX_EXTENDS_OUTSIDE_CALIBRATION_ROI', d['roi_reasons'])
        np.testing.assert_allclose(d['board_projection_mm'], [5, 20], atol=1e-5)
        self.assertFalse(d['calibration_prediction']['machine_ready'])

    def test_image_edge_possible_clipping_is_unknown_not_false_or_quality_ok(self):
        # SIMULATED TEST CASE: wide calibration ROI isolates the image-edge check.
        cal = dict(self.cal, roi_undistorted_px=[[0, 0], [1279, 0], [1279, 959], [0, 959]])
        for bbox in [(0, 300, 400, 500), (.5, 300, 400, 500), (900, 300, 1280, 500),
                     (300, 0, 500, 400), (300, 600, 500, 960)]:
            with self.subTest(bbox=bbox):
                d = map_result(self.frame, self.result(bbox), cal, 'SYNTHETIC_TEST_ONLY')[0]
                self.assertTrue(d['bbox_in_image_bounds'])
                self.assertEqual(d['image_clipping_status'], 'POSSIBLE_AT_IMAGE_EDGE')
                self.assertIsNone(d['image_clipped'])
                self.assertEqual(d['roi_decision'], 'REJECT')
                self.assertIn('POSSIBLE_IMAGE_CLIPPING', d['roi_reasons'])
                self.assertEqual(d['quality_status'], 'NOT_EVALUATED')

    def test_polygon_not_axis_aligned_roi_and_boundary(self):
        # SIMULATED TEST CASE: inside the ROI's bounding rectangle is not inside its polygon.
        cal = dict(self.cal, roi_undistorted_px=[[600, 200], [900, 500], [600, 800], [300, 500]])
        d = map_result(self.frame, self.result((350, 250, 850, 750)), cal, 'SYNTHETIC_TEST_ONLY')[0]
        self.assertTrue(d['center_in_calibration_roi'])
        self.assertFalse(d['bbox_fully_inside_calibration_roi'])
        self.assertEqual(d['roi_decision'], 'REJECT')
        # Four corners exactly on convex ROI edges are included by the existing core.inside convention.
        d = map_result(self.frame, self.result((450, 350, 750, 650)), cal, 'SYNTHETIC_TEST_ONLY')[0]
        self.assertTrue(d['bbox_fully_inside_calibration_roi'])
        self.assertEqual(d['roi_decision'], 'PASS')

    def test_invalid_out_of_image_bbox_fails_closed_in_existing_bridge(self):
        # SIMULATED TEST CASE: do not clip/repair invalid detector geometry in this module.
        for bbox in [(-1, 300, 400, 500), (900, 300, 1281, 500), (300, -1, 500, 400),
                     (300, 600, 500, 961), (300, 300, 300, 500), (float('nan'), 300, 500, 600)]:
            with self.subTest(bbox=bbox), self.assertRaisesRegex(ValueError, 'Invalid detection geometry'):
                map_result(self.frame, self.result(bbox), self.cal, 'SYNTHETIC_TEST_ONLY')

    def test_wrong_frame_setup_size_and_class_rejected(self):
        result = self.result(); result.orig_img[0, 0] = 255
        bad_class = self.result(); bad_class.names = {0: 'OK'}
        for frame, r, setup in [(self.frame, result, 'SYNTHETIC_TEST_ONLY'),
                                (self.frame, self.result(), 'other'),
                                (self.frame[::2, ::2], self.result(), 'SYNTHETIC_TEST_ONLY'),
                                (self.frame, bad_class, 'SYNTHETIC_TEST_ONLY')]:
            with self.subTest(setup=setup, shape=frame.shape), self.assertRaises(ValueError):
                map_result(frame, r, self.cal, setup)

    def test_no_detection_does_not_create_target(self):
        result = self.result(); result.boxes = []
        self.assertEqual(map_result(self.frame, result, self.cal, 'SYNTHETIC_TEST_ONLY'), [])

    def test_installed_yolo_letterbox_inverse_original_coordinates(self):
        from ultralytics.utils.ops import scale_boxes
        # 1280x960 -> square 640x640: gain .5 and vertical padding 80.
        # Also exercise rectangular 640x480 inference without padding.
        original = np.array([[200., 180., 1000., 780.]])
        for shape, padding in [((640, 640), 80), ((480, 640), 0)]:
            network = original * .5
            network[:, [1, 3]] += padding
            np.testing.assert_allclose(scale_boxes(shape, network, (960, 1280)), original)


if __name__ == '__main__':
    unittest.main()
