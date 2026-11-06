"""Offline P1 regression: malformed artifacts, point collection, physical metrics.

Only synthetic temporary images/measurements; never machine or database access.
"""
from copy import deepcopy
from contextlib import redirect_stdout
import csv
import io
from pathlib import Path
import tempfile
import unittest

try:
    import cv2
    import numpy as np
    from vision.calibration import core as c, controls
except ImportError:
    cv2 = None


@unittest.skipIf(cv2 is None, "Use Vision Python with OpenCV/NumPy")
class P1Tests(unittest.TestCase):
    def setUp(self):
        self.size = (1280, 960)
        self.board = c.grid(7, 5, 10)
        self.h = np.array([[6.2, .4, 240], [.3, 6.6, 190], [.0008, .0003, 1.]])
        self.raw = c.project(self.board, self.h)
        self.model = c.fit_plane(self.raw, self.board, self.size, "SIMULATION", "p1-test", "SYNTHETIC frame", None)
        self.mm = np.array([[2, 2], [58, 2], [58, 38], [2, 38], [27, 13], [43, 29]], float)
        self.px = c.project(self.mm, self.h)
        self.rows = np.column_stack((self.px, self.mm)).tolist()
        self.evidence = dict(instrument="SYNTHETIC fixture", resolution_mm=.01, uncertainty_mm=.02,
                             frame_note="SYNTHETIC frame", setup_note="SYNTHETIC setup", frame_confirmed=True,
                             setup_confirmed=True, same_plane_confirmed=True, tolerances_confirmed=False,
                             rms_limit_mm="", max_error_mm="")

    def files(self, folder):
        p = Path(folder); model_path = p / "plane.json"; image_path = p / "validation.bmp"
        c.write_json(model_path, self.model)
        image_path.write_bytes(cv2.imencode(".bmp", np.full((960, 1280, 3), 127, np.uint8))[1].tobytes())
        return model_path, image_path

    def test_reject_missing_unknown_or_contradictory_status(self):
        changes = [{"status": None}, {"status": "INVALID"}, {"status": "FUTURE"},
                   {"calibration_valid": "false"}, {"machine_ready": True},
                   {"calibration_valid": True}, {"calibration_valid": True, "status": "VALIDATED_BOARD_ONLY"}]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                c.check_model(dict(self.model, **change), "plane")
        with self.assertRaises(ValueError): c.check_model([], "plane")

    def test_reload_rejects_singular_nonfinite_and_horizon_roi(self):
        for h in [np.zeros((3, 3)), np.eye(3)*float("nan"), np.array([[1, 0, 0], [0, 1, 0], [1, 0, -400]])]:
            broken = deepcopy(self.model); broken["homography_undistorted_px_to_board_mm"] = h.tolist()
            with self.assertRaises(ValueError): c.check_model(broken, "plane")

    def test_unvalidated_raw_mapping_reloads_but_never_valid(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as d:
            path, _ = self.files(d); model = c.load_model(path, "plane")
            result = c.predict(model, self.px[4], self.size, "p1-test")
            np.testing.assert_allclose(result["predicted_position_mm"], self.mm[4], atol=1e-5)
            self.assertEqual(result["validity"], "INVALID")
            self.assertIsNone(c.predict(model, self.px[4], (640, 480), "p1-test")["predicted_position_mm"])
            self.assertIsNone(c.predict(model, [1200, 900], self.size, "p1-test")["predicted_position_mm"])

    def test_template_blanks_and_zoom_mapping(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as d:
            p = Path(d) / "controls.csv"; p.write_text("u,v,x_mm,y_mm\n"+",,,\n"*6)
            self.assertEqual(controls.read_template(p), [[""]*4 for _ in range(6)])
            p.write_text("u,v,x_mm,y_mm\n0,0,0,0\n")
            with self.assertRaises(ValueError): controls.read_template(p)
        self.assertEqual(controls.canvas_to_pixel(200, 150, (640, 480), self.size), [400, 300])
        self.assertEqual(controls.canvas_to_pixel(800, 600, (2560, 1920), self.size), [400, 300])
        with self.assertRaises(ValueError): controls.canvas_to_pixel(640, 1, (640, 480), self.size)

    def test_no_blank_nonfinite_duplicate_clustered_or_fit_controls(self):
        bad = [[['']*4 for _ in range(6)], [[float('nan'), *self.rows[0][1:]], *self.rows[1:]],
               [self.rows[0]]*6, np.column_stack((self.px, self.board[:6])).tolist()]
        cluster = self.px*.1 + self.px.mean(axis=0)*.9
        bad += [np.column_stack((cluster, self.mm)).tolist()]
        for rows in bad:
            with self.subTest(rows=rows), self.assertRaises(ValueError): controls.check_rows(self.model, rows)
        values, coverage = controls.check_rows(self.model, self.rows)
        self.assertGreater(coverage, .5); np.testing.assert_allclose(values, self.rows)

    def test_inputs_reject_wrong_image_size_setup_and_fit_image(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as d:
            path, image = self.files(d)
            for size, setup in [((640, 480), "p1-test"), (self.size, "other")]:
                with self.assertRaises(ValueError): controls.load_inputs(path, image, setup, size)
            other = deepcopy(self.model); other['reference_image'] = dict(sha256=c.digest(image))
            target = Path(d)/'with-reference.json'; c.write_json(target, other)
            with self.assertRaisesRegex(ValueError, "separate validation"):
                controls.load_inputs(target, image, 'p1-test', self.size)

    def test_save_keeps_measurements_no_prediction_and_no_overwrite(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as d:
            path, image = self.files(d); target = Path(d)/'session'
            # Deliberate measurement bias is preserved; collection must not replace it using H.
            rows = np.column_stack((self.px, self.mm+[.7, -.2])).tolist()
            result = controls.save_controls(target, path, image, self.model, c.digest(image), rows, self.evidence)
            with (target/'physical-controls.csv').open() as stream: saved = list(csv.reader(stream))
            np.testing.assert_allclose(np.asarray(saved[1:], float), rows)
            self.assertEqual(result['p1_status'], 'NOT_ACCEPTED'); self.assertIsNone(result['rms_limit_mm'])
            self.assertEqual(result['calibration_sha256'], c.digest(path))
            self.assertFalse(result['calibration_valid']); self.assertFalse(result['machine_ready'])
            with self.assertRaises(FileExistsError): controls.save_controls(target, path, image, self.model, c.digest(image), rows, self.evidence)

    def test_missing_evidence_or_tolerance_confirmation_blocks_save(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as d:
            path, image = self.files(d)
            for change in [dict(frame_note=''), dict(same_plane_confirmed=False), dict(resolution_mm=0),
                           dict(uncertainty_mm=''), dict(rms_limit_mm=.1, max_error_mm=.2),
                           dict(tolerances_confirmed=True)]:
                evidence = dict(self.evidence, **change)
                with self.subTest(change=change), self.assertRaises((ValueError, TypeError)):
                    controls.save_controls(Path(d)/'not-created', path, image, self.model, c.digest(image), self.rows, evidence)
                self.assertFalse((Path(d)/'not-created').exists())

    def test_changed_image_blocks_stale_measurement_session(self):
        with tempfile.TemporaryDirectory(dir=".runtime") as d:
            path, image = self.files(d); old = c.digest(image); image.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'changed'):
                controls.save_controls(Path(d)/'not-created', path, image, self.model, old, self.rows, self.evidence)

    def test_physical_metrics_regions_do_not_promote_raw_mapping(self):
        # Source remains SIMULATION; no fabricated REAL evidence.
        result = c.validate_plane(self.model, self.px, self.mm+[.3, -.4], rms_limit_mm=.6, max_error_mm=.6,
                                  independent_note='SYNTHETIC fixture', frame_confirmed=True, validation_image_sha256='synthetic-other')
        stats = result['validation']['error_mm']
        self.assertAlmostEqual(stats['rms'], .5, places=4)
        np.testing.assert_allclose(stats['rms_xy'], [.3, .4], atol=1e-5)
        np.testing.assert_allclose(stats['bias_xy'], [-.3, .4], atol=1e-5)
        self.assertEqual(sum(r['count'] for r in result['validation']['regions']), 6)
        self.assertFalse(result['calibration_valid']); self.assertFalse(result['machine_ready'])

    def test_collect_cli_rejects_missing_image_without_gui(self):
        from vision.calibration.__main__ import main
        with tempfile.TemporaryDirectory(dir=".runtime") as d:
            path, _ = self.files(d); output = io.StringIO()
            with redirect_stdout(output):
                result = main(['collect-controls', '--calibration', str(path), '--image', str(Path(d)/'missing.bmp'),
                               '--image-size', '1280', '960', '--setup-id', 'p1-test', '--output', str(Path(d)/'new')])
            self.assertEqual(result, 2); self.assertFalse((Path(d)/'new').exists())


if __name__ == '__main__':
    unittest.main()
