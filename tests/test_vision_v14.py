"""SIMULATED geometry/contracts only; never AI quality or hardware acceptance."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tkinter as tk
import unittest
from unittest.mock import patch

import test_vision_model_profiles as fixtures
from vision.calibration import core as c
from vision.detection_roi import load_roi, validate_roi, apply_roi, attach_roi
from vision.model_profiles import attach_observations
from vision.object_contract import ObjectLedger, QUALITY_LABELS, candidate_review
from vision.offline_board_demo import analyze_result
from vision.standalone_session import VisionSession
from vision.standalone import VisionApp


class V14Tests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.ProfileTests()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.roi = dict(schema_version="detection-roi/v1", revision="TEST-1", setup_id="MOCK",
                        image_size_px=[1280, 960], bounds_xyxy_px=[95, 110, 1210, 958],
                        policy="CENTER_INCLUSIVE", source="SIMULATED", approval_status="PROPOSED")
        self.ledger = ObjectLedger("S", "G", "M", self.fx.cal["calibration_id"])

    def observe(self, boxes, t=0):
        obs = analyze_result(self.fx.frame, self.fx.result(boxes), self.fx.cal, "MOCK")
        obs = apply_roi(obs, self.roi)
        snap = self.fx.tracker.update(obs["blisters"], frame_id=str(t), timestamp_s=t, time_source="SIMULATED_TIME",
                                     clock_id="TEST", image_size_px=[1280, 960], setup_id="MOCK",
                                     calibration_id=self.fx.cal["calibration_id"])
        attach_observations(snap, obs)
        attach_roi(snap, obs, self.roi)
        snap.update(vision_session_id="S", tracking_generation="G", model_info=dict(sha256="M"))
        return snap

    def test_roi_version_setup_size_bounds_and_boolean_rejected(self):
        self.assertEqual(validate_roi(self.roi, "MOCK"), self.roi)
        for key, bad in [("schema_version", "v2"), ("revision", True), ("source", []),
                         ("setup_id", "WRONG"), ("image_size_px", [640, 480]),
                         ("bounds_xyxy_px", [True, 1, 100, 100]), ("bounds_xyxy_px", [100, 0, 90, 900]),
                         ("bounds_xyxy_px", [0, 0, 1281, 960]), ("approval_status", "VALID")]:
            broken = dict(self.roi, **{key: bad})
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                validate_roi(broken, "MOCK")

    def test_inside_both_rois_provisional_not_valid_position(self):
        original = deepcopy(self.fx.cal)
        s = self.observe([(0, [250, 250, 550, 550])])
        tr = s["active_tracks"][0]
        self.assertEqual(tr["detection_roi_status"], "PASS")
        self.assertEqual(tr["calibration_roi_status"], "PASS")
        self.assertIsNotNone(tr["board_projection_mm"])
        self.assertFalse(tr["board_position_valid"])
        self.assertEqual(self.fx.cal, original)

    def test_partial_calibration_bbox_rejected_but_pixel_tracking_continues(self):
        s = self.observe([(0, [150, 250, 350, 550])])
        tr = s["active_tracks"][0]
        self.assertEqual(tr["detection_roi_status"], "PASS")
        self.assertEqual(tr["calibration_roi_status"], "REJECT")
        self.assertIsNone(tr["board_projection_mm"])
        self.assertIsNotNone(tr["center_px"])
        self.assertIsNone(s["detections"][0]["detection"]["board_projection_mm"])
        self.assertIsNone(s["detections"][0]["detection"]["calibration_prediction"]["predicted_position_mm"])

    def test_detection_roi_exit_reentry_keeps_id_within_original_gate(self):
        for i, x in enumerate([220, 180, 130, 30, 130]):
            s = self.observe([(0, [x, 300, x+100, 500])], i*.1)
            self.assertEqual(s["active_tracks"][0]["track_id"], "T00001")
            if i == 3:
                self.assertEqual(s["active_tracks"][0]["state"], "LOST")
                self.assertEqual(len(s["detection_roi_excluded"]), 1)
            else:
                self.assertNotEqual(s["active_tracks"][0]["state"], "LOST")
        expired = self.observe([], 1.1)
        self.assertEqual(expired["expired_tracks"][0]["track_id"], "T00001")

    def test_outside_roi_parent_cannot_steal_other_parent_pockets(self):
        self.roi["bounds_xyxy_px"] = [400, 110, 1210, 958]
        s = self.observe([(0, [120, 250, 320, 550]), (0, [500, 250, 700, 550]),
                          (2, [150, 300, 180, 330]), (3, [550, 300, 580, 330])])
        self.assertIsNone(s["pockets"][0]["parent_track_id"])
        self.assertEqual(s["pockets"][1]["parent_track_id"], "T00001")
        self.assertEqual(s["active_tracks"][0]["pocket_counts"], dict(pocket_empty=0, pocket_ok=1, pocket_wrong=0))

    def test_image_edge_is_possible_clipping_not_proven_cut(self):
        s = self.observe([(0, [0, 300, 300, 500])])
        d = s["detections"][0]["detection"]
        self.assertIsNone(d["image_clipped"])
        self.assertEqual(d["image_clipping_status"], "POSSIBLE_AT_IMAGE_EDGE")
        self.assertFalse(d["bbox_inside_detection_roi"])
        self.assertIsNone(s["active_tracks"][0]["board_projection_mm"])

    def test_two_objects_temporal_evidence_not_sum_of_pocket_count(self):
        boxes = [(0, [250, 250, 450, 550]), (0, [550, 250, 750, 550]),
                 (3, [300, 300, 330, 330]), (4, [600, 300, 630, 330])]
        first = self.ledger.update(self.observe(boxes))["objects"]
        second = self.ledger.update(self.observe(boxes, .1))["objects"]
        self.assertEqual(len({x["object_uid"] for x in second}), 2)
        self.assertEqual([x["object_uid"] for x in first], [x["object_uid"] for x in second])
        self.assertEqual(second[0]["evidence"]["observed_frames"], 2)
        self.assertEqual(second[0]["evidence"]["counts_max"]["pocket_ok"], 1)
        self.assertEqual(second[1]["evidence"]["latest_counts"]["pocket_wrong"], 1)
        for obj in second:
            self.assertEqual(obj["state"], "DECISION_PENDING")
            self.assertFalse(obj["evidence"]["evidence_ready"])
            self.assertIsNone(obj["encoder_at_capture"])
            self.assertFalse(obj["handoff_valid"])
            self.assertIsNone(obj["result_code"])

    def test_all_quality_scenarios_without_approved_mapping_stay_unknown(self):
        # Hypothetical recipes/labels are not accepted rules or physical labels.
        for label in QUALITY_LABELS:
            review = candidate_review(label)
            self.assertEqual(review["quality_status"], "UNKNOWN")
            self.assertEqual(review["decision_status"], "BLOCKED")
            self.assertIsNone(review["quality_final"])
            self.assertIsNone(review["result_code"])
        with self.assertRaises(ValueError):
            candidate_review("PASS_TO_PLC")
        # Ten detections are not ten registered distinct pocket positions.
        boxes = [(0, [250, 250, 650, 650])] + [(3, [270+i*30, 300, 290+i*30, 330]) for i in range(10)]
        for i in range(3):
            obj = self.ledger.update(self.observe(boxes, i*.1))["objects"][0]
        self.assertEqual(obj["evidence"]["latest_counts"]["pocket_ok"], 10)
        self.assertFalse(obj["evidence"]["slots_complete"])
        self.assertEqual(obj["quality_candidate"], "UNKNOWN")

    def test_duplicate_stale_changed_clock_rejected_without_new_event(self):
        snap = self.observe([(0, [250, 250, 550, 550])])
        self.ledger.update(snap)
        sequence = self.ledger.sequence
        self.assertEqual(self.ledger.update(snap)["events"], [])
        for key, value in [("timestamp_s", float("nan")), ("frame_id", "OTHER"),
                           ("clock_id", "CHANGED"), ("clock_id", ["TEST"]), ("tracking_generation", "G2")]:
            bad = deepcopy(snap)
            bad[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.ledger.update(bad)
            self.assertEqual(self.ledger.sequence, sequence)

    def test_raw_scenarios_never_auto_commit_unapproved_product_labels(self):
        for i, label in enumerate(QUALITY_LABELS):
            parent = 1 if label == "BROKEN" else 0
            pockets = [(3, [270+j*30, 300, 290+j*30, 330]) for j in range(10)]
            if label == "MISSING":
                pockets[-1] = (2, pockets[-1][1])
            elif label == "WRONG_MODEL":
                pockets[-1] = (4, pockets[-1][1])
            elif label == "UNKNOWN":
                pockets = []
            obj = self.ledger.update(self.observe([(parent, [250, 250, 650, 650])]+pockets, i*.1))["objects"][0]
            with self.subTest(hypothetical_label=label):
                self.assertEqual(obj["quality_status"], "UNKNOWN")
                self.assertEqual(obj["decision_status"], "BLOCKED")
                self.assertIsNone(obj["quality_final"])
                self.assertFalse(obj["handoff_valid"])

    def test_ambiguous_pockets_never_enter_any_object_evidence(self):
        s = self.observe([(0, [250, 250, 550, 550]), (1, [400, 250, 700, 550]),
                          (3, [450, 300, 480, 330])])
        self.assertEqual(s["pocket_ownership_counts"]["AMBIGUOUS"], 1)
        objs = self.ledger.update(s)["objects"]
        self.assertEqual(len(objs), 2)
        self.assertTrue(all(o["evidence"]["latest_counts"]["pocket_ok"] == 0 for o in objs))

    def test_lost_class_conflict_expiry_and_reset_namespace(self):
        first = self.ledger.update(self.observe([(0, [250, 250, 550, 550])]))["objects"][0]
        conflict = self.ledger.update(self.observe([(1, [250, 250, 550, 550])], .1))["objects"][0]
        self.assertIn("PARENT_CLASS_CONFLICT", conflict["reasons"])
        lost = self.ledger.update(self.observe([], .2))["objects"][0]
        self.assertIsNone(lost["evidence"]["latest_counts"])
        self.assertIsNone(lost["position"]["board_mm"])
        expired = self.ledger.update(self.observe([], 1.))["events"][0]
        self.assertEqual(expired["state"], "EXPIRED")
        self.assertEqual(self.ledger.close("RESET"), [])
        fresh = ObjectLedger("S", "NEW_GENERATION", "M", self.fx.cal["calibration_id"])
        snap = self.fx.observe([(0, [250, 250, 550, 550])], 1.1)
        snap["active_tracks"][0]["track_id"] = "T00001"
        snap["detections"][0]["track_id"] = "T00001"
        snap.update(vision_session_id="S", tracking_generation="NEW_GENERATION", model_info=dict(sha256="M"))
        self.assertNotEqual(first["object_uid"], fresh.update(snap)["objects"][0]["object_uid"])

    def test_session_persists_events_closes_and_reset_never_reuses_uid(self):
        root = self.fx.fixture.root
        c.write_json(root/"roi.json", self.roi)
        config = replace(self.fx.fixture.config, detection_roi=str(root/"roi.json"))
        session = VisionSession(model_factory=self.fx.factory_v1)
        with patch.dict("sys.modules", {"pypylon": None}):
            session.start(config)
            status = self.fx.fixture.finish(session)
            self.assertEqual(status["state"], "COMPLETED", status)
            events = [json.loads(l) for l in (Path(status["output"])/"object-events.jsonl").read_text().splitlines()]
            self.assertEqual(events[-1]["state"], "EXPIRED")
            self.assertEqual(len({e["event_id"] for e in events}), len(events))
            session.reset_tracking(root/"reset")
            session.start(config)
            self.fx.fixture.finish(session)
            self.assertNotEqual(events[0]["object_uid"], session.take_latest()[1]["objects"][0]["object_uid"])

    def test_gui_saves_new_revision_and_calibration_stays_untouched(self):
        root = tk.Tk()
        root.withdraw()
        try:
            app = VisionApp(root)
            path = self.fx.fixture.root/"roi.json"
            c.write_json(path, self.roi)
            original = path.read_bytes()
            app.fields["setup_id"].set("MOCK")
            app.fields["detection_roi"].set(str(path))
            app.load_detection_roi()
            app.roi_bounds[0].set("100")
            with patch("vision.standalone.RUNTIME", self.fx.fixture.root):
                app.save_detection_roi()
            saved = load_roi(app.fields["detection_roi"].get(), "MOCK")
            self.assertEqual(saved["bounds_xyxy_px"][0], 100)
            self.assertNotEqual(saved["revision"], self.roi["revision"])
            self.assertEqual(path.read_bytes(), original)
        finally:
            for callback in root.tk.call("after", "info"):
                root.after_cancel(callback)
            root.destroy()


if __name__ == "__main__":
    unittest.main()
