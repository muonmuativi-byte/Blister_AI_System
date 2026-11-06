from pathlib import Path
import unittest
from uuid import uuid4

from gateway.motion_job import MotionJobBuilder, MotionLifecycleLedger
from gateway.plc.auto_executor_v3 import (BUILD_ID, CLASS_MAPPING_REVISION,
    map_quality_to_executor, normalize_executor_snapshot, decode_build_words,
    decode_status_words, correlate_terminal_snapshot, classify_job_telemetry)


def quality(label, code, approval="APPROVED"):
    return dict(quality_label=label, class_code=code, quality_valid=label != "UNKNOWN",
                recipe_revision="R1", recipe_approval_status=approval)


def candidate(suffix="1"):
    return dict(job_id=str(uuid4()), object_uid=str(uuid4()),
                vision_session_id=str(uuid4()), tracking_generation=str(uuid4()),
                frame_id=10, capture_time={"utc": "2026-11-04T00:00:00Z"},
                clock_provenance={"processing_timestamp_utc": "2026-11-04T00:00:01Z"},
                source="SIMULATED_TEST", raw_yolo_class="TEST_FIXTURE_" + suffix)


def build(label="MISSING", code=2, *, readiness="READY", approval="SIMULATED_TEST"):
    pick = label != "OK"
    return MotionJobBuilder().build(candidate(), quality_result=quality(label, code, approval),
        pick_target=(dict(target_valid=True, calibration_valid=True, track_fresh=True,
            calibration_id="SIM-CAL", calibration_version="v1",
            calibration_status="SIMULATED_TEST", world_coordinate_frame_id="SIM-MACHINE",
            robot_tcp_xyz_mm=[1.0, 2.0, 3.0]) if pick else {}),
        conveyor_shadow=(dict(encoder_snapshot_valid=True, encoder_count_at_capture=10,
            encoder_epoch=3) if pick else {}), plc=dict(status="CONNECTED", readiness=readiness),
        executor_contract=dict(approved=True, source2_approved=True, version="v3",
                               build_id=BUILD_ID),
        tcp_tool_revision="SIM-TOOL" if pick else None,
        destination_box=map_quality_to_executor(quality(label, code, approval)).get("route"),
        deadline_utc="2026-11-04T00:00:03Z",
        plc_identity=dict(epoch=3, lease=4, sequence=5), synthetic_fixture=True)


