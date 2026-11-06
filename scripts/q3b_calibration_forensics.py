"""Recompute Q3B physical-control evidence without changing calibration validity.

This is an offline evidence reader.  It never opens a camera, connects to a PLC,
or writes a replacement calibration.  Alternative geometry fits are diagnostic
comparisons made on the existing six controls and must not be promoted as an
independent validation or calibration candidate.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from vision.calibration import controls
from vision.calibration import core as c


SCHEMA = "q3b-calibration-forensics/v1"


def _read_controls(path: Path) -> list[list[float]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != controls.HEADER:
            raise ValueError("CSV header must be u,v,x_mm,y_mm")
        rows = [[float(row[key]) for key in controls.HEADER] for row in reader]
    if len(rows) != 6:
        raise ValueError("Q3B evidence must contain exactly six physical controls")
    return rows


def _require_hash(path: Path, expected: str, label: str) -> str:
    actual = c.digest(path)
    if actual != expected:
        raise ValueError(f"{label} SHA256 mismatch: evidence changed")
    return actual


def _region(u: float, v: float, width: int, height: int) -> str:
    vertical = "TOP" if v < height / 2 else "BOTTOM"
    horizontal = "LEFT" if u < width / 2 else "RIGHT"
    return f"IMAGE_{vertical}_{horizontal}"


def _hypothesis(model: dict, raw: "c.np.ndarray", measured: "c.np.ndarray",
                reference_mm: "c.np.ndarray", name: str) -> dict:
    h, _ = c.cv2.findHomography(c.points(model["reference_pixels"]), reference_mm, method=0)
    predicted = c.project(raw, h)
    return {"name": name, "error_mm": c.errors(predicted, measured),
            "warning": "DIAGNOSTIC_ONLY_USES_EXISTING_VALIDATION_POINTS_FOR_COMPARISON"}


def analyze(calibration_path: str | Path, measurement_record_path: str | Path,
            controls_path: str | Path) -> dict:
    calibration_path = Path(calibration_path).resolve()
    measurement_record_path = Path(measurement_record_path).resolve()
    controls_path = Path(controls_path).resolve()
    model = c.load_model(calibration_path, "plane")
    record = json.loads(measurement_record_path.read_text(encoding="utf-8"))

    if record.get("schema_version") != "cam-cal-physical-controls/v1":
        raise ValueError("Unsupported physical-control record")
    for key in ("calibration_id", "setup_id", "image_size_px"):
        if record.get(key) != model.get(key):
            raise ValueError(f"Measurement/calibration {key} mismatch")
    hashes = {
        "calibration_sha256": _require_hash(calibration_path, record["calibration_sha256"], "calibration"),
        "controls_sha256": _require_hash(controls_path, record["points_sha256"], "controls"),
    }
    if c.geometry_fingerprint(model) != record.get("geometry_sha256"):
        raise ValueError("Calibration geometry fingerprint mismatch")

    validation_image = Path(record["image_path"])
    hashes["validation_image_sha256"] = _require_hash(
        validation_image, record["image_sha256"], "validation image")
    validation_pixels = c.read_image(validation_image, model["image_size_px"])
    rows = _read_controls(controls_path)
    checked, coverage = controls.check_rows(model, rows)
    values = c.np.asarray(checked, dtype=float)
    raw, measured = values[:, :2], values[:, 2:]
    corrected = c.undistort(raw, model["lens"])
    predicted = c.project(corrected, model["homography_undistorted_px_to_board_mm"])
    delta = predicted - measured
    error = c.errors(predicted, measured)
    width, height = model["image_size_px"]
    points = []
    for index, (pixel, expected, estimate, residual, distance) in enumerate(
            zip(raw, measured, predicted, delta, error["per_point"]), 1):
        points.append({
            "point_id": f"P{index}", "pixel_uv": pixel.tolist(),
            "expected_board_xy_mm": expected.tolist(),
            "predicted_board_xy_mm": estimate.tolist(),
            "error_xy_mm": residual.tolist(), "euclidean_error_mm": distance,
            "image_region": _region(pixel[0], pixel[1], width, height),
        })

    # A six-parameter affine trend can reveal a gross scale/axis mistake.  It is
    # diagnostic only: these six controls remain validation data, never fit data.
    design = c.np.column_stack((measured, c.np.ones(len(measured))))
    affine_coefficients = c.np.linalg.lstsq(design, predicted, rcond=None)[0]
    affine_matrix = affine_coefficients[:2].T
    affine_offset = affine_coefficients[2]
    affine_fit = design @ affine_coefficients
    loo = []
    for omitted in range(len(measured)):
        keep = c.np.arange(len(measured)) != omitted
        coefficients = c.np.linalg.lstsq(design[keep], predicted[keep], rcond=None)[0]
        estimate = design[omitted] @ coefficients
        loo.append(float(c.np.linalg.norm(estimate - predicted[omitted])))

    board = model.get("checkerboard") or {}
    cols, rows_count = board.get("inner_cols"), board.get("inner_rows")
    pitch_x, pitch_y = board.get("cell_width_mm"), board.get("cell_height_mm")
    if not all(isinstance(v, (int, float)) for v in (cols, rows_count, pitch_x, pitch_y)):
        raise ValueError("Missing checkerboard geometry metadata")
    expected_reference = c.grid(int(cols), int(rows_count),
                                cell_width_mm=float(pitch_x), cell_height_mm=float(pitch_y))
    reference_mm = c.points(model["reference_mm"])
    geometry_consistent = bool(c.np.allclose(reference_mm, expected_reference, atol=1e-12))

    hypotheses = [
        _hypothesis(model, raw, measured, reference_mm, "RECORDED_6X7_MM"),
        _hypothesis(model, raw, measured,
                    c.grid(int(cols), int(rows_count), cell_width_mm=float(pitch_y),
                           cell_height_mm=float(pitch_x)), "SWAPPED_PITCH_7X6_MM"),
        _hypothesis(model, raw, measured, reference_mm * [cols / (cols - 1), rows_count / (rows_count - 1)],
                    "INNER_CORNER_COUNT_USED_AS_INTERVAL_COUNT"),
    ]

    reference_evidence = model.get("reference_image") or {}
    reference_path = Path(reference_evidence.get("path", ""))
    reference_check = {"available": False}
    if reference_path.is_file() and reference_evidence.get("sha256"):
        hashes["reference_image_sha256"] = _require_hash(
            reference_path, reference_evidence["sha256"], "reference image")
        reference_pixels_image = c.read_image(reference_path, model["image_size_px"])
        reference_check = {"available": True, "image_size_matches": True}
        try:
            detected = c.detect(reference_pixels_image, int(cols), int(rows_count))
            stored = c.points(model["reference_pixels"])
            direct = c.np.linalg.norm(detected - stored, axis=1)
            reversed_order = c.np.linalg.norm(detected[::-1] - stored, axis=1)
            comparison = direct if direct.mean() <= reversed_order.mean() else reversed_order
            reference_check.update(detector_replay="PASS", ordering=(
                "DIRECT" if comparison is direct else "REVERSED_180"),
                detector_delta_px={"rms": float(c.np.sqrt(c.np.mean(comparison ** 2))),
                                   "maximum": float(comparison.max())})
        except (ValueError, c.cv2.error) as exc:
            reference_check.update(detector_replay="NOT_VERIFIED", reason=str(exc))
        difference = c.cv2.absdiff(reference_pixels_image, validation_pixels)
        reference_check["validation_image_difference"] = {
            "mean_abs_intensity": float(difference.mean()),
            "maximum_abs_intensity": int(difference.max()),
            "changed_sample_fraction": float(c.np.count_nonzero(difference) / difference.size),
            "interpretation": "SEPARATE_BYTES_ONLY_NOT_INDEPENDENT_METROLOGY_PROOF",
        }

    return {
        "schema_version": SCHEMA,
        "status": "FORENSIC_ONLY_NOT_CALIBRATION_ACCEPTANCE",
        "calibration_id": model["calibration_id"], "setup_id": model["setup_id"],
        "source": model["source"], "image_size_px": model["image_size_px"],
        "calibration_status": model["status"], "calibration_valid": False,
        "machine_ready": False, "eligible_for_motion": False, "plc_write_enabled": False,
        "hashes": hashes,
        "checkerboard": {
            "inner_corners": [int(cols), int(rows_count)],
            "squares": [int(cols) + 1, int(rows_count) + 1],
            "pitch_xy_mm": [float(pitch_x), float(pitch_y)],
            "corner_grid_span_mm": [(int(cols) - 1) * float(pitch_x),
                                    (int(rows_count) - 1) * float(pitch_y)],
            "metadata_matches_reference_mm": geometry_consistent,
        },
        "coordinate_pipeline": {
            "input": "SAVED_IMAGE_PIXELS_1280X960", "roi_offset_px": None,
            "roi_offset_status": "NOT_RECORDED_IN_CALIBRATION_ARTIFACT",
            "software_resize": False, "lens_correction": model.get("distortion_status"),
            "frame_id": model["frame_id"], "units": model["units"],
            "frame_note": model["frame_note"],
        },
        "measurement": {
            "instrument": record.get("instrument"), "resolution_mm": record.get("resolution_mm"),
            "uncertainty_mm": record.get("uncertainty_mm"),
            "tolerances_confirmed": record.get("tolerances_confirmed"),
            "rms_limit_mm": record.get("rms_limit_mm"), "max_error_mm": record.get("max_error_mm"),
            "coverage_fraction": coverage, "points": points, "error_mm": error,
            "bias_removed_rms_mm": float(c.np.sqrt(c.np.mean(c.np.sum(
                (delta - delta.mean(axis=0)) ** 2, axis=1)))),
        },
        "systematic_diagnostics": {
            "affine_measured_to_predicted": {"matrix": affine_matrix.tolist(),
                                               "offset_mm": affine_offset.tolist(),
                                               "singular_values": c.np.linalg.svd(affine_matrix)[1].tolist(),
                                               "fit_error_mm": c.errors(affine_fit, predicted),
                                               "leave_one_out_prediction_error_mm": loo,
                                               "warning": "USES_ALL_SIX_VALIDATION_POINTS_NOT_A_CANDIDATE"},
            "metadata_hypotheses": hypotheses,
        },
        "reference_replay": reference_check,
        "root_cause": "NOT_VERIFIED",
        "proven_blockers": [
            "DISTORTION_NOT_EVALUATED", "NO_APPROVED_RMS_OR_MAX_TOLERANCE",
            "MEASUREMENT_RESOLUTION_1MM_UNCERTAINTY_0_5MM",
            "OLD_INTRINSICS_CANDIDATE_NOT_ACCEPTED_FOR_THIS_PLANE",
            "BOARD_TO_MACHINE_AND_TCP_NOT_AVAILABLE",
        ],
        "decision": "PHYSICAL_RECAPTURE_AND_HIGHER_PRECISION_REMEASUREMENT_REQUIRED",
        "candidate_created": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Q3B offline calibration forensic audit; never hardware")
    parser.add_argument("--calibration", required=True)
    parser.add_argument("--measurement-record", required=True)
    parser.add_argument("--controls", required=True)
    parser.add_argument("--output", required=True, help="New JSON path; existing evidence is never overwritten")
    args = parser.parse_args(argv)
    output = Path(args.output)
    if output.exists():
        raise ValueError("Choose a new output path; forensic evidence is immutable")
    result = analyze(args.calibration, args.measurement_record, args.controls)
    c.write_json(output, result)
    print(json.dumps({"status": result["status"], "root_cause": result["root_cause"],
                      "decision": result["decision"], "output": str(output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
