"""Offline-only tests for Q3B evidence recomputation."""
import json
from pathlib import Path
import tempfile
import unittest

try:
    import cv2
    import numpy as np
    from scripts.q3b_calibration_forensics import analyze
    from vision.calibration import core as c
except ImportError:
    cv2 = None


@unittest.skipIf(cv2 is None, "Use Vision Python with OpenCV/NumPy")
class Q3BForensicsTests(unittest.TestCase):
    def fixture(self, folder: Path):
        size = (1280, 960)
        board = c.grid(7, 5, 10)
        transform = np.array([[6.2, .4, 240], [.3, 6.6, 190], [.0008, .0003, 1.]])
        reference_pixels = c.project(board, transform)
        model = c.fit_plane(reference_pixels, board, size, "REAL", "q3b-test",
                            "SYNTHETIC origin and axes", None)
        model["checkerboard"] = {"inner_cols": 7, "inner_rows": 5,
                                  "cell_width_mm": 10., "cell_height_mm": 10.,
                                  "corner_grid_span_mm": [60., 40.]}
        reference_image = folder / "reference.bmp"
        validation_image = folder / "validation.bmp"
        image = np.full((960, 1280, 3), 127, np.uint8)
        reference_image.write_bytes(cv2.imencode(".bmp", image)[1].tobytes())
        image[0, 0] = 126
        validation_image.write_bytes(cv2.imencode(".bmp", image)[1].tobytes())
        model["reference_image"] = {"path": str(reference_image.resolve()),
                                    "sha256": c.digest(reference_image)}
        calibration = folder / "plane.json"
        c.write_json(calibration, model)
        measured = np.array([[2, 2], [58, 2], [58, 38], [2, 38], [27, 13], [43, 29]], float)
        pixels = c.project(measured, transform)
        controls = folder / "controls.csv"
        controls.write_text("u,v,x_mm,y_mm\n" + "\n".join(
            ",".join(map(str, [*px, *mm])) for px, mm in zip(pixels, measured)), encoding="utf-8")
        record = {
            "schema_version": "cam-cal-physical-controls/v1", "calibration_id": model["calibration_id"],
            "setup_id": model["setup_id"], "image_size_px": list(size),
            "calibration_sha256": c.digest(calibration), "points_sha256": c.digest(controls),
            "geometry_sha256": c.geometry_fingerprint(model), "image_path": str(validation_image.resolve()),
            "image_sha256": c.digest(validation_image), "instrument": "SYNTHETIC",
            "resolution_mm": .01, "uncertainty_mm": .02, "tolerances_confirmed": False,
            "rms_limit_mm": None, "max_error_mm": None,
        }
        record_path = folder / "record.json"
        record_path.write_text(json.dumps(record), encoding="utf-8")
        return calibration, record_path, controls

    def test_recomputes_controls_but_never_promotes_calibration(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            paths = self.fixture(Path(directory))
            result = analyze(*paths)
        self.assertEqual(result["measurement"]["error_mm"]["count"], 6)
        self.assertLess(result["measurement"]["error_mm"]["maximum"], 2e-6)
        self.assertTrue(result["checkerboard"]["metadata_matches_reference_mm"])
        self.assertEqual(result["root_cause"], "NOT_VERIFIED")
        self.assertFalse(result["calibration_valid"])
        self.assertFalse(result["eligible_for_motion"])
        self.assertFalse(result["plc_write_enabled"])
        self.assertFalse(result["candidate_created"])

    def test_hash_change_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            calibration, record, points = self.fixture(Path(directory))
            points.write_text(points.read_text() + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                analyze(calibration, record, points)

    def test_incorrect_checkerboard_metadata_is_reported(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as directory:
            folder = Path(directory)
            calibration, record, points = self.fixture(folder)
            model = json.loads(calibration.read_text())
            model["checkerboard"]["cell_width_mm"] = 9
            calibration.unlink()
            c.write_json(calibration, model)
            evidence = json.loads(record.read_text())
            evidence["calibration_sha256"] = c.digest(calibration)
            evidence["geometry_sha256"] = c.geometry_fingerprint(model)
            record.write_text(json.dumps(evidence), encoding="utf-8")
            result = analyze(calibration, record, points)
        self.assertFalse(result["checkerboard"]["metadata_matches_reference_mm"])


if __name__ == "__main__":
    unittest.main()