class AutoExecutorV3Tests(unittest.TestCase):
    def test_build_word_order_and_state125_never_done(self):
        words=[0]*84; words[0]=3; words[1]=BUILD_ID & 0xffff; words[2]=BUILD_ID >> 16
        words[3]=125; words[8:16]=[1,0,2,0,3,0,4,0]; words[16]=2; words[20]=0xB116
        status=decode_status_words(words)
        self.assertEqual(decode_build_words(words[1],words[2]),20261105)
        self.assertTrue(status['snapshot_valid'])
        terminal=correlate_terminal_snapshot(status,[0]*70,seqlock_before=2,seqlock_after=2)
        self.assertEqual(terminal['state'],'MOTION_ONLY_HOLD_125')
        self.assertFalse(terminal['physical_done'])

    def test_wrong_build_and_torn_terminal_block(self):
        words=[0]*84; words[0]=3; words[1]=20261104 & 0xffff; words[2]=20261104 >> 16
        words[16]=2
        status=decode_status_words(words)
        self.assertFalse(status['snapshot_valid'])
        self.assertIn('EXECUTOR_BUILD_MISMATCH',status['reason_codes'])
        result=correlate_terminal_snapshot(status,[0]*70,seqlock_before=2,seqlock_after=4)
        self.assertEqual(result['state'],'UNCERTAIN')

    def test_ack_and_state125_are_never_physical_done(self):
        self.assertEqual(classify_job_telemetry(sent=True,ack_correlated=False),'SENT')
        self.assertEqual(classify_job_telemetry(sent=True,ack_correlated=True),'ACKNOWLEDGED')
        self.assertEqual(classify_job_telemetry(sent=True,ack_correlated=True,
                         executor_status={'executor_state':125}),'MOTION_ONLY_HOLD_125')
        self.assertEqual(classify_job_telemetry(sent=True,ack_correlated=True,
                         executor_status={'executor_state':900}),'FAULT')

    def test_locked_mapping_separates_quality_and_executor_numeric_codes(self):
        expected = {"OK": (1, 1, "PASS_THROUGH", False),
                    "MISSING": (2, 2, "BOX1", True),
                    "WRONG_MODEL": (4, 3, "BOX2", True),
                    "BROKEN": (3, 4, "BOX3", True)}
        for label, (quality_code, executor_code, route, pick) in expected.items():
            row = map_quality_to_executor(quality(label, quality_code))
            self.assertEqual(row["mapping_revision"], CLASS_MAPPING_REVISION)
            self.assertEqual((row["quality_class_code"], row["executor_class_code"],
                              row["route"], row["pick_required"]),
                             (quality_code, executor_code, route, pick))

    def test_unknown_unapproved_and_raw_detector_label_are_blocked(self):
        self.assertFalse(map_quality_to_executor(quality("UNKNOWN", 0))["valid"])
        self.assertEqual(map_quality_to_executor(quality("BROKEN", 3, "PROPOSED"))["reason"],
                         "PRODUCT_RECIPE_NOT_APPROVED")
        raw = dict(quality_label="pocket_wrong", class_code=3, quality_valid=True,
                   recipe_approval_status="APPROVED")
        self.assertFalse(map_quality_to_executor(raw)["valid"])
        conflict = map_quality_to_executor(quality("BROKEN", 4))
        self.assertEqual(conflict["reason"], "QUALITY_LABEL_CODE_CONFLICT")

    def test_class_one_passes_without_pick_target(self):
        job = build("OK", 1)
        self.assertTrue(job["validation"]["valid"])
        self.assertEqual(job["executor_route"]["route"], "PASS_THROUGH")
        self.assertFalse(job["executor_route"]["pick_required"])
        self.assertFalse(job["motion_command_created"])

    def test_boot_hold_310_is_not_ready_and_never_done(self):
        status = normalize_executor_snapshot(d3703=0, d3180=900, d3181=900,
            d3182=310, d3184=0, m1302=0, m1305_m1309=[0]*5, m1319=0,
            d3910_d3914=[0]*5)
        self.assertEqual(status["readiness"], "AUTO_NOT_READY")
        self.assertEqual(status["recovery_action"], "NEEDS_RECONCILIATION")
        self.assertIn("PLC_BOOT_HOLD_310", status["reason_codes"])
        self.assertFalse(status["automatic_resend"])
        self.assertNotEqual(status["queue_depth"], "DONE")

    def test_mock_identity_dedup_and_distinct_lifecycle(self):
        job = build(); root = Path(".runtime/auto-executor-v3-tests")/uuid4().hex
        ledger = MotionLifecycleLedger(root/"lifecycle.jsonl")
        self.assertEqual(ledger.register(job)["state"], "VALIDATED")
        self.assertEqual(ledger.register(job)["status"], "DUPLICATE_MOTION_JOB")
        corr = dict(epoch=3, lease=4, sequence=5)
        ledger.record_simulated(job, "RECEIVED", evidence={"correlation": corr})
        ledger.record_test_event(job, "ACCEPTED_TEST",
                                 evidence={"correlation": corr, "ack_valid": True})
        self.assertEqual(ledger.current[job["motion_job_id"]], "ACCEPTED")
        ledger.record_test_event(job, "EXECUTING_TEST", evidence={"correlation": corr})
        ledger.record_test_event(job, "HOLD_TEST", evidence={"correlation": corr})
        ledger.record_test_event(job, "EXECUTING_TEST", evidence={"correlation": corr})
        ledger.record_test_event(job, "DONE_TEST", evidence={"correlation": corr,
            "motion_done": True, "pick_place_confirmed": True})
        self.assertEqual(ledger.current[job["motion_job_id"]], "DONE")
        self.assertEqual([row["event"] for row in ledger.events[-5:]],
            ["ACCEPTED_TEST", "EXECUTING_TEST", "HOLD_TEST", "EXECUTING_TEST", "DONE_TEST"])
        self.assertTrue(all(not row.get("plc_write_performed", False) for row in ledger.events))

    def test_boot_hold_marks_validated_job_blocked_without_replay(self):
        job = build(); root = Path(".runtime/auto-executor-v3-tests")/uuid4().hex
        ledger = MotionLifecycleLedger(root/"lifecycle.jsonl"); ledger.register(job)
        hold = normalize_executor_snapshot(d3703=0, d3180=900, d3181=900,
            d3182=310, d3184=0, m1302=0, m1305_m1309=[0]*5, m1319=0,
            d3910_d3914=[0]*5)
        event = ledger.record_boot_hold(job, hold)
        self.assertEqual(event["state"], "BLOCKED_NOT_READY")
        self.assertFalse(event["automatic_resend"])
        restarted = MotionLifecycleLedger(root/"lifecycle.jsonl")
        self.assertEqual(restarted.current[job["motion_job_id"]], "BLOCKED_NOT_READY")

    def test_fault_uncertain_and_executing_restart_are_separate_mock_outcomes(self):
        hold = normalize_executor_snapshot(d3703=0, d3180=900, d3181=900,
            d3182=310, d3184=0, m1302=0, m1305_m1309=[0]*5, m1319=0,
            d3910_d3914=[0]*5)
        corr = dict(epoch=3, lease=4, sequence=5)
        uncertain = build(); root = Path(".runtime/auto-executor-v3-tests")/uuid4().hex
        ledger = MotionLifecycleLedger(root/"restart.jsonl"); ledger.register(uncertain)
        ledger.record_simulated(uncertain, "RECEIVED", evidence={"correlation": corr})
        ledger.record_test_event(uncertain, "ACCEPTED_TEST",
                                 evidence={"correlation": corr, "ack_valid": True})
        ledger.record_test_event(uncertain, "EXECUTING_TEST", evidence={"correlation": corr})
        row = ledger.record_boot_hold(uncertain, hold)
        self.assertEqual(row["state"], "NEEDS_RECONCILIATION")
        self.assertFalse(row["automatic_resend"])

        fault = build(); fault_ledger = MotionLifecycleLedger(root/"fault.jsonl")
        fault_ledger.register(fault)
        fault_ledger.record_simulated(fault, "RECEIVED", evidence={"correlation": corr})
        fault_ledger.record_test_event(fault, "ACCEPTED_TEST",
            evidence={"correlation": corr, "ack_valid": True})
        event = fault_ledger.record_test_event(fault, "FAULT_TEST",
                                               evidence={"correlation": corr})
        self.assertEqual(event["state"], "FAULT")

        unknown = build(); unknown_ledger = MotionLifecycleLedger(root/"uncertain.jsonl")
        unknown_ledger.register(unknown)
        event = unknown_ledger.record_test_event(unknown, "UNCERTAIN_TEST",
                                                 evidence={"reason": "TIMEOUT"})
        self.assertEqual(event["state"], "UNCERTAIN")
        self.assertFalse(event["automatic_resend"])


if __name__ == "__main__":
    unittest.main()
