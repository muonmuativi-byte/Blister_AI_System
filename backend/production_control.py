"""Local authenticated operator boundary for one-job production authority.

These endpoints change only the PC-side authority record.  They never open an
MC socket and never write a PLC device.  The sole writer must independently
consume and revalidate this record immediately before any transaction.
"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from backend.auth import require_manager, require_user
from core.settings import ROOT
from database.auth import Session
from gateway.plc.production_authority import AuthorityAudit, LOCAL_WRITE_MODE


RUNTIME = ROOT / ".runtime"
LAUNCHER_STATE = RUNTIME / "system_launcher" / "active.json"
CONTROL_STATE = RUNTIME / "production_control" / "authority.json"
AUDIT_PATH = RUNTIME / "production_control" / "authority_audit.jsonl"
router = APIRouter(prefix="/production-control")


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None


def _write_atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name("." + path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, separators=(",", ":"), allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _local(request):
    host = request.client.host if request.client else None
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise HTTPException(403, "Production control is local-console only")


def status_value():
    launcher = _read(LAUNCHER_STATE) or {}
    grant = _read(CONTROL_STATE) or {}
    capable = (launcher.get("mode") == LOCAL_WRITE_MODE
               and launcher.get("local_only") is True
               and (launcher.get("safety") or {}).get("production_authority_capable") is True)
    return dict(schema_version="production-control-status/v1",
                launcher_mode=launcher.get("mode", "NOT_RUNNING"),
                machine_id=launcher.get("machine_id"), local_only=launcher.get("local_only"),
                authority_capable=capable, grant=grant if capable else None,
                read=True, write_authorized=False, motion_permitted=False,
                reason=("AWAITING_SINGLE_WRITER_REVALIDATION" if capable and grant
                        else "NO_ACTIVE_OPERATOR_GRANT" if capable
                        else "LAUNCHER_NOT_LOCAL_WRITE_CAPABLE"))


class GrantRequest(BaseModel):
    machine_id: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    job_id: UUID
    motion_permitted: bool
    confirmation: str = Field(min_length=1, max_length=80)


@router.get("/status", dependencies=[Depends(require_user)])
def production_status():
    return status_value()


@router.post("/authorize")
def authorize_one_job(data: GrantRequest, request: Request,
                      session: Annotated[Session, Depends(require_manager)]):
    _local(request)
    launcher = _read(LAUNCHER_STATE) or {}
    if (launcher.get("mode") != LOCAL_WRITE_MODE or launcher.get("local_only") is not True
            or (launcher.get("safety") or {}).get("production_authority_capable") is not True):
        raise HTTPException(409, "Launcher lacks local one-job capability")
    if launcher.get("machine_id") != data.machine_id:
        raise HTTPException(409, "Machine identity mismatch")
    if data.confirmation != "AUTHORIZE ONE PRODUCTION JOB":
        raise HTTPException(422, "Exact one-job confirmation required")
    current = _read(CONTROL_STATE)
    if current and current.get("revoked") is False and current.get("consumed") is False:
        raise HTTPException(409, "An unconsumed one-job grant already exists")
    grant = dict(schema_version="plc-production-grant/v1", grant_id=str(uuid4()),
                 machine_id=data.machine_id, job_id=str(data.job_id), one_job=True,
                 motion_permitted=data.motion_permitted, operator_id=str(session.user_id),
                 operator_name=session.username, operator_role=session.role,
                 operator_session_id=str(session.id),
                 launcher_session_id=launcher.get("session_id"),
                 issued_at_utc=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                 expires_at_utc=min(datetime.now(timezone.utc) + timedelta(minutes=10),
                                    session.expires_at.astimezone(timezone.utc)).isoformat().replace("+00:00", "Z"),
                 revoked=False, consumed=False)
    row = AuthorityAudit(AUDIT_PATH).append("ONE_JOB_AUTHORIZED",
        actor_id=str(session.user_id), actor_name=session.username,
        details={key: grant[key] for key in ("grant_id", "machine_id", "job_id",
                                             "motion_permitted")})
    grant["audit_event_hash"] = row["event_hash"]
    _write_atomic(CONTROL_STATE, grant)
    return {**status_value(), "grant": grant}


@router.post("/revoke")
def revoke(request: Request,
           session: Annotated[Session, Depends(require_manager)]):
    _local(request)
    grant = _read(CONTROL_STATE)
    if not grant:
        raise HTTPException(404, "No authority grant exists")
    grant["revoked"] = True
    grant["revoked_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    row = AuthorityAudit(AUDIT_PATH).append("ONE_JOB_REVOKED",
        actor_id=str(session.user_id), actor_name=session.username,
        details={"grant_id": grant.get("grant_id"), "job_id": grant.get("job_id")})
    grant["revoke_audit_event_hash"] = row["event_hash"]
    _write_atomic(CONTROL_STATE, grant)
    return status_value()
