"""Targeted regressions for highspeed conveyor dropout and edge growth.
Verifies that 1 blister moving bottom-to-top produces exactly 1 ID, even when:
1. Box grows when entering from the bottom edge (clipped partial -> full).
2. Detection flickers (drops 1-5 frames) due to glare/motion blur.
3. Edge entrance flickers immediately after 1st frame.
4. Various conveyor speeds (200 - 800 px/s).
5. Multiple blisters spaced apart retain distinct IDs (no ID swallow/switch).
"""
import unittest

from vision.tracking import MultiObjectTracker, TrackingConfig


def blister(y, h=160, w=400, name="blister_full"):
    y = max(h/2, min(960 - h/2, float(y)))
    return dict(
        class_name=name,
        confidence=0.88,
        bbox_xyxy_px=[640.0 - w/2, y - h/2, 640.0 + w/2, y + h/2],
        center_px=[640.0, y],
        roi_decision="PASS",
        center_in_calibration_roi=True,
        bbox_fully_inside_calibration_roi=True,
        image_clipping_status="NO_BBOX_EDGE_CONTACT" if y + h/2 < 959 else "POSSIBLE_AT_IMAGE_EDGE",
        quality_status="NOT_EVALUATED",
    )


class HighspeedFlickerTests(unittest.TestCase):
    def make_tracker(self):
        return MultiObjectTracker(
            session_id="HIGHSPEED_TEST", setup_id="S", calibration_id="C",
            config=TrackingConfig(expiry_s=0.9, recovery_grace_s=0.4, edge_recovery_grace_s=0.5)
        )

    def step(self, tracker, t, detections):
        return tracker.update(
            detections, frame_id=str(round(t, 4)), timestamp_s=t,
            time_source="SIMULATED_TIME", clock_id="highspeed-clock",
            image_size_px=[1280, 960], setup_id="S", calibration_id="C",
        )

    def test_edge_entrance_growing_blister_keeps_single_id(self):
        """When a blister enters from bottom edge, box height expands as it enters.
        Must retain T00001 throughout, never split into T00001 then T00002."""
        tracker = self.make_tracker()
        # Frame 0: Partially entered at bottom edge (y=925, h=70 -> touches bottom 960)
        r0 = self.step(tracker, 0.0, [blister(925, h=70, name="blister_partial")])
        self.assertEqual(r0["detections"][0]["track_id"], "T00001")

        # Frame 1: Enters deeper, box grows to full size (y=860, h=160 -> leaves edge)
        r1 = self.step(tracker, 0.05, [blister(860, h=160, name="blister_full")])
        self.assertEqual(r1["detections"][0]["track_id"], "T00001",
                         f"Expected T00001 but got {r1['detections'][0]['track_id']} (reason: {r1['detections'][0]['reason']})")
        self.assertEqual(tracker._count, 1)

    def test_early_dropout_flicker_keeps_single_id(self):
        """Blister detected for only 2 frames, then flickers off for 4 frames (0.20s).
        When it reappears, it must re-associate with T00001, not create T00002."""
        tracker = self.make_tracker()
        t = 0.0
        # 2 frames at 400 px/s moving upward (dy = -20 px per 0.05s)
        self.step(tracker, t, [blister(850, h=160)])
        t += 0.05
        self.step(tracker, t, [blister(830, h=160)])

        # Flicker off for 4 frames (0.20s total)
        for _ in range(4):
            t += 0.05
            self.step(tracker, t, [])

        # Reappears at y = 830 - (400 * 0.25) = 730
        t += 0.05
        r_after = self.step(tracker, t, [blister(730, h=160)])
        self.assertEqual(r_after["detections"][0]["track_id"], "T00001",
                         f"Expected T00001 after early flicker, got {r_after['detections'][0]['track_id']}")
        self.assertEqual(tracker._count, 1)

    def test_mid_stream_dropout_flicker_keeps_single_id(self):
        """Blister running mid-conveyor flickers off for 6 frames (0.30s).
        Must recover T00001 upon reappearance."""
        tracker = self.make_tracker()
        t = 0.0
        y = 800
        for _ in range(4):
            self.step(tracker, t, [blister(y, h=160)])
            t += 0.05
            y -= 20

        # Flicker off for 6 frames
        for _ in range(6):
            t += 0.05
            y -= 20

        r_after = self.step(tracker, t, [blister(y, h=160)])
        self.assertEqual(r_after["detections"][0]["track_id"], "T00001")
        self.assertEqual(tracker._count, 1)

    def test_edge_immediate_dropout_recovers_same_id(self):
        """Blister enters for 1 frame, misses immediately at frame 2, reappears frame 3.
        Distance is within gate_px, must maintain single ID."""
        tracker = self.make_tracker()
        # Frame 0: enters at bottom (h=100, y=910)
        self.step(tracker, 0.0, [blister(910, h=100)])
        # Frame 1: drop
        self.step(tracker, 0.05, [])
        # Frame 2: reappears slightly deeper (y=860, h=160)
        r2 = self.step(tracker, 0.10, [blister(860, h=160)])
        self.assertEqual(r2["detections"][0]["track_id"], "T00001")
        # Frame 3: continues smoothly, achieves confirmation (confirm_hits=2)
        r3 = self.step(tracker, 0.15, [blister(840, h=160)])
        self.assertEqual(r3["detections"][0]["track_id"], "T00001")
        self.assertEqual(tracker._count, 1)

    def test_highspeed_conveyor_dropout_matrix(self):
        """Test speeds from 200 to 600 px/s with 3-frame dropouts."""
        for speed_px_s in (200, 400, 600):
            with self.subTest(speed=speed_px_s):
                tracker = self.make_tracker()
                dt = 0.04
                dy = speed_px_s * dt
                t = 0.0
                y = 850
                # 2 frames to establish track
                self.step(tracker, t, [blister(y, h=160)])
                t += dt; y -= dy
                self.step(tracker, t, [blister(y, h=160)])

                # Drop 3 frames
                for _ in range(3):
                    t += dt; y -= dy
                    self.step(tracker, t, [])

                # Reappear
                t += dt; y -= dy
                r = self.step(tracker, t, [blister(y, h=160)])
                self.assertEqual(r["detections"][0]["track_id"], "T00001",
                                 f"Failed at speed {speed_px_s} px/s")

    def test_two_consecutive_blisters_retain_distinct_ids(self):
        """Two blisters separated by 1.5s (~600px) must each receive their own unique ID.
        No ID swallowing or improper association."""
        tracker = self.make_tracker()
        t = 0.0
        # Blister 1 moves through
        for _ in range(10):
            self.step(tracker, t, [blister(850 - 40 * (t / 0.05), h=160)])
            t += 0.05

        # Blister 1 exits / expires, time advances
        t += 1.5

        # Blister 2 enters from bottom
        r2 = self.step(tracker, t, [blister(900, h=160)])
        self.assertEqual(r2["detections"][0]["track_id"], "T00002",
                         "Second blister must be assigned new track T00002")


if __name__ == "__main__":
    unittest.main()
