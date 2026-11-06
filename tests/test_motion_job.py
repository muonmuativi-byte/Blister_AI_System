import json
from pathlib import Path
import unittest
from uuid import uuid4

from gateway.motion_job import (MotionJobBuilder, MotionLifecycleLedger,
                                SCHEMA_VERSION, motion_job_id)
from gateway.plc.auto_executor_v3 import BUILD_ID


def candidate(source="REAL_LIVE"):
    return dict(job_id=str(uuid4()), object_uid=str(uuid4()),
                vision_session_id=str(uuid4()), tracking_generation=str(uuid4()),
                frame_id=42, capture_time={"utc": "2026-11-03T00:00:00Z"},
                clock_provenance={"processing_timestamp_utc": "2026-11-03T00:00:00Z"},
                source=source, raw_yolo_class="blister_full")


def synthetic_job():
    c = candidate("SIMULATED_TEST")
    return MotionJobBuilder().build(c,
        quality_result=dict(quality_valid=True, quality_label="MISSING", class_code=2,
                            recipe_revision="SYNTHETIC-RECIPE",
                            recipe_approval_status="SIMULATED_TEST"),
        pick_target=dict(target_valid=True, calibration_valid=True, track_fresh=True,
                         calibration_id="SYNTHETIC-CAL", calibration_version="v1",
                         calibration_status="SYNTHETIC_VALID",
                         world_coordinate_frame_id="SYNTHETIC_MACHINE",
                         robot_tcp_xyz_mm=[100.0, 50.0, 10.0]),
        conveyor_shadow=dict(encoder_snapshot_valid=True, encoder_count_at_capture=123,
                             encoder_epoch=7),
        plc=dict(status="CONNECTED", readiness="READY"),
        executor_contract=dict(approved=True, source2_approved=True, version="v3",
                               build_id=BUILD_ID),
        tcp_tool_revision="SYNTHETIC-TOOL/v1", destination_box="BOX1",
        deadline_utc="2026-11-03T00:00:02Z",
        plc_identity=dict(epoch=7, lease=9, sequence=11), synthetic_fixture=True)


def audit_path():
    root = Path(".runtime/motion-job-tests") / uuid4().hex
    root.mkdir(parents=True, exist_ok=False)
    return root / "motion.jsonl"


class MotionJobTests(unittest.TestCase):
    def test_real_candidate_is_versioned_null_and_fail_closed(self):
        c = candidate()
        job = MotionJobBuilder().build(c)
        self.assertEqual(job["schema_version"], SCHEMA_VERSION)
        self.assertEqual(job["motion_job_id"], motion_job_id(c))
        self.assertEqual(job["lifecycle_state"], "REJECTED")
        self.assertEqual(job["integration_state"], "WAITING_FOR_PLC_EXECUTOR")
        self.assertIsNone(job["target"]["x_mm"])
        self.assertIn("CALIBRATION_NOT_VALIDATED", job["validation"]["reasons"])
        self.assertIn("ENCODER_AT_CAPTURE_NOT_VALID", job["validation"]["reasons"])
        self.assertIn("PLC_EXECUTOR_CONTRACT_NOT_APPROVED", job["validation"]["reasons"])
        for key in ("plc_write_enabled", "plc_write_performed", "motion_command_created",
                    "motion_performed", "production_dispatch_enabled", "source2_enabled"):
            self.assertIs(job[key], False)

    def test_serialization_identity_and_dedup_survive_restart(self):
        job = synthetic_job()
        json.loads(json.dumps(job, allow_nan=False))
        path = audit_path(); ledger = MotionLifecycleLedger(path)
        self.assertEqual(ledger.register(job)["state"], "VALIDATED")
        self.assertEqual(ledger.register(job)["status"], "DUPLICATE_MOTION_JOB")
        restarted = MotionLifecycleLedger(path)
        self.assertEqual(restarted.current[job["motion_job_id"]], "VALIDATED")
        changed = dict(job); changed["destination_box"] = "OTHER"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            restarted.register(changed)

    def test_ack_executing_and_done_are_distinct_evidence(self):
        job = synthetic_job(); correlation = dict(epoch=7, lease=9, sequence=11)
        ledger = MotionLifecycleLedger(audit_path()); ledger.register(job)
        ledger.record_simulated(job, "RECEIVED", evidence={"correlation": correlation})
        ledger.record_simulated(job, "ACCEPTED",
                                evidence={"correlation": correlation, "ack_valid": True})
        self.assertEqual(ledger.current[job["motion_job_id"]], "ACCEPTED")
        with self.assertRaisesRegex(ValueError, "Invalid motion lifecycle"):
            ledger.record_simulated(job, "DONE", evidence={"correlation": correlation,
                "ack_valid": True, "motion_done": True, "pick_place_confirmed": True})
        ledger.record_simulated(job, "EXECUTING", evidence={"correlation": correlation})
        with self.assertRaisesRegex(ValueError, "DONE requires"):
            ledger.record_simulated(job, "DONE", evidence={"correlation": correlation,
                "motion_done": True, "pick_place_confirmed": False})
        ledger.record_simulated(job, "DONE", evidence={"correlation": correlation,
            "motion_done": True, "pick_place_confirmed": True})
        self.assertEqual(ledger.current[job["motion_job_id"]], "DONE")

    def test_epoch_change_and_real_source_simulation_are_rejected(self):
        job = synthetic_job()
        ledger = MotionLifecycleLedger(audit_path()); ledger.register(job)
        with self.assertRaisesRegex(ValueError, "does not correlate"):
            ledger.record_simulated(job, "RECEIVED",
                evidence={"correlation": dict(epoch=8, lease=9, sequence=11)})
        real = MotionJobBuilder().build(candidate())
        with self.assertRaises(PermissionError):
            ledger.record_simulated(real, "RECEIVED", evidence={})

    def test_timeout_uncertain_restart_never_implies_resend_or_done(self):
        job = synthetic_job()
        path = audit_path(); ledger = MotionLifecycleLedger(path); ledger.register(job)
        row = ledger.record_simulated(job, "UNCERTAIN", evidence={"reason": "ACK_TIMEOUT"})
        self.assertFalse(row["automatic_resend"])
        restarted = MotionLifecycleLedger(path)
        self.assertEqual(restarted.current[job["motion_job_id"]], "UNCERTAIN")
        self.assertNotEqual(restarted.current[job["motion_job_id"]], "DONE")

    def test_partial_ledger_is_detected(self):
        path = audit_path(); path.write_text('{"partial":', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "partial JSONL"):
            MotionLifecycleLedger(path)


if __name__ == "__main__":
    unittest.main()
