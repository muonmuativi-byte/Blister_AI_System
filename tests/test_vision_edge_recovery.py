"""Targeted SIMULATED regressions for edge-clipped parent recovery.

These cases exercise image-space association only. They do not claim physical
product identity, conveyor calibration, quality acceptance, or motion safety.
"""
import unittest

from vision.tracking import MultiObjectTracker, TrackingConfig


def parent(y, h, *, x=640, w=760, name="blister_full", roi="REJECT"):
    return dict(
        class_name=name,
        confidence=.8,
        bbox_xyxy_px=[x-w/2, y-h/2, x+w/2, y+h/2],
        center_px=[x, y],
        roi_decision=roi,
        center_in_calibration_roi=roi == "PASS",
        bbox_fully_inside_calibration_roi=roi == "PASS",
        image_clipping_status="POSSIBLE_AT_IMAGE_EDGE",
        board_projection_mm=None,
        quality_status="NOT_EVALUATED",
    )


class EdgeClippedRecoveryTests(unittest.TestCase):
    def tracker(self, edge_grace=.45):
        return MultiObjectTracker(
            session_id="SIMULATED", setup_id="S", calibration_id="C",
            config=TrackingConfig(expiry_s=.9, recovery_grace_s=.3,
                                  edge_recovery_grace_s=edge_grace),
        )

    def step(self, tracker, t, detections):
        return tracker.update(
            detections, frame_id=str(t), timestamp_s=t,
            time_source="SIMULATED_TIME", clock_id="edge-fixture",
            image_size_px=[1280, 960], setup_id="S", calibration_id="C",
        )

    def establish_bottom_track(self, tracker, *, name="blister_full"):
        # Bottom remains clipped while the center progresses upward. Three
        # observations are required before robust velocity can support recovery.
        for t, y, h in ((0, 900, 120), (.1, 890, 140), (.2, 880, 160)):
            result = self.step(tracker, t, [parent(y, h, name=name)])
        self.assertEqual(result["active_tracks"][0]["track_id"], "T00001")

    def test_same_edge_motion_and_clipping_recover_uid(self):
        tracker = self.tracker()
        self.establish_bottom_track(tracker)
        result = self.step(tracker, 1.2, [parent(825, 270, name="blister_partial")])
        self.assertEqual(result["detections"][0]["track_id"], "T00001")
        event = next(x for x in result["association_diagnostics"]
                     if x["reason"] == "EDGE_CLIPPED_RECOVERY")
        self.assertEqual(event["shared_edges"], ["BOTTOM"])
        self.assertGreaterEqual(event["predicted_iou"], .50)
        self.assertEqual(result["confirmed_tracks_total"], 1)

    def test_calibration_roi_and_full_partial_changes_do_not_reset_uid(self):
        tracker = self.tracker()
        for t, detection in (
            (0, parent(700, 200, name="blister_partial", roi="REJECT")),
            (.1, parent(690, 200, name="blister_full", roi="PASS")),
            (.2, parent(680, 200, name="blister_partial", roi="REJECT")),
        ):
            result = self.step(tracker, t, [detection])
            self.assertEqual(result["detections"][0]["track_id"], "T00001")
        self.assertEqual(result["confirmed_tracks_total"], 1)

    def test_opposite_motion_at_same_edge_is_not_absorbed(self):
        tracker = self.tracker()
        self.establish_bottom_track(tracker)
        result = self.step(tracker, 1.2, [parent(920, 80)])
        self.assertEqual(result["detections"][0]["track_id"], "T00002")
        self.assertNotIn("EDGE_CLIPPED_RECOVERY",
                         [x["reason"] for x in result["association_diagnostics"]])

    def test_edge_grace_is_bounded_and_reentry_gets_new_uid(self):
        tracker = self.tracker()
        self.establish_bottom_track(tracker)
        result = self.step(tracker, 1.6, [parent(825, 270)])
        self.assertEqual(result["detections"][0]["track_id"], "T00002")
        self.assertEqual([x["track_id"] for x in result["expired_tracks"]], ["T00001"])

    def test_competing_edge_candidates_are_deferred_not_merged(self):
        tracker = self.tracker()
        self.establish_bottom_track(tracker)
        result = self.step(tracker, 1.2,
                           [parent(820, 280, x=635), parent(820, 280, x=645)])
        self.assertTrue(all(x["track_id"] is None for x in result["detections"]))
        self.assertEqual(result["active_tracks"][0]["state"], "LOST")
        self.assertEqual(result["confirmed_tracks_total"], 1)

    def test_edge_recovery_is_explicitly_disabled_by_default(self):
        tracker = self.tracker(edge_grace=0)
        self.establish_bottom_track(tracker)
        result = self.step(tracker, 1.2, [parent(825, 270)])
        self.assertEqual(result["detections"][0]["track_id"], "T00002")

    def test_invalid_edge_configuration_is_rejected(self):
        for values in ({"edge_recovery_grace_s": -1},
                       {"edge_recovery_gate_ratio": 0},
                       {"edge_recovery_gate_ratio": 1.1}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                TrackingConfig(**values)


if __name__ == "__main__":
    unittest.main()
