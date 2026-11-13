r"""PHASE PLC-09A: Build PC-side detection jobs without touching PLC outputs.

Usage (Windows PowerShell):
    py .\phase09a_build_jobs.py --input .\phase09a_detections_demo.json

Input format:
{
  "frame_id": "cam-001", "camera_id": "basler_1", "detections": [
    {"class_name": "OK", "confidence": 0.95,
     "bbox_xyxy": [100, 110, 240, 220]}
  ]
}

This is a *data adapter*, not a PLC packet encoder. The project's actual v2
mailbox layout, coordinate calibration and encoder snapshot must be verified
before a real job can be sent for robot motion.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

MAX_QUEUE_CAPACITY = 4  # Observed cache capacity in Phase 08 Ladder


def finite_number(value):
    import math
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def make_jobs(payload):
    if not isinstance(payload, dict):
        raise ValueError("Root JSON must be an object")
    frame_id = payload.get("frame_id")
    if frame_id is None or not str(frame_id).strip():
        raise ValueError("frame_id required (unique per image)")
    camera_id = str(payload.get("camera_id", "camera_1"))
    detections = payload.get("detections")
    if not isinstance(detections, list):
        raise ValueError("detections must be a list")

    jobs = []
    for index, det in enumerate(detections):
        if not isinstance(det, dict):
            raise ValueError(f"detections[{index}] must be an object")
        label = det.get("class_name")
        score = det.get("confidence")
        bb = det.get("bbox_xyxy")
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"detections[{index}]: class_name required")
        if not finite_number(score) or not 0 <= score <= 1:
            raise ValueError(f"detections[{index}]: confidence must be between 0 and 1")
        if not isinstance(bb, list) or len(bb) != 4 or not all(map(finite_number, bb)):
            raise ValueError(f"detections[{index}]: bbox_xyxy must contain four numbers")
        x1, y1, x2, y2 = bb
        if x2 <= x1 or y2 <= y1:
            raise ValueError(f"detections[{index}]: invalid bbox corners")
        jobs.append({
            "job_id": f"{frame_id}:{index}",
            "camera_id": camera_id,
            "frame_id": str(frame_id),
            "class_name": label,
            "class_code": None,  # Fill only after confirming the project's class map
            "confidence": round(float(score), 6),
            "center_px": [round((x1 + x2) / 2, 3), round((y1 + y2) / 2, 3)],
            "bbox_xyxy": list(bb),
            "world_mm": None,  # Needs camera calibration, not raw pixel coordinates
            "encoder_count_at_capture": None,  # Needs synchronized encoder snapshot
            "protocol_seq": None,  # PC sender allocates sequence, epoch and lease
            "status": "WAITING_FOR_CALIBRATION_AND_PROTOCOL_MAPPER"
        })
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "origin": "DEMO_SAMPLE" if payload.get("demo_sample") else "DETECTIONS_FILE",
        "frame_id": str(frame_id),
        "queue_capacity_current": MAX_QUEUE_CAPACITY,
        "job_count": len(jobs),
        "queue_overflow": len(jobs) > MAX_QUEUE_CAPACITY,
        "jobs": jobs,
        "plc_write_performed": False,
        "motion_command_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(description="Phase 09A: detection -> job adapter, no PLC write")
    parser.add_argument("--input", required=True, help="Path to detections JSON")
    parser.add_argument("--output", default="phase09a_jobs.json", help="Path to generated jobs JSON")
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
    result = make_jobs(payload)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("PHASE 09A — CAMERA DETECTION -> PC JOBS")
    print(f"Frame ID: {result['frame_id']}, jobs: {result['job_count']}")
    for job in result["jobs"]:
        print(f"  {job['job_id']}: class={job['class_name']}, center_px={job['center_px']}")
    print(f"Queue overflow (> {MAX_QUEUE_CAPACITY}): {result['queue_overflow']}")
    print("World coordinates, encoder and PLC packet are NOT yet configured.")
    print("NO PLC WRITE / NO MOTION")
    print(f"Created: {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
