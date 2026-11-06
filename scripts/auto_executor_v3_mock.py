"""Generate one isolated AUTO Executor v3 mock lifecycle. No PLC transport."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from core.atomic_status import atomic_write_json
from gateway.motion_job import MotionJobBuilder, MotionLifecycleLedger
from gateway.plc.auto_executor_v3 import BUILD_ID, normalize_executor_snapshot


ROOT = Path(__file__).resolve().parents[1]


def _id(name):
    return str(uuid5(NAMESPACE_URL, "blister-auto-executor-v3-mock/" + name))


def build_mock(output):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Refusing to overwrite an existing mock run")
    output.mkdir(parents=True)
    candidate = dict(job_id=_id("candidate-class2"), object_uid=_id("object-class2"),
        vision_session_id=_id("vision-session"), tracking_generation=_id("generation"),
        frame_id=120, capture_time={"utc": "2026-11-04T00:00:00Z"},
        clock_provenance={"processing_timestamp_utc": "2026-11-04T00:00:00.100000Z"},
        source="SIMULATED_TEST", raw_yolo_class="TEST_FIXTURE_MISSING")
    job = MotionJobBuilder().build(candidate,
        quality_result=dict(quality_valid=True, quality_label="MISSING", class_code=2,
            recipe_revision="SIMULATED-RECIPE-v3", recipe_approval_status="SIMULATED_TEST"),
        pick_target=dict(target_valid=True, calibration_valid=True, track_fresh=True,
            calibration_id="SIMULATED-CALIBRATION", calibration_version="v1",
            calibration_status="SIMULATED_TEST", world_coordinate_frame_id="SIMULATED_MACHINE",
            robot_tcp_xyz_mm=[100.0, 50.0, 10.0]),
        conveyor_shadow=dict(encoder_snapshot_valid=True, encoder_count_at_capture=12345,
            encoder_epoch=22), plc=dict(status="CONNECTED", readiness="READY"),
        executor_contract=dict(approved=True, source2_approved=True, version="v3",
                               build_id=BUILD_ID),
        tcp_tool_revision="SIMULATED-TOOL-v1", destination_box="BOX1",
        deadline_utc="2026-11-04T00:00:03Z",
        plc_identity=dict(epoch=22, lease=33, sequence=20261104), synthetic_fixture=True)
    ledger = MotionLifecycleLedger(output/"motion_lifecycle.jsonl")
    ledger.register(job)
    correlation = dict(epoch=22, lease=33, sequence=20261104)
    ledger.record_simulated(job, "RECEIVED", evidence={"correlation": correlation})
    ledger.record_test_event(job, "ACCEPTED_TEST",
        evidence={"correlation": correlation, "ack_valid": True})
    ledger.record_test_event(job, "EXECUTING_TEST", evidence={"correlation": correlation})
    ledger.record_test_event(job, "HOLD_TEST", evidence={"correlation": correlation,
                                                          "reason": "MOCK_HOLD"})
    ledger.record_test_event(job, "EXECUTING_TEST", evidence={"correlation": correlation})
    ledger.record_test_event(job, "DONE_TEST", evidence={"correlation": correlation,
        "motion_done": True, "pick_place_confirmed": True})
    boot_hold = normalize_executor_snapshot(d3703=0, d3180=900, d3181=900,
        d3182=310, d3184=0, m1302=0, m1305_m1309=[0]*5, m1319=0,
        d3910_d3914=[0]*5, source="OPERATOR_REPORTED_HARDWARE_FACTS")
    atomic_write_json(output/"mock_job.json", job)
    atomic_write_json(output/"boot_hold_310.json", boot_hold)
    summary = dict(schema_version="auto-executor-v3-mock-run/v1",
        provenance="SIMULATED_TEST", executor_contract="v3", build_id=BUILD_ID,
        job_id=job["motion_job_id"], candidate_id=job["candidate_job_id"],
        executor_class_code=job["executor_route"]["executor_class_code"],
        route=job["executor_route"]["route"], terminal_state=ledger.current[job["motion_job_id"]],
        event_count=len(ledger.events), historical_production_ledger_mutated=False,
        mailbox_sequence_1_reused=False, wire_crc32=job["plc"]["wire_crc32"],
        wire_contract_status=job["plc"]["wire_contract_status"],
        plc_write_performed=False, motion_performed=False, production_dispatch=False)
    atomic_write_json(output/"summary.json", summary)
    return summary


def main():
    stamp = datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ")
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path,
                        default=ROOT/".runtime/auto_executor_v3_mock"/stamp)
    args = parser.parse_args()
    print(json.dumps(build_mock(args.output), indent=2))


if __name__ == "__main__":
    main()
