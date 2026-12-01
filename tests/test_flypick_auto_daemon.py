import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import scripts.run_flypick_auto_daemon as daemon


class FlypickAutoDaemonTests(unittest.TestCase):
    def test_sync_lead_times_supports_all_five_verified_speed_combos(self):
        expected = [
            (1000.0, 10000.0, "1000_R10000", 1.600, 0.595),
            (2000.0, 10000.0, "2000_R10000", 1.428, 0.385),
            (1000.0, 20000.0, "1000_R20000", 1.140, 0.555),
            (2000.0, 20000.0, "2000_R20000", 1.088, 0.375),
            (3000.0, 20000.0, "3000_R20000", 1.008, 0.350),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_cal = Path(tmpdir) / "flypick_calibration.json"
            with patch.object(daemon, "CALIBRATION_PATH", tmp_cal):
                cal = daemon.load_calibration()
                for belt_spd, xyz_spd, combo_key, exp_home, exp_wait in expected:
                    with self.subTest(combo=combo_key):
                        _, _, norm_combo = daemon._normalize_speed_keys(cal, belt_spd, xyz_spd)
                        self.assertEqual(norm_combo, combo_key)
                        actual_speed_key = daemon._sync_lead_times_for_speed(cal, belt_spd, xyz_spd)
                        self.assertEqual(actual_speed_key, str(int(belt_spd)))
                        self.assertAlmostEqual(cal["home_lead_s"], exp_home, places=3)
                        self.assertAlmostEqual(cal["waitpick_lead_s"], exp_wait, places=3)
                        self.assertAlmostEqual(cal["y_axis_speed_mm_min"], xyz_spd, places=1)
                        self.assertAlmostEqual(daemon.ADAPTIVE_LEAD_TIMES["HOME"], exp_home, places=3)
                        self.assertAlmostEqual(daemon.ADAPTIVE_LEAD_TIMES["PICK_WAIT"], exp_wait, places=3)

    def test_load_calibration_preserves_file_and_merges_combo_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_cal = Path(tmpdir) / "flypick_calibration.json"
            tmp_cal.write_text(json.dumps({"distance_offset_mm": -5.5}), encoding="utf-8")
            with patch.object(daemon, "CALIBRATION_PATH", tmp_cal):
                cal = daemon.load_calibration()
            self.assertAlmostEqual(cal["distance_offset_mm"], -5.5, places=3)
            self.assertAlmostEqual(cal["y_axis_accel_decel_s"], 0.5, places=3)
            self.assertIn("1000_R10000", cal["learned_lead_times_by_combo"])
            self.assertIn("3000_R20000", cal["learned_lead_times_by_combo"])

    def test_compute_vision_lag_compensation_uses_wall_clock_and_fallbacks(self):
        base_ns = 1_000_000_000_000
        # Exact baseline (145 ms) -> zero extra compensation
        extra_s, raw_ms, src = daemon.compute_vision_lag_compensation_s(
            base_ns, base_ns + 145_000_000, cam_inf_ms=130.0
        )
        self.assertEqual(src, "WALL")
        self.assertAlmostEqual(raw_ms, 145.0, places=3)
        self.assertAlmostEqual(extra_s, 0.0, places=4)

        # +200 ms stall beyond baseline -> +0.200 s compensation (10 mm @ 3000 mm/min)
        extra_s, raw_ms, src = daemon.compute_vision_lag_compensation_s(
            base_ns, base_ns + 345_000_000, cam_inf_ms=115.0
        )
        self.assertEqual(src, "WALL")
        self.assertAlmostEqual(raw_ms, 345.0, places=3)
        self.assertAlmostEqual(extra_s, 0.200, places=4)

        # Extreme positive & negative clamps for WALL source
        extra_hi, _, src_hi = daemon.compute_vision_lag_compensation_s(
            base_ns, base_ns + 2_000_000_000, cam_inf_ms=115.0
        )
        self.assertEqual(src_hi, "WALL")
        self.assertAlmostEqual(extra_hi, 0.800, places=4)

        extra_lo, _, src_lo = daemon.compute_vision_lag_compensation_s(
            base_ns, base_ns + 5_000_000, cam_inf_ms=115.0
        )
        self.assertEqual(src_lo, "WALL")
        self.assertAlmostEqual(extra_lo, -0.050, places=4)

        # Backward clock jump or missing wall timestamp falls back to INF source
        extra_inf, inf_ms, src_inf = daemon.compute_vision_lag_compensation_s(
            base_ns, base_ns - 10_000_000, cam_inf_ms=165.0
        )
        self.assertEqual(src_inf, "INF")
        self.assertAlmostEqual(inf_ms, 165.0, places=3)
        self.assertAlmostEqual(extra_inf, 0.050, places=4)

        extra_none, val_none, src_none = daemon.compute_vision_lag_compensation_s(None, None, None)
        self.assertEqual(src_none, "NONE")
        self.assertIsNone(val_none)
        self.assertEqual(extra_none, 0.0)


if __name__ == "__main__":
    unittest.main()
