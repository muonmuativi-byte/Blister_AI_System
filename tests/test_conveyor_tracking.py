import unittest

from vision.conveyor_tracking import ConveyorShadowTracker, signed32_from_words, compute_conveyor_tracking


def camera():
    return {"pick_target": {"object_uid": "uid-real", "vision_session_id": "vision-real",
        "tracking_generation": "generation-real", "frame_id": "42",
        "capture_timestamp": {"seconds": 1.25, "clock_id": "camera"},
        "pixel_pick_point_uv": [640.0, 480.0], "track_fresh": True,
        "calibration_valid": False,
        "diagnostic_board_xy_estimate": {"value_mm": [42.1, 28.0],
            "validity": "PROVISIONAL_UNVALIDATED"}}}


def plc(raw, sample_ns, status="CONNECTED"):
    return {"status": status, "axis4_encoder": {"raw_count_signed32": raw,
        "sample_monotonic_ns": sample_ns,
        "module_position_mm_diagnostic": raw * 0.0001}}


class ConveyorTrackingTests(unittest.TestCase):
    def test_signed_word_decode(self):
        self.assertEqual(signed32_from_words([0xFFFF, 0x7FFF]), 2147483647)
        self.assertEqual(signed32_from_words([0, 0x8000]), -2147483648)

    def test_real_current_samples_make_diagnostic_delta_only(self):
        tracker = ConveyorShadowTracker()
        first = tracker.build(camera(), plc(1000, 1_000_000_000),
                              now_monotonic_ns=1_100_000_000)
        second = tracker.build(camera(), plc(1200, 2_000_000_000),
                               now_monotonic_ns=2_100_000_000)
        self.assertIsNone(first["encoder_delta_count"])
        self.assertEqual(second["encoder_delta_count"], 200)
        self.assertAlmostEqual(second["module_delta_mm_diagnostic"], .02)
        self.assertAlmostEqual(second["module_rate_mm_s_diagnostic"], .02)
        self.assertIsNone(second["encoder_count_at_capture"])
        self.assertIsNone(second["estimated_displacement_mm"])
        self.assertFalse(second["shadow_valid"])
        self.assertFalse(second["eligible_for_motion"])
        self.assertFalse(second["plc_write_enabled"])
        self.assertIn("CAMERA_ENCODER_CLOCK_MAPPING_NOT_VERIFIED", second["reason_codes"])

    def test_duplicate_sample_does_not_double_advance(self):
        tracker = ConveyorShadowTracker()
        tracker.build(camera(), plc(1000, 1_000_000_000), now_monotonic_ns=1_100_000_000)
        second = tracker.build(camera(), plc(1100, 2_000_000_000), now_monotonic_ns=2_100_000_000)
        duplicate = tracker.build(camera(), plc(1100, 2_000_000_000), now_monotonic_ns=2_200_000_000)
        self.assertEqual(duplicate["encoder_delta_count"], second["encoder_delta_count"])

    def test_stale_disconnected_and_rollover_fail_closed(self):
        stale = ConveyorShadowTracker(stale_after_seconds=.5).build(
            camera(), plc(1, 1_000_000_000), now_monotonic_ns=2_000_000_000)
        disconnected = ConveyorShadowTracker().build(
            camera(), plc(1, 1_000_000_000, "DISCONNECTED"), now_monotonic_ns=1_100_000_000)
        tracker = ConveyorShadowTracker()
        tracker.build(camera(), plc(-2147483648, 1_000_000_000), now_monotonic_ns=1_100_000_000)
        rollover = tracker.build(camera(), plc(2147483647, 2_000_000_000), now_monotonic_ns=2_100_000_000)
        self.assertIn("ENCODER_SAMPLE_STALE", stale["reason_codes"])
        self.assertIsNone(stale["encoder_count_current"])
        self.assertIn("PLC_ENCODER_DISCONNECTED_OR_STALE", disconnected["reason_codes"])
        self.assertIn("ENCODER_ROLLOVER_OR_RESET_UNRESOLVED", rollover["reason_codes"])
        self.assertIsNone(rollover["encoder_delta_count"])

    def test_velocity_change_and_uid_provenance(self):
        tracker = ConveyorShadowTracker()
        tracker.build(camera(), plc(0, 1_000_000_000), now_monotonic_ns=1_100_000_000)
        tracker.build(camera(), plc(100, 2_000_000_000), now_monotonic_ns=2_100_000_000)
        third = tracker.build(camera(), plc(300, 3_000_000_000), now_monotonic_ns=3_100_000_000)
        self.assertAlmostEqual(third["module_rate_change_mm_s_diagnostic"], .01)
        self.assertEqual(third["object_uid"], "uid-real")
        self.assertEqual(third["capture_frame_id"], "42")
        self.assertEqual(third["diagnostic_board_xy_estimate"]["validity"],
                         "PROVISIONAL_UNVALIDATED")

    def test_flypick_conveyor_tracking_math(self):
        # Initial capture at X = 50.0 mm with encoder = 10000
        # Belt scale = 0.05 mm / count (20 counts / mm)
        # Current encoder = 12000 (belt moved 2000 counts = 100.0 mm)
        # Current blister position should be 50.0 + 100.0 = 150.0 mm
        result_static = compute_conveyor_tracking(
            x_capture_mm=50.0,
            encoder_at_capture=10000,
            current_encoder=12000,
            mm_per_count=0.05,
        )
        self.assertEqual(result_static["delta_encoder_counts"], 2000)
        self.assertEqual(result_static["displacement_mm"], 100.0)
        self.assertEqual(result_static["current_x_mm"], 150.0)
        self.assertEqual(result_static["flypick_target_x_mm"], 150.0)

        # Dynamic flypick: belt speed = 200 mm/s, robot approach time = 0.15 s (30 mm advance)
        result_flypick = compute_conveyor_tracking(
            x_capture_mm=50.0,
            encoder_at_capture=10000,
            current_encoder=12000,
            mm_per_count=0.05,
            belt_speed_mm_s=200.0,
            approach_time_s=0.15,
        )
        self.assertEqual(result_flypick["current_x_mm"], 150.0)
        self.assertEqual(result_flypick["flypick_target_x_mm"], 180.0)


if __name__ == "__main__":
    unittest.main()
