"""Offline synthetic geometry/images only. No camera/model/network/DB imports.

Run this suite with the documented Vision Python environment. The backend's
environment can discover the suite without requiring its optional dependencies.
"""
from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

try:
    import cv2
    import numpy as np
    from vision.calibration import core as c
except ImportError:
    cv2 = None


@unittest.skipIf(cv2 is None, "Offline calibration needs OpenCV + NumPy; use Vision Python")
class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Path(".runtime").mkdir(exist_ok=True)

    def setUp(self):
        self.size = (1280, 960)
        self.board = c.grid(7, 5, 10)  # SYNTHETIC; not dimensions of the user's board.
        self.forward = np.array([[6.2, .4, 240], [.3, 6.6, 190], [.0008, .0003, 1.]])
        self.raw = c.project(self.board, self.forward)
        self.controls = np.array([[2, 2], [58, 2], [58, 38], [2, 38], [27, 13], [43, 29]], dtype=float)
        self.control_px = c.project(self.controls, self.forward)
        self.lens = c.base("intrinsics", self.size, "SIMULATION", "synthetic-setup")
        self.lens.update(camera_matrix=[[900, 0, 640], [0, 910, 480], [0, 0, 1]],
                         distortion_coefficients=[0, 0, 0, 0, 0])

    def model(self, lens=True):
        return c.fit_plane(self.raw, self.board, self.size, "SIMULATION", "synthetic-setup",
                           "SYNTHETIC: index 0 origin; 1 +X; 7 +Y; plane Z=0", self.lens if lens else None)

    def validated(self, model=None, controls=None, **kwargs):
        return c.validate_plane(model or self.model(), self.control_px,
                                self.controls if controls is None else controls,
                                rms_limit_mm=.01, max_error_mm=.02,
                                independent_note="SYNTHETIC separate ground-truth controls",
                                frame_confirmed=True, validation_image_sha256="synthetic-validation-image", **kwargs)

    def image(self):
        image = np.full((960, 1280, 3), 255, np.uint8)
        for y in range(6):
            for x in range(8):
                if (x + y) % 2 == 0:
                    image[160+y*55:160+(y+1)*55, 180+x*55:180+(x+1)*55] = 0
        return image

    def test_no_default_board_measurements(self):
        from vision.calibration.__main__ import parser
        with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            with mock.patch("sys.stderr", new=io.StringIO()):
                parser().parse_args(["plane"])

    def test_board_count_and_units(self):
        self.assertEqual(self.board.shape, (35, 2))
        np.testing.assert_equal(self.board[-1], [60, 40])
        for value in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                c.grid(7, 5, value)
        with self.assertRaises(ValueError):
            c.grid(2, 5, 10)

    def test_rectangular_grid_spans_and_independent_mapping(self):
        board = c.grid(15, 9, cell_width_mm=6, cell_height_mm=7)
        self.assertEqual(board.shape, (135, 2))
        np.testing.assert_equal(board[[0, 1, 15, 134]], [[0, 0], [6, 0], [0, 7], [84, 56]])
        model = c.fit_plane(c.project(board, self.forward), board, self.size,
                            "SIMULATION", "rectangular-test", "synthetic frame")
        controls = np.array([[3, 4], [81, 52], [42, 28]], dtype=float)
        recovered = c.project(c.project(controls, self.forward), model["homography_undistorted_px_to_board_mm"])
        np.testing.assert_allclose(recovered, controls, atol=1e-5)

    def test_rectangular_sizes_cannot_be_missing_mixed_or_invalid(self):
        cases = [{}, {"cell_width_mm": 6}, {"cell_height_mm": 7},
                 {"square_mm": 6, "cell_height_mm": 7},
                 {"square_mm": 6, "cell_width_mm": 6},
                 {"cell_width_mm": 6, "cell_height_mm": 0},
                 {"cell_width_mm": float("nan"), "cell_height_mm": 7},
                 {"cell_width_mm": 6, "cell_height_mm": float("inf")},
                 {"cell_width_mm": -6, "cell_height_mm": 7}]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                c.grid(15, 9, **case)

    def test_rectangular_intrinsic_recovery(self):
        self.board = c.grid(7, 5, cell_width_mm=6, cell_height_mm=7)
        result = c.fit_intrinsics(self.intrinsic_views(), self.board, self.size,
                                  "SIMULATION", "synthetic-setup", .1)
        np.testing.assert_allclose(result["camera_matrix"], self.lens["camera_matrix"], atol=.1)

    def test_cli_rectangular_metadata_persistence(self):
        from vision.calibration.__main__ import main
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            folder = Path(directory)
            src = folder / "synthetic.bmp"
            src.write_bytes(cv2.imencode(".bmp", self.image())[1].tobytes())
            dest = folder / "plane.json"
            args = ["plane", "--cols", "7", "--rows", "5", "--cell-width-mm", "6", "--cell-height-mm", "7",
                    "--image-size", "1280", "960", "--source", "SIMULATION", "--setup-id", "rectangular",
                    "--image", str(src), "--output", str(dest), "--overlay", str(folder / "corners.png"),
                    "--frame-note", "synthetic rectangular cells"]
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(args), 0)
            model = c.load_model(dest, "plane")
            self.assertEqual(model["checkerboard"]["corner_grid_span_mm"], [36., 28.])
            self.assertNotIn("square_mm", model["checkerboard"])
            np.testing.assert_equal(model["reference_mm"][-1], [36, 28])
            # Physical grid midpoint recovered from midpoint of the rendered image.
            mid_pixel = np.mean(model["reference_pixels"], axis=0)
            pred = c.predict(model, mid_pixel, self.size, "rectangular")
            np.testing.assert_allclose(pred["predicted_position_mm"], [18, 14], atol=.02)
            self.assertFalse(pred["calibration_valid"])

    def test_detect_and_overlay_numbered_corners(self):
        corners = c.detect(self.image(), 7, 5)
        self.assertEqual(len(corners), 35)
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            path = Path(directory) / "overlay.png"
            c.overlay(path, self.image(), corners, 7, 5)
            self.assertEqual(c.read_image(path, self.size).shape, (960, 1280, 3))

    def test_detect_perspective_image(self):
        transform = np.array([[.94, .12, 20], [.06, .98, 30], [.00008, .00013, 1.]])
        warped = cv2.warpPerspective(self.image(), transform, self.size, borderValue=(255, 255, 255))
        self.assertEqual(len(c.detect(warped, 7, 5)), 35)

    def test_reject_blank_wrong_count_occlusion(self):
        occluded = self.image()
        occluded[220:430, 285:480] = 127
        for image, cols in ((np.full_like(occluded, 255), 7), (self.image(), 10), (occluded, 7)):
            with self.subTest(cols=cols), self.assertRaisesRegex(ValueError, "INCOMPLETE_GRID"):
                c.detect(image, cols, 5)

    def test_reject_wrong_size_unreadable_and_preserve_file(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            p = Path(directory) / "ảnh.png"
            p.write_bytes(cv2.imencode(".png", self.image())[1].tobytes())
            with self.assertRaisesRegex(ValueError, "size mismatch"):
                c.read_image(p, (960, 720))
            p.write_bytes(b"not an image")
            with self.assertRaisesRegex(ValueError, "Unreadable"):
                c.read_image(p, self.size)
            with self.assertRaises(FileExistsError):
                c.write_json(p, {})
            self.assertEqual(p.read_bytes(), b"not an image")

    def test_projective_mapping_independent_ground_truth(self):
        model = self.model()
        mapped = c.project(self.control_px, model["homography_undistorted_px_to_board_mm"])
        np.testing.assert_allclose(mapped, self.controls, atol=1e-5)
        self.assertLess(model["fit_error_mm"]["maximum"], 1e-5)
        self.assertFalse(model["calibration_valid"])

    def test_simulation_never_becomes_real_valid(self):
        model = self.validated()
        self.assertTrue(model["validation"]["passed"])
        self.assertFalse(model["calibration_valid"])
        self.assertEqual(model["status"], "SIMULATION_ONLY")
        result = c.predict(model, self.control_px[4], self.size, "synthetic-setup")
        self.assertEqual(result["validity"], "SIMULATION_VALID")
        self.assertFalse(result["machine_ready"])

    def test_real_labeled_fixture_valid_board_only_branch(self):
        # Pure branch test, NOT a real calibration artifact or hardware evidence.
        model = self.model()
        model["source"] = model["lens"]["source"] = "REAL"
        model = self.validated(model)
        result = c.predict(model, self.control_px[4], self.size, "synthetic-setup")
        self.assertEqual(result["validity"], "VALID_BOARD_ONLY")
        self.assertTrue(result["calibration_valid"])
        self.assertFalse(result["machine_ready"])

    def test_missing_lens_blocks_validity(self):
        model = self.model(lens=False)
        model["source"] = "REAL"
        model = self.validated(model)
        self.assertEqual(model["status"], "DISTORTION_NOT_EVALUATED")
        self.assertFalse(c.predict(model, self.control_px[4], self.size, "synthetic-setup")["calibration_valid"])

    def test_failed_independent_error_gate(self):
        model = self.validated(controls=self.controls + [1, 0])
        self.assertEqual(model["status"], "VALIDATION_FAILED")
        self.assertAlmostEqual(model["validation"]["error_mm"]["rms"], 1., places=4)
        self.assertAlmostEqual(model["validation"]["error_mm"]["bias_xy"][0], -1., places=4)

    def test_missing_validation_and_outside_regions(self):
        model = self.model()
        result = c.predict(model, self.control_px[4], self.size, "synthetic-setup")
        self.assertIn("INDEPENDENT_VALIDATION_MISSING_OR_FAILED", result["reasons"])
        result = c.predict(model, [1000, 800], self.size, "synthetic-setup")
        self.assertIsNone(result["predicted_position_mm"])
        self.assertEqual(result["reasons"], ["OUTSIDE_FITTED_REGION"])
        model = self.validated()
        result = c.predict(model, self.raw[0], self.size, "synthetic-setup")
        self.assertIn("OUTSIDE_VALIDATED_REGION", result["reasons"])

    def test_image_setup_and_bad_pixel_rejected(self):
        for size, setup in (((640, 480), "synthetic-setup"), (self.size, "changed-focus")):
            result = c.predict(self.model(), self.control_px[4], size, setup)
            self.assertIsNone(result["predicted_position_mm"])
        for p in ([float("nan"), 1], [-1, 5], [1280, 20]):
            with self.assertRaises(ValueError):
                c.predict(self.model(), p, self.size, "synthetic-setup")

    def test_degenerate_geometry_and_horizon(self):
        for h in (np.zeros((3, 3)), [[1, 0, 0], [0, 1, 0], [0, 1, 0]]):
            with self.assertRaises(ValueError):
                c.project([[1, 2]], h)
        with self.assertRaisesRegex(ValueError, "horizon"):
            c.project([[0, 0]], [[1, 0, 1], [0, 1, 1], [1, 0, 0]])
        with self.assertRaises(ValueError):
            c.fit_plane([[x, 10] for x in range(35)], self.board, self.size,
                        "SIMULATION", "test", "test")

    def test_model_version_and_lens_mismatch(self):
        lens = deepcopy(self.lens)
        for key, value in (("source", "REAL"), ("setup_id", "other"), ("image_size_px", [640, 480])):
            other = deepcopy(lens)
            other[key] = value
            with self.assertRaises(ValueError):
                c.fit_plane(self.raw, self.board, self.size, "SIMULATION", "synthetic-setup", "test", other)
        model = self.model()
        model["schema_version"] = "future"
        with self.assertRaises(ValueError):
            c.check_model(model, "plane")

    def test_validation_rejects_fit_image_points_and_poor_spread(self):
        model = self.model()
        model["reference_image"] = {"sha256": "synthetic-validation-image"}
        with self.assertRaisesRegex(ValueError, "separate validation image"):
            self.validated(model)
        with self.assertRaisesRegex(ValueError, "differ from fitted"):
            self.validated(controls=self.board[:6])
        clustered = self.control_px * .1 + self.control_px.mean(axis=0) * .9
        with self.assertRaisesRegex(ValueError, "cover <50%"):
            c.validate_plane(self.model(), clustered, self.controls, rms_limit_mm=1, max_error_mm=2,
                             independent_note="test", frame_confirmed=True, validation_image_sha256="other")

    def test_validation_no_assertion_or_insufficient_controls(self):
        for confirmed, note, px, mm in ((False, "test", self.control_px, self.controls),
                                      (True, "", self.control_px, self.controls),
                                      (True, "test", self.control_px[:4], self.controls[:4])):
            with self.assertRaises(ValueError):
                c.validate_plane(self.model(), px, mm, rms_limit_mm=.1, max_error_mm=.2,
                                 independent_note=note, frame_confirmed=confirmed, validation_image_sha256="other")

    def test_lens_correction_on_distorted_points(self):
        lens = deepcopy(self.lens)
        lens["distortion_coefficients"] = [-.24, .07, .002, -.001, .01]
        k, d = c.lens_arrays(lens)
        normalized = (self.raw - [640, 480]) / [900, 910]
        xyz = np.column_stack((normalized, np.ones(len(normalized))))
        distorted = cv2.projectPoints(xyz, np.zeros(3), np.zeros(3), k, d)[0].reshape(-1, 2)
        np.testing.assert_allclose(c.undistort(distorted, lens), self.raw, atol=1e-6)
        model = c.fit_plane(distorted, self.board, self.size, "SIMULATION", "synthetic-setup", "test", lens)
        self.assertLess(model["fit_error_mm"]["maximum"], 1e-5)

    def intrinsic_views(self):
        k, d = c.lens_arrays(self.lens)
        xyz = np.column_stack((self.board, np.zeros(len(self.board)))).astype(np.float32)
        views = []
        for i in range(12):
            rv = np.array([-.3 + .11*(i % 4), -.22 + .15*(i // 4), .04*i])
            tv = np.array([-55 + 12*(i % 4), -35 + 14*(i // 4), 240 + 12*(i % 3)], dtype=float)
            views.append(cv2.projectPoints(xyz, rv, tv, k, d)[0].reshape(-1, 2))
        return views

    def test_multi_view_intrinsic_recovery(self):
        result = c.fit_intrinsics(self.intrinsic_views(), self.board, self.size,
                                  "SIMULATION", "synthetic-setup", .1)
        np.testing.assert_allclose(result["camera_matrix"], self.lens["camera_matrix"], atol=.1)
        self.assertLess(result["fit_rms_px"], .001)
        self.assertFalse(result["calibration_valid"])

    def test_changed_geometry_invalidates_previous_validation(self):
        model = self.validated()
        model["homography_undistorted_px_to_board_mm"][0][2] += 2
        result = c.predict(model, self.control_px[4], self.size, "synthetic-setup")
        self.assertIn("GEOMETRY_CHANGED_SINCE_VALIDATION", result["reasons"])
        self.assertEqual(result["validity"], "INVALID")

    def test_cli_multi_view_saved_images_intrinsics(self):
        from vision.calibration.__main__ import main
        k, d = c.lens_arrays(self.lens)
        boundary = np.array([[-10, -10, 0], [70, -10, 0], [70, 50, 0], [-10, 50, 0]], dtype=float)
        source_boundary = np.array([[180, 160], [620, 160], [620, 490], [180, 490]], dtype=np.float32)
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            folder = Path(directory)
            for i in range(12):
                rv = np.array([-.3 + .11*(i % 4), -.22 + .15*(i // 4), .04*i])
                tv = np.array([-55 + 12*(i % 4), -35 + 14*(i // 4), 240 + 12*(i % 3)], dtype=float)
                destination = cv2.projectPoints(boundary, rv, tv, k, d)[0].reshape(-1, 2).astype(np.float32)
                transform = cv2.getPerspectiveTransform(source_boundary, destination)
                image = cv2.warpPerspective(self.image(), transform, self.size, borderValue=(255, 255, 255))
                (folder / f"view-{i:02d}.png").write_bytes(cv2.imencode(".png", image)[1].tobytes())
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["intrinsics", "--cols", "7", "--rows", "5", "--square-mm", "10",
                             "--image-size", "1280", "960", "--source", "SIMULATION", "--setup-id", "synthetic-setup",
                             "--images", str(folder / "view-*.png"), "--max-rms-px", "1",
                             "--report", str(folder / "report.json"), "--output", str(folder / "lens.json")])
            self.assertEqual(code, 0, output.getvalue())
            model = c.load_model(folder / "lens.json", "intrinsics")
            self.assertGreaterEqual(sum(v["accepted"] for v in model["images"]), 8)
            self.assertLess(model["fit_rms_px"], 1.)

    def test_intrinsics_reject_too_few_duplicate_and_bad_error(self):
        views = self.intrinsic_views()
        for items in (views[:3], [views[0]] * 8):
            with self.assertRaises(ValueError):
                c.fit_intrinsics(items, self.board, self.size, "SIMULATION", "synthetic-setup", 1)
        noisy = [p + np.random.default_rng(i).normal(0, 2, p.shape).astype(np.float32) for i, p in enumerate(views)]
        with self.assertRaisesRegex(ValueError, "RMS exceeds"):
            c.fit_intrinsics(noisy, self.board, self.size, "SIMULATION", "synthetic-setup", .1)

    def test_cli_saved_image_plane_validate_predict_roundtrip(self):
        from vision.calibration.__main__ import main
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            folder = Path(directory)
            image = folder / "reference.png"
            image.write_bytes(cv2.imencode(".png", self.image())[1].tobytes())
            c.write_json(folder / "lens.json", self.lens)
            model_path = folder / "plane.json"
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["plane", "--cols", "7", "--rows", "5", "--square-mm", "10",
                             "--image-size", "1280", "960", "--source", "SIMULATION", "--setup-id", "synthetic-setup",
                             "--image", str(image), "--output", str(model_path), "--overlay", str(folder / "overlay.png"),
                             "--frame-note", "SYNTHETIC BOARD", "--intrinsics", str(folder / "lens.json")])
            self.assertEqual(code, 0, output.getvalue())
            model = c.load_model(model_path, "plane")
            # Geometric image ground truth; handle either detector ordering.
            physical_first = model["reference_pixels"][0]
            sign = 1 if physical_first[0] < 400 else -1
            expected_px = np.asarray(physical_first) + sign*self.controls*5.5
            # Detector subpixel origin only influences this CLI plumbing test.
            # Independent analytic projective accuracy is tested separately above.
            csv_path = folder / "controls.csv"
            csv_path.write_text("u,v,x_mm,y_mm\n" + "\n".join(
                ",".join(map(str, [*p, *mm])) for p, mm in zip(expected_px, self.controls)), encoding="utf-8")
            validation_image = self.image()
            validation_image[0, 0] = 127
            validation_path = folder / "validation.png"
            validation_path.write_bytes(cv2.imencode(".png", validation_image)[1].tobytes())
            validated_path = folder / "validated.json"
            with redirect_stdout(io.StringIO()):
                code = main(["validate", "--calibration", str(model_path), "--image", str(validation_path),
                             "--points", str(csv_path), "--rms-limit-mm", ".1", "--max-error-mm", ".2",
                             "--independent-note", "SYNTHETIC controls", "--frame-confirmed", "--output", str(validated_path)])
            self.assertEqual(code, 0)
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["predict", "--calibration", str(validated_path), "--pixel", *map(str, expected_px[4]),
                             "--image-size", "1280", "960", "--setup-id", "synthetic-setup"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue())["validity"], "SIMULATION_VALID")

    def test_cli_intrinsic_report_failure_and_no_overwrite(self):
        from vision.calibration.__main__ import main
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            folder = Path(directory)
            report = folder / "report.json"
            command = ["intrinsics", "--cols", "7", "--rows", "5", "--square-mm", "10",
                       "--image-size", "1280", "960", "--source", "SIMULATION", "--setup-id", "synthetic-setup",
                       "--images", str(folder / "missing.png"), "--max-rms-px", ".5",
                       "--report", str(report), "--output", str(folder / "intrinsics.json")]
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(command), 2)
            self.assertFalse(json.loads(report.read_text())["images"][0]["accepted"])
            before = report.read_bytes()
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(command), 2)
            self.assertEqual(before, report.read_bytes())


if __name__ == "__main__":
    unittest.main()
