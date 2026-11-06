"""SIMULATED presentation cases; no camera/model/physical quality evidence."""
import copy
import tkinter as tk
import unittest

import numpy as np

from vision.standalone import VisionApp
from vision.tracking_offline import CLASS_COLORS, ROI_COLOR, bgr_color, draw_pockets, render_overlay


def track(tid="T00001", ok=7, empty=0, wrong=3):
    return dict(track_id=tid, state="CONFIRMED", class_name="blister_full",
                center_px=[640, 480], board_projection_mm=None, roi_decision="REJECT",
                pocket_counts=dict(pocket_empty=empty, pocket_ok=ok, pocket_wrong=wrong))


class PocketPanelTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = VisionApp(self.root)
        self.snap = dict(active_tracks=[track()], pockets=[], detections=[
            dict(track_id="T00001", detection=dict(confidence=.875))],
            pocket_ownership_counts=dict(ASSIGNED=10, UNASSIGNED=2, AMBIGUOUS=3),
            unlinked_pockets=5)

    def tearDown(self):
        for callback in self.root.tk.call("after", "info"):
            self.root.after_cancel(callback)
        self.root.destroy()

    def show(self):
        self.app.last_packet = (np.zeros((960, 1280, 3), np.uint8), self.snap)
        self.app.update_pocket_panel()

    def test_explicit_0_7_3_mapping_and_quality_not_product_ok(self):
        self.show()
        self.assertEqual(self.app.pocket_labels["pocket_ok"].cget("text"), "Pocket OK (pocket_ok): 7")
        self.assertEqual(self.app.pocket_labels["pocket_empty"].cget("text"), "Pocket Empty (pocket_empty): 0")
        self.assertEqual(self.app.pocket_labels["pocket_wrong"].cget("text"), "Pocket Wrong (pocket_wrong): 3")
        self.assertIn("OK: 7 | EMPTY: 0 | WRONG: 3", self.app.pocket_summary.get())
        self.assertIn("Total linked pockets (selected): 10", self.app.pocket_text.cget("text"))
        self.assertIn("Quality status: NOT_EVALUATED", self.app.pocket_text.cget("text"))
        self.assertIn("conf 0.875", self.app.details.cget("text"))
        self.assertIn("BOARD unavailable", self.app.details.cget("text"))

    def test_multiple_tracks_selection_never_pools_or_assigns_unowned(self):
        self.snap["active_tracks"].append(track("T00002", ok=1, empty=2, wrong=0))
        self.show()
        for t in self.snap["active_tracks"]:
            self.app.table.insert("", "end", iid=t["track_id"])
        self.app.table.selection_set("T00002")
        self.app.select_track()
        self.assertIn("T00002", self.app.pocket_summary.get())
        self.assertIn("OK: 1 | EMPTY: 2 | WRONG: 0", self.app.pocket_summary.get())
        self.assertIn("(selected): 3", self.app.pocket_text.cget("text"))
        self.assertIn("Frame-wide Unassigned: 2 | Ambiguous: 3", self.app.pocket_text.cget("text"))

    def test_lost_and_removed_tracks_clear_counts_even_if_stale_payload(self):
        self.show()
        self.snap["active_tracks"][0]["state"] = "LOST"
        self.show()
        self.assertTrue(self.app.pocket_labels["pocket_ok"].cget("text").endswith("—"))
        self.assertIn("No current observation", self.app.details.cget("text"))
        self.snap["active_tracks"] = []
        self.show()
        self.assertIsNone(self.app.selected_track_id)
        self.assertNotIn("OK: 7", self.app.pocket_summary.get())

    def test_zero_is_observed_but_v0_and_no_frame_are_not_zero(self):
        self.snap["active_tracks"] = [track(ok=0, empty=0, wrong=0)]
        self.show()
        self.assertIn("OK: 0 | EMPTY: 0 | WRONG: 0", self.app.pocket_summary.get())
        del self.snap["active_tracks"][0]["pocket_counts"]
        del self.snap["pockets"]
        self.show()
        self.assertIn("N/A (V0)", self.app.pocket_summary.get())
        self.app.clear_observations()
        self.assertEqual(self.app.pocket_text.cget("text"), "")
        self.assertTrue(self.app.pocket_labels["pocket_ok"].cget("text").endswith("—"))

    def test_views_do_not_reset_selection_model_or_snapshot(self):
        self.show()
        original = copy.deepcopy(self.snap)
        status = self.app.session.status()
        self.app.toggle_view()
        self.app.toggle_view()
        self.assertEqual(self.app.selected_track_id, "T00001")
        self.assertEqual(self.app.session.status(), status)
        self.assertEqual(self.snap, original)
        for name, widget in self.app.pocket_labels.items():
            self.assertEqual(str(widget.cget("foreground")), CLASS_COLORS[name])

    def test_sparse_ownership_counter_means_zero_but_missing_evidence_does_not(self):
        self.snap["pocket_ownership_counts"] = {"ASSIGNED": 10}
        self.show()
        self.assertIn("Unassigned: 0 | Ambiguous: 0", self.app.pocket_text.cget("text"))
        del self.snap["pocket_ownership_counts"]
        self.show()
        self.assertIn("Unassigned: — | Ambiguous: —", self.app.pocket_text.cget("text"))

    def test_selection_survives_next_frame_and_expiry_drops_old_counts(self):
        self.snap["active_tracks"].append(track("T00002", ok=1, empty=2, wrong=0))
        self.snap.update(capture_fps=30., inference_fps=10., inference_ms=100.,
                         totals=dict(frames=1, new_tracks=2, lost_events=0, expired_tracks=0),
                         frame_id="SIMULATED-1", timestamp_s=1., source="REPLAY REAL", setup_id="MOCK")
        image = np.zeros((960, 1280, 3), np.uint8)
        self.app.session._packet = (image, self.snap)
        self.app.poll()
        self.app.table.selection_set("T00002")
        self.app.select_track()
        self.snap["active_tracks"][1]["pocket_counts"]["pocket_ok"] = 4
        self.app.session._packet = (image, self.snap)
        self.app.poll()
        self.assertEqual(self.app.table.selection(), ("T00002",))
        self.assertIn("OK: 4 | EMPTY: 2 | WRONG: 0", self.app.pocket_summary.get())
        self.snap["active_tracks"] = []
        self.app.session._packet = (image, self.snap)
        self.app.poll()
        self.assertFalse(self.app.table.get_children())
        self.assertNotIn("OK: 4", self.app.pocket_summary.get())


