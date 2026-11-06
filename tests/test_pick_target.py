import unittest

from vision.pick_target import PickTargetPreviewBuilder, unavailable_preview


def snapshot(**changes):
    value = dict(source="BASLER LIVE", vision_session_id="session-real",
                 tracking_generation="generation-real", frame_id="42",
                 timestamp_s=1.25, time_source="CAPTURE_TIME", clock_id="camera-clock",
                 processing_timestamp_utc="2026-11-03T00:00:00Z",
                 host_acquisition_age_ms=40.0, image_size_px=[1280, 960],
                 setup_id="setup-1", calibration_id="cal-1",
                 calibration_schema_version="cam-cal-01/v1",
                 calibration_status="VALIDATED_BOARD_ONLY", calibration_valid=True,
                 calibration_machine_ready=False, calibration_image_size_px=[1280, 960],
                 calibration_frame_id="BOARD")
    value.update(changes)
    return value


def obj(**changes):
    value = dict(object_uid="uid-1", vision_session_id="session-real",
                 tracking_generation="generation-real", track_state="CONFIRMED",
                 observed=True, calibration_id="cal-1", calibration_roi_status="PASS",
                 position=dict(pixel=[640.0, 480.0], board_mm=[42.1, 28.0]),
                 capture_time=dict(seconds=1.25, clock_id="camera-clock",
                                   source="CAPTURE_TIME", frame_id="42"))
    value.update(changes)
    return value


class PickTargetPreviewTests(unittest.TestCase):
    def test_validated_board_preview_preserves_provenance_but_never_enables_motion(self):
        target = PickTargetPreviewBuilder().build(snapshot(), obj())
        self.assertTrue(target["geometry_valid"])
        self.assertTrue(target["track_fresh"])
        self.assertTrue(target["preview_valid"])
        self.assertEqual(target["pixel_pick_point_uv"], [640.0, 480.0])
        self.assertEqual(target["board_xy_mm"], [42.1, 28.0])
        self.assertEqual(target["board_coordinate_frame_id"], "BOARD")
        self.assertIsNone(target["world_xy_mm"])
        self.assertIsNone(target["robot_tcp_xyz_mm"])
        self.assertFalse(target["target_valid"])
        self.assertFalse(target["eligible_for_motion"])
        self.assertFalse(target["plc_write_enabled"])
        self.assertIn("BOARD_TO_CONVEYOR_TRANSFORM_NOT_AVAILABLE", target["reason_codes"])
        self.assertIn("CAMERA_TO_TCP_TRANSFORM_NOT_AVAILABLE", target["reason_codes"])
        self.assertIn("ENCODER_AT_CAPTURE_NOT_AVAILABLE", target["reason_codes"])

    def test_missing_or_unvalidated_calibration_fails_closed_without_board_number(self):
        target = PickTargetPreviewBuilder().build(
            snapshot(calibration_status="UNVALIDATED", calibration_valid=False), obj())
        self.assertFalse(target["geometry_valid"])
        self.assertFalse(target["preview_valid"])
        self.assertIsNone(target["board_xy_mm"])
        self.assertEqual(target["diagnostic_board_xy_estimate"]["value_mm"], [42.1, 28.0])
        self.assertEqual(target["diagnostic_board_xy_estimate"]["validity"],
                         "PROVISIONAL_UNVALIDATED")
        self.assertFalse(target["target_valid"])
        self.assertFalse(target["eligible_for_motion"])
        self.assertIn("CALIBRATION_NOT_VALIDATED", target["reason_codes"])

    def test_resolution_mismatch_and_calibration_region_reject_fail_closed(self):
        target = PickTargetPreviewBuilder().build(
            snapshot(image_size_px=[640, 480]), obj(calibration_roi_status="REJECT"))
        self.assertFalse(target["geometry_valid"])
        self.assertIn("FRAME_RESOLUTION_MISMATCH", target["reason_codes"])
        self.assertIn("OUTSIDE_VALIDATED_CALIBRATION_REGION", target["reason_codes"])

    def test_outside_configured_board_workspace_is_invalid(self):
        target = PickTargetPreviewBuilder(board_workspace_bounds_mm=[0, 0, 40, 30]).build(
            snapshot(), obj())
        self.assertFalse(target["geometry_valid"])
        self.assertIn("OUTSIDE_CONFIGURED_BOARD_WORKSPACE", target["reason_codes"])

    def test_stale_and_unknown_timing_are_distinct(self):
        stale = PickTargetPreviewBuilder(max_track_age_ms=250).build(
            snapshot(host_acquisition_age_ms=251), obj())
        unknown = PickTargetPreviewBuilder().build(
            snapshot(host_acquisition_age_ms=None), obj())
        self.assertFalse(stale["preview_valid"])
        self.assertIn("STALE_TRACK", stale["reason_codes"])
        self.assertIn("TRACK_AGE_UNKNOWN", unknown["reason_codes"])

    def test_uid_session_and_confirmed_track_correlation_are_required(self):
        target = PickTargetPreviewBuilder().build(
            snapshot(), obj(vision_session_id="other", track_state="TENTATIVE"))
        self.assertFalse(target["geometry_valid"])
        self.assertIn("OBJECT_IDENTITY_MISMATCH", target["reason_codes"])
        self.assertIn("TRACK_NOT_CURRENT_CONFIRMED", target["reason_codes"])

    def test_no_object_contract_is_explicit_and_safe(self):
        target = unavailable_preview(snapshot())
        self.assertEqual(target["reason_codes"], ["NO_CONFIRMED_OBJECT"])
        self.assertFalse(target["preview_valid"])
        self.assertFalse(target["target_valid"])
        self.assertFalse(target["production_dispatch_enabled"])
        self.assertIsNone(target["diagnostic_board_xy_estimate"])


if __name__ == "__main__":
    unittest.main()
