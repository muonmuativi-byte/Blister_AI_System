"""Synthetic geometry/lifecycle tests; not evidence of real AI quality."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import threading
import unittest
from unittest.mock import patch

import numpy as np
import test_vision_standalone as fixtures
from vision.model_profiles import V0_NAMES, V1_NAMES, profile_for, attach_observations
from vision.offline_board_demo import analyze_result
from vision.standalone_session import VisionSession
from vision.tracking import MultiObjectTracker


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.StandaloneTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.frame = np.zeros((960, 1280, 3), np.uint8)
        self.cal = self.fixture.cal
        self.tracker = MultiObjectTracker(session_id="TEST", setup_id="MOCK", calibration_id=self.cal["calibration_id"])

    def result(self, boxes, names=V1_NAMES, frame=None):
        bs = []
        for cls, xy in boxes:
            a = np.array(xy, dtype=float)
            bs.append(SimpleNamespace(cls=[cls], conf=[.9],
                       xyxy=[SimpleNamespace(cpu=lambda a=a: SimpleNamespace(numpy=lambda: a))]))
        return SimpleNamespace(names=names, orig_img=self.frame if frame is None else frame,
                               orig_shape=(960, 1280), boxes=bs)

    def observe(self, boxes, t=0):
        obs = analyze_result(self.frame, self.result(boxes), self.cal, "MOCK")
        snap = self.tracker.update(obs["blisters"], frame_id=str(t), timestamp_s=t, time_source="SIMULATED_TIME",
                                   clock_id="TEST", image_size_px=[1280, 960], setup_id="MOCK",
                                   calibration_id=self.cal["calibration_id"])
        attach_observations(snap, obs)
        return snap

    def test_exact_profiles_task_ids_and_names(self):
        self.assertEqual(profile_for(V0_NAMES), "V0_BLISTER")
        self.assertEqual(profile_for(V1_NAMES), "V1_BLISTER_POCKET")
        for names, task in [(V1_NAMES, "segment"), ({0:"OK"}, "detect"),
                            ({i:V1_NAMES[4-i] for i in range(5)}, "detect")]:
            with self.assertRaises(ValueError):
                profile_for(names, task)
        with self.assertRaises(ValueError):
            analyze_result(self.frame, self.result([(2.5, [300,300,310,310])]), self.cal, "MOCK")

    def test_one_blister_many_pockets_no_product_quality_inference(self):
        s = self.observe([(0,[250,250,550,550]),(2,[270,270,300,300]),
                          (3,[320,270,350,300]),(4,[370,270,400,300])])
        self.assertEqual(len(s["active_tracks"]), 1)
        tr = s["active_tracks"][0]
        self.assertEqual(tr["pocket_counts"], dict(pocket_empty=1,pocket_ok=1,pocket_wrong=1))
        self.assertEqual({p["parent_track_id"] for p in s["pockets"]}, {"T00001"})
        self.assertIsNone(tr["expected_pockets"])
        self.assertEqual(tr["quality_status"], "NOT_EVALUATED")
        self.assertNotIn("quality_final", s)
        self.assertIsNone(s["product_id"])
        self.assertFalse(s["machine_ready"])
        self.assertTrue(all("board_projection_mm" not in p for p in s["pockets"]))

    def test_two_nearby_blisters_keep_separate_owners(self):
        s = self.observe([(0,[250,250,450,550]),(1,[455,250,655,550]),
                          (3,[300,300,330,330]),(4,[500,300,530,330])])
        self.assertEqual(len(s["active_tracks"]), 2)
        self.assertEqual([p["parent_track_id"] for p in s["pockets"]], ["T00001","T00002"])

    def test_outside_and_crossing_edge_pockets_remain_unassigned(self):
        s = self.observe([(0,[250,250,450,550]),(2,[100,100,130,130]),(3,[440,300,470,330])])
        self.assertEqual([p["ownership_status"] for p in s["pockets"]], ["UNASSIGNED"]*2)
        self.assertEqual(s["active_tracks"][0]["pocket_counts"]["pocket_ok"], 0)

    def test_pockets_without_blister_do_not_create_any_track(self):
        s = self.observe([(2,[270,270,300,300]),(3,[320,270,350,300]),(4,[370,270,400,300])])
        self.assertFalse(s["active_tracks"])
        self.assertEqual(s["confirmed_tracks_total"], 0)
        self.assertEqual(s["unlinked_pockets"], 3)
        self.assertEqual(s["quality_status"], "NOT_EVALUATED")

    def test_overlap_pocket_ambiguous_no_best_confidence_owner(self):
        s = self.observe([(0,[250,250,550,550]),(1,[400,250,700,550]),(3,[450,300,480,330])])
        self.assertEqual(s["pockets"][0]["ownership_status"], "AMBIGUOUS")
        self.assertIsNone(s["pockets"][0]["parent_track_id"])
        self.assertEqual(len(s["active_tracks"]), 2)

    def test_near_duplicate_parent_classes_defer_without_two_ids(self):
        s = self.observe([(0,[250,250,550,550]),(1,[255,255,555,555]),(3,[300,300,330,330])])
        self.assertFalse(s["active_tracks"])
        self.assertEqual(len(s["unresolved_blisters"]), 2)
        self.assertEqual(len(s["raw_detections"]), 3)

    def test_full_partial_class_change_keeps_id_counts_are_per_frame(self):
        self.observe([(0,[250,250,550,550]),(3,[300,300,330,330])])
        s = self.observe([(1,[255,250,555,550])], .1)
        self.assertEqual(s["active_tracks"][0]["track_id"], "T00001")
        self.assertEqual(s["active_tracks"][0]["class_name"], "blister_partial")
        self.assertEqual(s["active_tracks"][0]["pocket_counts"]["pocket_ok"], 0)
        lost = self.observe([], .2)
        self.assertIsNone(lost["active_tracks"][0]["pocket_counts"])
        self.assertIsNone(lost["active_tracks"][0]["board_projection_mm"])

    def test_rejected_roi_can_own_pockets_but_never_valid_track_board(self):
        s = self.observe([(1,[0,100,300,400]),(2,[230,250,250,280])])
        self.assertEqual(s["active_tracks"][0]["roi_decision"], "REJECT")
        self.assertIsNone(s["active_tracks"][0]["board_projection_mm"])
        self.assertEqual(s["pockets"][0]["parent_track_id"], "T00001")

    def factory_v1(self, path):
        return SimpleNamespace(names=V1_NAMES, task="detect",
            predict=lambda **kw:[self.result([(0,[250,250,550,550]),(3,[300,300,330,330])], frame=kw["source"])])

    def test_session_stop_reset_model_switch_and_metadata(self):
        v1path=self.fixture.root/"v1.pt";v1path.write_bytes(b"MOCK V1")
        session=VisionSession(model_factory=lambda p:self.factory_v1(p) if Path(p)==v1path else self.fixture.fake_model(p))
        with patch.dict("sys.modules", {"pypylon":None}):
            session.start(self.fixture.config);old=self.fixture.finish(session)
            self.assertEqual(old["state"],"COMPLETED")
            previous=Path(old["output"])/"frames.jsonl";history=previous.read_bytes()
            session.inspect_model(str(v1path));info=self.fixture.finish(session)["model_info"]
            self.assertEqual(info["profile"],"V1_BLISTER_POCKET")
            event=session.reset_tracking(self.fixture.root/"resets")
            session.start(replace(self.fixture.config,model=str(v1path)));new=self.fixture.finish(session)
            self.assertEqual(new["state"],"COMPLETED",new)
            snap=session.take_latest()[1]
            self.assertEqual(snap["tracking_generation"],event["tracking_generation"])
            self.assertNotEqual(snap["tracking_generation"],old["tracking_generation"])
            self.assertEqual(len(snap["active_tracks"]),1)
            self.assertEqual(snap["active_tracks"][0]["track_id"],"T00001")
            self.assertEqual(previous.read_bytes(),history)
            session.start(self.fixture.config)
            self.assertEqual(self.fixture.finish(session)["model_info"]["profile"],"V0_BLISTER")

    def test_model_inspection_busy_and_invalid_model_never_opens_camera(self):
        entered,release=threading.Event(),threading.Event()
        def slow(path):
            entered.set();release.wait(5)
            return self.factory_v1(path)
        session=VisionSession(model_factory=slow)
        session.inspect_model(self.fixture.config.model)
        try:
            self.assertTrue(entered.wait(5))
            with self.assertRaises(RuntimeError):session.start(self.fixture.config)
            with self.assertRaises(RuntimeError):session.inspect_model(self.fixture.config.model)
            session.stop()
        finally:
            release.set();self.fixture.finish(session)
        self.assertEqual(session.status()["state"],"STOPPED")
        invalid=VisionSession(model_factory=lambda p:SimpleNamespace(task="segment",names=V1_NAMES),
                              live_source=lambda *a:self.fail("Camera source must not open"))
        invalid.start(replace(self.fixture.config,source="BASLER LIVE",live_confirmed=True))
        self.assertEqual(self.fixture.finish(invalid)["state"],"ERROR")


if __name__ == "__main__":
    unittest.main()
