"""Fail-closed authority and reconciliation for the existing Mailbox gateway.

This module has no socket code.  It separates read visibility, one-job write
authorization and motion permission, persists hash-chained operator decisions,
and never treats a browser flag as PLC authority.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path

from gateway.plc.auto_executor_v3 import BUILD_ID
from gateway.plc.auto_executor_v3 import decode_status_words
from gateway.plc.mc_udp import build_mailbox_frame, parse_mailbox_response


SCHEMA = "plc-production-authority/v1"
LOCAL_WRITE_MODE = "LOCAL_REAL_ONE_JOB"


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _utc():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def journal_head(path):
    """Validate a hash-chained JSONL ledger and return its immutable head."""
    path = Path(path)
    previous = "0" * 64
    count = 0
    if not path.is_file():
        return dict(valid=False, count=0, head=previous, reason="JOURNAL_MISSING")
    try:
        for count, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            row = json.loads(line)
            digest = row.pop("event_hash")
            if (row.get("event_index") != count or row.get("previous_hash") != previous
                    or sha256(_canonical(row).encode()).hexdigest() != digest):
                raise ValueError
            previous = digest
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return dict(valid=False, count=count, head=previous, reason="JOURNAL_INTEGRITY_FAILED")
    return dict(valid=True, count=count, head=previous, reason=None)


class AuthorityAudit:
    """Append-only authority journal, distinct from the motion/send journal."""
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.rows = []
        previous = "0" * 64
        if self.path.exists():
            for index, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
                row = json.loads(line)
                digest = row.pop("event_hash", None)
                if (row.get("event_index") != index or row.get("previous_hash") != previous
                        or sha256(_canonical(row).encode()).hexdigest() != digest):
                    raise ValueError("Production authority audit integrity failure")
                row["event_hash"] = digest
                self.rows.append(row)
                previous = digest
        self.head = previous

    def append(self, event, *, actor_id, actor_name, details):
        if not all(isinstance(value, str) and value for value in
                   (event, actor_id, actor_name)):
            raise ValueError("Authenticated actor and event required")
        row = dict(schema_version=SCHEMA, event_index=len(self.rows) + 1,
                   timestamp_utc=_utc(), event=event, actor_id=actor_id,
                   actor_name=actor_name, previous_hash=self.head,
                   details=deepcopy(details))
        row["event_hash"] = sha256(_canonical(row).encode()).hexdigest()
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(_canonical(row) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        self.rows.append(row)
        self.head = row["event_hash"]
        return deepcopy(row)


def _parse_utc(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def evaluate_authority(*, launcher, grant, executor, plc, eligibility,
                       unresolved_jobs=(), writer_owned=False, now_utc=None):
    """Return independent READ/WRITE/MOTION capabilities with reason codes."""
    launcher = launcher or {}
    grant = grant or {}
    executor = executor or {}
    plc = plc or {}
    eligibility = eligibility or {}
    reasons = []
    read = (plc.get("status") == "CONNECTED" and plc.get("snapshot_fresh") is True)
    if not read:
        reasons.append("PLC_READ_NOT_FRESH")
    if launcher.get("mode") != LOCAL_WRITE_MODE or launcher.get("local_only") is not True:
        reasons.append("LAUNCHER_NOT_LOCAL_WRITE_CAPABLE")
    if launcher.get("machine_id") != grant.get("machine_id") or not grant.get("machine_id"):
        reasons.append("MACHINE_IDENTITY_MISMATCH")
    if (not launcher.get("session_id")
            or launcher.get("session_id") != grant.get("launcher_session_id")):
        reasons.append("LAUNCHER_SESSION_MISMATCH")
    if grant.get("operator_role") != "MANAGER" or not grant.get("operator_id"):
        reasons.append("MANAGER_AUTHORIZATION_REQUIRED")
    if not grant.get("operator_session_id"):
        reasons.append("OPERATOR_SESSION_REQUIRED")
    expires = _parse_utc(grant.get("expires_at_utc"))
    now = now_utc or datetime.now(timezone.utc)
    if expires is None or expires <= now.astimezone(timezone.utc):
        reasons.append("ONE_JOB_GRANT_EXPIRED")
    if grant.get("one_job") is not True or grant.get("revoked") is not False:
        reasons.append("ONE_JOB_GRANT_NOT_ACTIVE")
    if (not grant.get("job_id") or grant.get("job_id") != eligibility.get("job_id")):
        reasons.append("JOB_GRANT_IDENTITY_MISMATCH")
    if not writer_owned:
        reasons.append("SINGLE_WRITER_NOT_OWNED")
    if executor.get("snapshot_valid") is not True:
        reasons.append("EXECUTOR_SNAPSHOT_INVALID")
    if executor.get("build_id") != BUILD_ID or executor.get("contract_version") != 3:
        reasons.append("EXECUTOR_BUILD_OR_VERSION_MISMATCH")
    if plc.get("d200") != 10:
        reasons.append("AUTO_IDLE_D200_NOT_10")
    if plc.get("hold_primary") or plc.get("hold_secondary") or plc.get("restart_reason") == 310:
        reasons.append("PLC_HOLD_OR_RECOVERY_ACTIVE")
    if any(type(plc.get(key)) is not int or plc[key] in (0, 0xffffffff)
           for key in ("epoch", "lease")):
        reasons.append("EPOCH_OR_LEASE_INVALID")
    if unresolved_jobs:
        reasons.append("DURABLE_JOURNAL_HAS_UNRESOLVED_JOB")
    write = read and not reasons
    motion_reasons = []
    for flag, reason in (("approved_recipe", "APPROVED_RECIPE_MISSING"),
                         ("quality_final", "FINAL_QUALITY_MISSING"),
                         ("calibration_valid", "MACHINE_TCP_CALIBRATION_INVALID"),
                         ("motion_eligible", "MOTION_ELIGIBILITY_FALSE"),
                         ("source2_approved", "PLC_SOURCE2_PRODUCTION_NOT_APPROVED")):
        if eligibility.get(flag) is not True:
            motion_reasons.append(reason)
    motion = write and grant.get("motion_permitted") is True and not motion_reasons
    if grant.get("motion_permitted") is not True:
        motion_reasons.append("MOTION_PERMISSION_NOT_GRANTED")
    return dict(schema_version=SCHEMA, read=read, write_authorized=write,
                motion_permitted=motion, default_no_write=not write,
                default_no_motion=not motion,
                evaluated_at_utc=now.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z'),
                write_identity=dict(job_id=eligibility.get('job_id'),
                                    epoch=plc.get('epoch'), lease=plc.get('lease'),
                                    executor_build=executor.get('build_id'),
                                    launcher_session_id=launcher.get('session_id')),
                reason_codes=list(dict.fromkeys(reasons + motion_reasons)))


def reconcile_empty(*, plc_snapshot, lifecycle_states, journal_proof,
                    operator, executor_build=BUILD_ID):
    """Prove EMPTY_RECONCILED; an empty/missing journal is never proof."""
    plc_snapshot = plc_snapshot or {}
    operator = operator or {}
    conflicts = []
    if plc_snapshot.get("coherent") is not True or plc_snapshot.get("stale") is True:
        conflicts.append("PLC_SNAPSHOT_NOT_COHERENT_FRESH")
    if plc_snapshot.get("build_id") != executor_build:
        conflicts.append("EXECUTOR_BUILD_MISMATCH")
    if any(type(plc_snapshot.get(key)) is not int or plc_snapshot[key] in (0, 0xffffffff)
           for key in ("epoch", "lease")):
        conflicts.append("EPOCH_OR_LEASE_INVALID")
    if any(plc_snapshot.get(key) for key in
           ("active_identity", "terminal_identity", "quarantine_identity")):
        conflicts.append("PLC_IDENTITY_NOT_EMPTY")
    unresolved = [state for state in lifecycle_states
                  if state in ("SENT", "ACKNOWLEDGED", "ACCEPTED", "EXECUTING",
                               "UNCERTAIN", "NEEDS_RECONCILIATION")]
    if unresolved:
        conflicts.append("DURABLE_JOURNAL_HAS_UNRESOLVED_JOB")
    if not journal_proof.get("valid") or journal_proof.get("count", 0) <= 0:
        conflicts.append("DURABLE_JOURNAL_PROOF_REQUIRED")
    if operator.get("role") != "MANAGER" or not operator.get("id"):
        conflicts.append("RECOVERY_MANAGER_CONFIRMATION_REQUIRED")
    evidence = dict(build_id=plc_snapshot.get("build_id"),
                    journal_head_hash=journal_proof.get("head"),
                    snapshot_hash=sha256(_canonical(plc_snapshot).encode()).hexdigest(),
                    operator_id=operator.get("id"), evaluated_at_utc=_utc())
    return dict(status="EMPTY_RECONCILED" if not conflicts else "BLOCKED_CONFLICT",
                allowed=not conflicts, conflicts=conflicts, evidence=evidence,
                recovery_write_performed=False)


def read_reconciliation_snapshot(exchange):
    """Read one coherent, read-only HOLD310/Executor/terminal observation.

    The supplied exchange is the already-authorized single MC client.  No
    write frame can be built here.  Seqlocks are sampled around their payloads,
    and queue/bridge blocks are read twice to reject scan-boundary mixtures.
    """
    if not callable(exchange):
        raise TypeError("Callable MC exchange required")

    def read(address, count):
        frame = build_mailbox_frame(address, count,
                                    allowlist=((address, address + count - 1),))
        return parse_mailbox_response(exchange(frame), count=count)

    captured_at_utc = _utc()
    status_lock_before = read(3716, 1)[0]
    status_head = read(3700, 20)
    active = read(3720, 64)
    status_lock_after = read(3716, 1)[0]
    terminal_lock_before = read(4070, 1)[0]
    terminal = read(4000, 64) + read(4064, 6)
    terminal_lock_after = read(4070, 1)[0]
    bridge_first = read(3180, 7)
    queue_first = read(3100, 64)
    retired_first = read(3000, 64)
    bridge_second = read(3180, 7)
    queue_second = read(3100, 64)
    retired_second = read(3000, 64)
    epoch_lease = read(1480, 4)
    accepted_count = read(1470, 1)[0]
    coherent = (status_lock_before == status_lock_after == status_head[16]
                and not status_lock_before & 1
                and terminal_lock_before == terminal_lock_after
                and not terminal_lock_before & 1
                and bridge_first == bridge_second and queue_first == queue_second
                and retired_first == retired_second)
    status = decode_status_words(status_head + active, source="PLC_MC_READ",
                                 captured_at_utc=captured_at_utc)
    epoch = epoch_lease[0] | epoch_lease[1] << 16
    lease = epoch_lease[2] | epoch_lease[3] << 16
    nonzero = lambda values: list(values) if any(values) else None
    return dict(schema_version="plc-reconciliation-snapshot/v1", coherent=coherent,
                captured_at_utc=captured_at_utc,
                stale=False, build_id=status["build_id"], executor=status,
                epoch=epoch, lease=lease, accepted_count=accepted_count,
                bridge_words=bridge_first, active_identity=nonzero(active),
                terminal_identity=nonzero(terminal[:64]),
                quarantine_identity=nonzero(queue_first) if bridge_first[0] == 900 else None,
                queue_identity=nonzero(queue_first), retired_identity=nonzero(retired_first),
                status_seqlock=status_lock_after, terminal_seqlock=terminal_lock_after,
                plc_write_performed=False)
