"""Supervisory Auto Control API (M500 START / M502 STOP).

Provides secure, authenticated endpoints for Web SCADA operators to start or
stop the AUTO cycle on the Mitsubishi PLC via MC Protocol UDP (3E Frame).
"""
import socket
import json
import logging
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated
from fastapi import APIRouter, Depends
from backend.auth import require_user
from database.auth import Session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auto-control", tags=["Auto Control"])

PLC_IP = "192.168.0.10"
PLC_PORT = 5040

ROOT = Path(__file__).resolve().parents[1]
FLYPICK_PATH = ROOT / ".runtime" / "canonical_runtime" / "flypick_live.json"
STATUS_PATH = ROOT / ".runtime" / "canonical_runtime" / "active_status.json"

_CACHED_PLC_STATE = {
    "connected": False,
    "d200": None,
    "m505": 0,
    "is_running": False,
    "last_check": 0.0
}
_PLC_LOCK = threading.Lock()


def read_plc_live_state(timeout: float = 0.2) -> dict:
    """Read D200 (sequencer state) and M505 (pilot RUN flag) directly from Mitsubishi PLC via UDP MC Protocol."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        # 1. Read D200 (1 word)
        body_d = bytes.fromhex("10 00 01 04 00 00 c8 00 00 a8 01 00")
        frame_d = bytes.fromhex("50 00 00 ff ff 03 00") + len(body_d).to_bytes(2, "little") + body_d
        s.sendto(frame_d, (PLC_IP, PLC_PORT))
        resp_d, _ = s.recvfrom(1024)
        d200 = int.from_bytes(resp_d[11:13], "little") if len(resp_d) >= 13 else None

        # 2. Read M505 (1 bit)
        body_m = bytes.fromhex("10 00 01 04 01 00 f9 01 00 90 01 00")
        frame_m = bytes.fromhex("50 00 00 ff ff 03 00") + len(body_m).to_bytes(2, "little") + body_m
        s.sendto(frame_m, (PLC_IP, PLC_PORT))
        resp_m, _ = s.recvfrom(1024)
        m505 = (resp_m[11] >> 4) if len(resp_m) >= 12 else 0

        is_running = bool(m505 == 1 or (d200 is not None and d200 > 0))
        return {
            "connected": True,
            "d200": d200,
            "m505": m505,
            "is_running": is_running
        }
    except Exception as exc:
        return {
            "connected": False,
            "d200": None,
            "m505": 0,
            "is_running": False,
            "error": str(exc)
        }
    finally:
        s.close()


def get_live_plc_state(cache_ttl: float = 0.8) -> dict:
    """Get live PLC state with small TTL caching to prevent HTTP latency spikes."""
    global _CACHED_PLC_STATE
    now = time.time()
    with _PLC_LOCK:
        if now - _CACHED_PLC_STATE["last_check"] < cache_ttl:
            return dict(_CACHED_PLC_STATE)

    state = read_plc_live_state(timeout=0.2)
    state["last_check"] = now
    with _PLC_LOCK:
        _CACHED_PLC_STATE = state
    return dict(state)


def pulse_m_bit(addr: int, timeout: float = 1.5) -> bool:
    """Send MC protocol 3E frame over UDP to write single M bit to 1."""
    body = bytes.fromhex("10 00 01 14 01 00") + addr.to_bytes(3, "little") + b"\x90\x01\x00\x10"
    frame = bytes.fromhex("50 00 00 ff ff 03 00") + len(body).to_bytes(2, "little") + body
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(frame, (PLC_IP, PLC_PORT))
        resp, _ = s.recvfrom(1024)
        if len(resp) < 11:
            raise RuntimeError(f"Short MC response ({len(resp)} bytes)")
        end_code = int.from_bytes(resp[9:11], "little")
        if end_code != 0:
            raise RuntimeError(f"MC Error end_code=0x{end_code:04X}")
        return True
    finally:
        s.close()


@router.get("/daemon-status")
def get_daemon_status():
    """Return live AUTO Fly-Pick Daemon and Motion telemetry for Web SCADA."""
    data = {
        "status": "STANDBY",
        "running": False,
        "plc_connected": False,
        "speed_mm_min": 2000.0,
        "encoder_pulses": 0,
        "robot_position": "HOME",
        "conveyor_queue_depth": 0,
        "adaptive_lead_times": {
            "HOME": 1.385,
            "BOX1": 1.470,
            "BOX2": 1.370,
            "BOX3": 1.510
        },
        "latest_adaptation": {
            "pos_error_mm": -14.30,
            "target_box": "BOX3",
            "lead_time": 1.295,
            "message": "Sai số đón đầu (Delta) : -14.30 mm -> [SỚM NHỊP 14.3mm] AI tự động giảm Lead Time BOX3 xuống 1.295s cho lần sau!"
        },
        "stats": {
            "total": 0,
            "ok_pass": 0,
            "box_1_partial": 0,
            "box_2_wrong": 0,
            "box_3_empty": 0,
            "missed": 0
        },
        "latest_pockets": {
            "pocket_ok": 10,
            "pocket_empty": 0,
            "pocket_wrong": 0
        },
        "plc_d200": None,
        "m505": 0,
        "vacuum_y0": False,
        "blowoff_y1": False,
        "updated_at_utc": None
    }

    # 1. Read live PLC hardware state directly
    plc_st = get_live_plc_state()
    if plc_st.get("connected"):
        data["plc_connected"] = True
        data["plc_d200"] = plc_st.get("d200")
        data["m505"] = plc_st.get("m505", 0)
        data["running"] = plc_st.get("is_running", False)
        data["status"] = "RUNNING" if data["running"] else "STOPPED"
        if data["plc_d200"] == 30:
            data["vacuum_y0"] = True
        elif data["plc_d200"] == 40:
            data["blowoff_y1"] = True

    # 2. Read flypick_live.json for daemon coordination
    if FLYPICK_PATH.exists():
        try:
            with open(FLYPICK_PATH, "r", encoding="utf-8") as f:
                fp = json.load(f)
            # If PLC was not reached directly via UDP, fallback to file running flag
            if not data["plc_connected"] and "running" in fp:
                data["running"] = fp.get("running", False)
                data["status"] = "RUNNING" if data["running"] else "STOPPED"
            data["speed_mm_min"] = fp.get("speed_mm_min", 2000.0)
            data["encoder_pulses"] = fp.get("encoder_pulses", 0)
            data["robot_position"] = fp.get("robot_position", "HOME")
            data["conveyor_queue_depth"] = fp.get("conveyor_queue_depth", 0)
            data["updated_at_utc"] = fp.get("updated_at_utc")
            if "stats" in fp and isinstance(fp["stats"], dict):
                data["stats"].update(fp["stats"])
            if "latest_pockets" in fp and isinstance(fp["latest_pockets"], dict):
                data["latest_pockets"].update(fp["latest_pockets"])
            if "latest_adaptation" in fp and isinstance(fp["latest_adaptation"], dict):
                data["latest_adaptation"].update(fp["latest_adaptation"])
            if "adaptive_lead_times" in fp and isinstance(fp["adaptive_lead_times"], dict):
                data["adaptive_lead_times"].update(fp["adaptive_lead_times"])
        except Exception as exc:
            logger.debug(f"Could not read flypick_live.json: {exc}")

    # 3. Check active_status.json if D200 not yet populated
    if data["plc_d200"] is None and STATUS_PATH.exists():
        try:
            with open(STATUS_PATH, "r", encoding="utf-8") as f:
                sp = json.load(f)
            plc_val = sp.get("plc", {}).get("values", {})
            auto_st = plc_val.get("auto_state")
            if isinstance(auto_st, list) and auto_st:
                data["plc_d200"] = auto_st[0]
            if data["plc_d200"] == 30:
                data["vacuum_y0"] = True
            elif data["plc_d200"] == 40:
                data["blowoff_y1"] = True
        except Exception as exc:
            logger.debug(f"Could not read active_status.json: {exc}")

    return data


@router.post("/start")
def auto_start(session: Annotated[Session, Depends(require_user)]):
    """Pulse M500 on PLC to activate AUTO mode and reset daemon stats for fresh run."""
    try:
        pulse_m_bit(500)
        logger.info(f"Operator {session.username} (ID: {session.user_id}) pulsed M500 (AUTO START) via Web SCADA")
        with _PLC_LOCK:
            _CACHED_PLC_STATE["connected"] = True
            _CACHED_PLC_STATE["is_running"] = True
            _CACHED_PLC_STATE["m505"] = 1
            _CACHED_PLC_STATE["d200"] = 10
            _CACHED_PLC_STATE["last_check"] = time.time()

        # Reset live session stats in flypick_live.json for a clean new run
        if FLYPICK_PATH.exists():
            try:
                with open(FLYPICK_PATH, "r", encoding="utf-8") as f:
                    fp_data = json.load(f)
                fp_data["running"] = True
                fp_data["conveyor_queue_depth"] = 0
                fp_data["stats"] = {
                    "total": 0,
                    "ok_pass": 0,
                    "box_1_partial": 0,
                    "box_2_wrong": 0,
                    "box_3_empty": 0,
                    "missed": 0
                }
                fp_data["latest_pockets"] = {
                    "pocket_ok": 0,
                    "pocket_empty": 0,
                    "pocket_wrong": 0
                }
                with open(FLYPICK_PATH, "w", encoding="utf-8") as f:
                    json.dump(fp_data, f, indent=2)
            except Exception:
                pass

        return {
            "status": "SUCCESS",
            "action": "START",
            "device": "M500",
            "detail": "Đã phát xung M500 thành công. Hệ thống chuyển sang AUTO RUN và làm mới số liệu ca chạy."
        }
    except Exception as exc:
        logger.warning(f"Failed to pulse M500 via Web SCADA: {exc}")
        return {
            "status": "WARNING",
            "action": "START",
            "device": "M500",
            "detail": f"Không thể gửi lệnh tới PLC ({PLC_IP}:{PLC_PORT}): {exc}"
        }


@router.post("/stop")
def auto_stop(session: Annotated[Session, Depends(require_user)]):
    """Pulse M502 on PLC to stop AUTO mode."""
    try:
        pulse_m_bit(502)
        logger.info(f"Operator {session.username} (ID: {session.user_id}) pulsed M502 (AUTO STOP) via Web SCADA")
        with _PLC_LOCK:
            _CACHED_PLC_STATE["connected"] = True
            _CACHED_PLC_STATE["is_running"] = False
            _CACHED_PLC_STATE["m505"] = 0
            _CACHED_PLC_STATE["d200"] = 0
            _CACHED_PLC_STATE["last_check"] = time.time()

        if FLYPICK_PATH.exists():
            try:
                with open(FLYPICK_PATH, "r", encoding="utf-8") as f:
                    fp_data = json.load(f)
                fp_data["running"] = False
                with open(FLYPICK_PATH, "w", encoding="utf-8") as f:
                    json.dump(fp_data, f, indent=2)
            except Exception:
                pass

        return {
            "status": "SUCCESS",
            "action": "STOP",
            "device": "M502",
            "detail": "Đã phát xung M502 thành công. Hệ thống chuyển sang AUTO STOP."
        }
    except Exception as exc:
        logger.warning(f"Failed to pulse M502 via Web SCADA: {exc}")
        return {
            "status": "WARNING",
            "action": "STOP",
            "device": "M502",
            "detail": f"Không thể gửi lệnh tới PLC ({PLC_IP}:{PLC_PORT}): {exc}"
        }


@router.post("/reset-track")
@router.post("/reset-track-id")
def reset_track(session: Annotated[Session, Depends(require_user)]):
    """Signal Vision AI and runtime to reset Track ID counter back to T00001."""
    try:
        logger.info(f"Operator {session.username} (ID: {session.user_id}) requested RESET TRACK ID via Web SCADA")

        # 1. Write reset request file for Vision Standalone / VisionSession
        reset_dir = ROOT / ".runtime" / "vision_standalone"
        reset_dir.mkdir(parents=True, exist_ok=True)
        reset_req = reset_dir / "reset_track.request"
        reset_data = {
            "requested_at_utc": datetime.now(timezone.utc).isoformat(),
            "operator": session.username,
            "action": "RESET_TRACK_ID"
        }
        with open(reset_req, "w", encoding="utf-8") as f:
            json.dump(reset_data, f)

        # Also write to .runtime/resets/ for durable tracking history
        gen_dir = ROOT / ".runtime" / "resets"
        gen_dir.mkdir(parents=True, exist_ok=True)
        with open(gen_dir / f"web-reset-{int(time.time())}.json", "w", encoding="utf-8") as f:
            json.dump(reset_data, f)

        # 2. Reset flypick_live.json tracking queue & stats if present
        if FLYPICK_PATH.exists():
            try:
                with open(FLYPICK_PATH, "r", encoding="utf-8") as f:
                    fp = json.load(f)
                fp["conveyor_queue_depth"] = 0
                fp["stats"] = {
                    "total": 0,
                    "ok_pass": 0,
                    "box_1_partial": 0,
                    "box_2_wrong": 0,
                    "box_3_empty": 0,
                    "missed": 0
                }
                fp["latest_pockets"] = {
                    "pocket_ok": 0,
                    "pocket_empty": 0,
                    "pocket_wrong": 0
                }
                with open(FLYPICK_PATH, "w", encoding="utf-8") as f:
                    json.dump(fp, f, indent=2)
            except Exception:
                pass

        return {
            "status": "SUCCESS",
            "action": "RESET_TRACK",
            "detail": "Đã phát lệnh đặt lại mã vỉ (Reset Track ID) thành công. Vỉ tiếp theo sẽ bắt đầu từ T00001."
        }
    except Exception as exc:
        logger.warning(f"Failed to reset track ID: {exc}")
        return {
            "status": "WARNING",
            "action": "RESET_TRACK",
            "detail": f"Không thể reset Track ID: {exc}"
        }