class PocketOverlayTests(unittest.TestCase):
    def test_parent_class_colors_and_distinct_thin_roi(self):
        frame = np.full((960, 1280, 3), 200, np.uint8)
        cal = dict(reference_pixels=[[100, 100], [1100, 100], [1100, 900], [100, 900]])
        for name in ("blister_full", "blister_partial"):
            detection = dict(class_name=name, confidence=.9, roi_decision="REJECT",
                             bbox_xyxy_px=[200, 300, 600, 700], center_px=[400, 500])
            snap = dict(active_tracks=[], detections=[dict(detection=detection, track_id=None, reason="TEST")],
                        expired_tracks=[], time_source="SIMULATED_TIME", frame_id="TEST",
                        timestamp_s=1., confirmed_tracks_total=0)
            image = render_overlay(frame, cal, snap, "SIMULATED")
            np.testing.assert_array_equal(image[600, 200], bgr_color(CLASS_COLORS[name]))
            np.testing.assert_array_equal(image[600, 100], bgr_color(ROI_COLOR))
            np.testing.assert_array_equal(image[600, 101], [200]*3)

    def test_exact_bgr_colors_and_display_scale_strokes(self):
        expected = {"pocket_ok": (90, 198, 32), "pocket_empty": (7, 193, 255),
                    "pocket_wrong": (58, 69, 255)}
        for scale in (.35, .6, 1.):
            for name, color in expected.items():
                with self.subTest(scale=scale, name=name):
                    image = np.full((round(960*scale), round(1280*scale), 3), 200, np.uint8)
                    snap = dict(pockets=[dict(class_name=name, bbox_xyxy_px=[200, 200, 400, 400],
                                               parent_track_id="T1")])
                    draw_pockets(image, snap, scale)
                    self.assertEqual(bgr_color(CLASS_COLORS[name]), color)
                    np.testing.assert_array_equal(image[round(300*scale), round(200*scale)], color)
                    np.testing.assert_array_equal(image[round(300*scale), round(200*scale)+1], color)
                    # Dark label background remains distinct from silver.
                    np.testing.assert_array_equal(image[round(200*scale)+1, round(200*scale)+1], [12]*3)

    def test_unowned_keeps_class_color_and_never_mutates_evidence(self):
        for ownership in ("UNASSIGNED", "AMBIGUOUS"):
            snap = dict(pockets=[dict(class_name="pocket_wrong", bbox_xyxy_px=[100, 100, 200, 200],
                                     parent_track_id=None, ownership_status=ownership)])
            old = copy.deepcopy(snap)
            image = np.zeros((960, 1280, 3), np.uint8)
            draw_pockets(image, snap)
            np.testing.assert_array_equal(image[150, 100], [58, 69, 255])
            self.assertEqual(snap, old)

    def test_no_pockets_and_edge_labels_do_not_fail_or_invent_boxes(self):
        image = np.zeros((96, 128, 3), np.uint8)
        draw_pockets(image, {})
        self.assertFalse(image.any())
        draw_pockets(image, dict(pockets=[dict(class_name="pocket_empty",
                     bbox_xyxy_px=[1200, 900, 1280, 960], parent_track_id=None)]), .1)
        self.assertTrue(image.any())


if __name__ == "__main__":
    unittest.main()
