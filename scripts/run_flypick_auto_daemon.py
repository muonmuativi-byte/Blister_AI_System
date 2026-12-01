"""
BLISTER AI SYSTEM — FULLY AUTONOMOUS INDUSTRIAL FLY-PICK DAEMON (PLC/HMI DRIVEN)
================================================================================
Kiến trúc tự động hóa công nghiệp độc lập hoàn toàn:
  - KHÔNG CẦN GÕ LỆNH TERMINAL THỦ CÔNG MỖI LẦN CHẠY.
  - Vận hành 100% bằng Nút nhấn vật lý tủ điện (X00 ON / X01 OFF trên QX42P)
    hoặc Nút cảm ứng trên màn hình HMI.
  - Tự động nhận diện tốc độ băng tải từ thanh ghi HMI/PLC (D58).
    Người vận hành có thể tùy chỉnh tốc độ trực tiếp trên HMI (500, 1000, 1500, 2000, 2500 mm/min).
  - Tích hợp Kiến trúc 2 Hàng đợi Song song (Dual-Queue): Vỉ Đạt trôi thẳng, Vỉ Lỗi gắp vào Box 1/2/3.
  - Tích hợp Bộ Tự Học Thích Ứng Trực Tuyến (Online Adaptive Tuning) triệt tiêu sai số đón đầu.
  - Tích hợp Cầu nối Web SCADA thời gian thực: Tự động cập nhật RUN / STOP theo nút nhấn vật lý.
"""
import sys
import os
import math
import time
import json
import socket
import argparse
import subprocess
from pathlib import Path
from datetime import datetime, timezone

try:
    import msvcrt
except ImportError:
    msvcrt = None

# Tự động chuyển sang môi trường ảo venv nếu đang chạy bằng python hệ thống
_VENV_PYTHON = Path(__file__).resolve().parents[1] / "venv" / "Scripts" / "python.exe"
if _VENV_PYTHON.exists() and Path(sys.executable).resolve() != _VENV_PYTHON.resolve():
    try:
        import pydantic
        import psycopg2
    except ImportError:
        sys.exit(subprocess.call([str(_VENV_PYTHON)] + sys.argv))

# Nạp cầu nối truyền thông Web SCADA
try:
    from scripts.scada_bridge import FlyPickSCADABridge
except ImportError:
    try:
        from scada_bridge import FlyPickSCADABridge
    except ImportError:
        FlyPickSCADABridge = None

# Fix Windows console UTF-8 output
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PLC_IP = "192.168.0.10"
PLC_PORT = 5040

# Calibration: 100 mm = 1,073,334 pulses => ~10,733.34 pulses/mm
PULSES_PER_MM = 10733.34

# Virtual Camera Crossing Trigger Line
TRIGGER_LINE_V = 480.0
HYSTERESIS_V = 20.0
SCALE_V_TO_X_MM = 0.1022  # mm per pixel dọc băng tải (~1097 xung/px đo thực tế tại 2000 & 3000 mm/min)
MAX_V_OVERSHOOT_COMP_MM = 35.0  # Giới hạn an toàn bù lố vạch (tránh bị cắt ngưỡng khi CPU giật)
VISION_BASELINE_INF_MS = 115.0  # Độ trễ suy luận chuẩn fallback nếu thiếu capture_wall_ns
VISION_BASELINE_TOTAL_LAG_MS = 145.0  # Độ trễ tổng chuẩn (từ lúc chụp Basler đến khi Daemon đọc Encoder)

# Base Pick Distance from Camera Line to Point 5 (Chốt điểm chuẩn 374.0 mm từ thực nghiệm 5/5 trên máy thật = 368.0 + 6.0 mm)
NOMINAL_DISTANCE_MM = 374.0

# Tọa độ cơ khí Trục X chuẩn tại Điểm Gắp Point 5 (Gửi xuống D210 -> U8\G2046 cho MAIN2026_SNAPPICK.csv)
PICK_X_MM = 130.0

# Base Nominal Y Center on Belt (Đo trực tiếp trên GX Works2 Axis #2 Point 5 = 78445.6 um cho cặp 2 đầu hút)
NOMINAL_Y_MM = 78.4456
REF_U_PX = 648.0
SCALE_U_TO_Y_MM = 0.0772  # mm per pixel across belt
Y_SIGN = -1.0             # -1.0 = đảo chiều khớp chiều dương servo Axis #2 ngoài máy (lệch phải->bù phải, lệch trái->bù trái)
Y_BIAS_MM = 0.0           # Tinh chỉnh dịch gốc bổ sung (mm) nếu cần
Y_MIN_SAFE_MM = 55.0      # Giới hạn mềm an toàn dưới trục Y (mm)
Y_MAX_SAFE_MM = 105.0     # Giới hạn mềm an toàn trên trục Y (mm)

# Total Conveyor Length to Exit (for Pass-through completion)
TOTAL_CONVEYOR_LENGTH_MM = 510.0

# Idle Auto-Home timeout in seconds
IDLE_HOME_TIMEOUT_S = 10.0

STATUS_JSON_PATH = Path("D:/Blister_AI_System/.runtime/canonical_runtime/active_status.json")
CALIBRATION_PATH = Path("D:/Blister_AI_System/.runtime/canonical_runtime/flypick_calibration.json")

# Bảng tham số Lead Time CỐ ĐỊNH theo từng cặp tốc độ (Băng tải D58 x Robot XYZ D320)
AUTO_ADAPTIVE_ENABLED = False     # False = Khóa cố định từng tốc độ, KHÔNG tự chỉnh Lead Time giữa các vỉ
HOME_DEFAULT_LEAD_S = 1.088       # Mặc định 2000 mm/min (Robot 20000) từ HOME
PICK_WAIT_DEFAULT_LEAD_S = 0.375  # Mặc định 2000 mm/min (Robot 20000) từ PICK_WAIT
DEFAULT_SPEED_LEAD_PROFILES = {
    "500": {"HOME": 1.160, "PICK_WAIT": 0.570},
    "1000": {"HOME": 1.140, "PICK_WAIT": 0.555},
    "1500": {"HOME": 1.114, "PICK_WAIT": 0.465},
    "2000": {"HOME": 1.088, "PICK_WAIT": 0.375},
    "2500": {"HOME": 1.048, "PICK_WAIT": 0.362},
    "3000": {"HOME": 1.008, "PICK_WAIT": 0.350},
}
DEFAULT_COMBO_LEAD_PROFILES = {
    "500_R10000": {"HOME": 1.650, "PICK_WAIT": 0.620},
    "1000_R10000": {"HOME": 1.600, "PICK_WAIT": 0.595},
    "1500_R10000": {"HOME": 1.514, "PICK_WAIT": 0.490},
    "2000_R10000": {"HOME": 1.428, "PICK_WAIT": 0.385},
    "2500_R10000": {"HOME": 1.380, "PICK_WAIT": 0.370},
    "3000_R10000": {"HOME": 1.330, "PICK_WAIT": 0.360},
    "500_R20000": {"HOME": 1.160, "PICK_WAIT": 0.570},
    "1000_R20000": {"HOME": 1.140, "PICK_WAIT": 0.555},
    "1500_R20000": {"HOME": 1.114, "PICK_WAIT": 0.465},
    "2000_R20000": {"HOME": 1.088, "PICK_WAIT": 0.375},
    "2500_R20000": {"HOME": 1.048, "PICK_WAIT": 0.362},
    "3000_R20000": {"HOME": 1.008, "PICK_WAIT": 0.350},
}
Y_AXIS_SPEED_MM_S = 20000.0 / 60.0
Y_AXIS_ACCEL_DECEL_S = 0.500      # Đồng bộ Parameter Axis #1 & #2 trên GX Works2 (Acc/Dec = 500 ms)
Y_AXIS_ACCEL_MM_S2 = Y_AXIS_SPEED_MM_S / Y_AXIS_ACCEL_DECEL_S  # 1111.11 mm/s^2
Y_AXIS_TRI_MAX_MM = Y_AXIS_SPEED_MM_S * Y_AXIS_ACCEL_DECEL_S  # 100.0 mm
DEFAULT_LEAD_TIMES = {
    "HOME": HOME_DEFAULT_LEAD_S,
    "BOX1": 0.938,
    "BOX2": 0.882,
    "BOX3": 0.890,
    "PICK_WAIT": PICK_WAIT_DEFAULT_LEAD_S,
}
ADAPTIVE_LEAD_TIMES = dict(DEFAULT_LEAD_TIMES)
LEAD_TIME_MIN_S = 0.50            # Mở sàn dưới cho phép AI tự hội tụ về thời gian bay thật
LEAD_TIME_MAX_S = 2.80            # Mở trần trên an toàn khi chạy chậm Robot (10,000 mm/min, 500ms Acc/Dec)
STATE40_WATCHDOG_S = 2.80         # Bảo toàn không ngắt van hút giữa đường khi hạ Command speed Robot
STATE55_WATCHDOG_S = 4.00         # Đủ biên an toàn khi Robot quay về ở tốc độ thấp
ADAPTIVE_GAIN = 0.80              # Hệ số học nhanh và chính xác hơn (80% sai số mỗi nhịp)
PERFECT_SYNC_TOLERANCE_MM = 0.35  # Siết ngưỡng đồng tốc xuống 0.35mm để AI sửa triệt để cả lỗi 1mm


def load_calibration():
    cal = {
        "schema_version": "flypick-cal/v1",
        "distance_offset_mm": 0.0,
        "y_bias_mm": 0.0,
        "home_lead_s": HOME_DEFAULT_LEAD_S,
        "waitpick_lead_s": PICK_WAIT_DEFAULT_LEAD_S,
        "y_axis_speed_mm_min": 20000.0,
        "y_axis_accel_decel_s": Y_AXIS_ACCEL_DECEL_S,
        "learned_lead_times_by_speed": {
            spd: dict(vals) for spd, vals in DEFAULT_SPEED_LEAD_PROFILES.items()
        },
        "learned_lead_times_by_combo": {
            combo: dict(vals) for combo, vals in DEFAULT_COMBO_LEAD_PROFILES.items()
        },
    }
    if CALIBRATION_PATH.exists():
        try:
            loaded = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cal["distance_offset_mm"] = float(loaded.get("distance_offset_mm", 0.0))
                cal["y_bias_mm"] = float(loaded.get("y_bias_mm", 0.0))
                hm = float(loaded.get("home_lead_s", HOME_DEFAULT_LEAD_S))
                cal["home_lead_s"] = round(max(0.30, min(LEAD_TIME_MAX_S, hm)), 3)
                wp = float(loaded.get("waitpick_lead_s", PICK_WAIT_DEFAULT_LEAD_S))
                cal["waitpick_lead_s"] = round(max(0.10, min(1.50, wp)), 3)
                if isinstance(loaded.get("y_axis_speed_mm_min"), (int, float)) and loaded["y_axis_speed_mm_min"] >= 1000.0:
                    cal["y_axis_speed_mm_min"] = float(loaded["y_axis_speed_mm_min"])
                if isinstance(loaded.get("y_axis_accel_decel_s"), (int, float)) and 0.02 <= loaded["y_axis_accel_decel_s"] <= 2.0:
                    cal["y_axis_accel_decel_s"] = float(loaded["y_axis_accel_decel_s"])
                if isinstance(loaded.get("learned_lead_times_by_speed"), dict):
                    merged = dict(loaded["learned_lead_times_by_speed"])
                    for spd, vals in DEFAULT_SPEED_LEAD_PROFILES.items():
                        entry = merged.get(spd)
                        if not isinstance(entry, dict):
                            merged[spd] = dict(vals)
                        else:
                            for k, v in vals.items():
                                if k not in entry:
                                    entry[k] = v
                    cal["learned_lead_times_by_speed"] = merged
                if isinstance(loaded.get("learned_lead_times_by_combo"), dict):
                    merged_combo = dict(loaded["learned_lead_times_by_combo"])
                    for combo, vals in DEFAULT_COMBO_LEAD_PROFILES.items():
                        entry = merged_combo.get(combo)
                        if not isinstance(entry, dict):
                            merged_combo[combo] = dict(vals)
                        else:
                            for k, v in vals.items():
                                if k not in entry:
                                    entry[k] = v
                    cal["learned_lead_times_by_combo"] = merged_combo
        except Exception:
            pass
    return cal


def save_calibration(cal):
    try:
        CALIBRATION_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = CALIBRATION_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(cal, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, CALIBRATION_PATH)
    except Exception:
        pass


def send_mc(body):
    frame = bytes.fromhex("50 00 00 ff ff 03 00") + len(body).to_bytes(2, "little") + body
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(2.0)
    try:
        s.sendto(frame, (PLC_IP, PLC_PORT))
        resp, _ = s.recvfrom(1024)
        end_code = int.from_bytes(resp[9:11], "little")
        if end_code != 0:
            raise RuntimeError(f"MC Error end_code=0x{end_code:04X}")
        return resp[11:]
    finally:
        s.close()


def write_d_words(addr, words):
    count = len(words)
    payload = b"".join(w.to_bytes(2, "little") for w in words)
    body = bytes.fromhex("10 00 01 14 00 00") + addr.to_bytes(3, "little") + b"\xa8" + count.to_bytes(2, "little") + payload
    send_mc(body)


def write_m_bit(addr, value):
    body = bytes.fromhex("10 00 01 14 01 00") + addr.to_bytes(3, "little") + b"\x90\x01\x00" + bytes([0x10 if value else 0x00])
    send_mc(body)


def read_d_words(addr, count):
    body = bytes.fromhex("10 00 01 04 00 00") + addr.to_bytes(3, "little") + b"\xa8" + count.to_bytes(2, "little")
    raw = send_mc(body)
    return [int.from_bytes(raw[i*2:i*2+2], "little") for i in range(count)]


def read_d32(addr):
    words = read_d_words(addr, 2)
    val = (words[1] << 16) | words[0]
    if val >= 0x80000000:
        val -= 0x100000000
    return val


def read_camera_live_telemetry():
    """Đọc latest_object, inference_ms và capture_wall_ns (ns thực khi Basler vừa chụp) từ active_status.json."""
    if not STATUS_JSON_PATH.exists():
        return None, None, None
    try:
        with open(STATUS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            cam = data.get("camera", {})
            prov = cam.get("provenance") or {}
            return cam.get("latest_object"), cam.get("inference_ms"), prov.get("capture_wall_ns")
    except Exception:
        pass
    return None, None, None


def read_camera_latest_snapshot():
    """Đọc latest_object cùng độ trễ suy luận inference_ms từ active_status.json."""
    obj, inf_ms, _ = read_camera_live_telemetry()
    return obj, inf_ms


def read_camera_latest_object():
    obj, _ = read_camera_latest_snapshot()
    return obj


def trigger_flypick_motion(box_id=1, target_x_mm=130.0, target_y_mm=NOMINAL_Y_MM, target_z_mm=20.0):
    x_counts = int(round(target_x_mm * 10000))
    y_counts = int(round(target_y_mm * 10000))
    z_counts = int(round(target_z_mm * 10000))

    words = [
        x_counts & 0xFFFF, (x_counts >> 16) & 0xFFFF,
        y_counts & 0xFFFF, (y_counts >> 16) & 0xFFFF,
        z_counts & 0xFFFF, (z_counts >> 16) & 0xFFFF,
        int(box_id)
    ]
    write_d_words(210, words)
    write_m_bit(510, 1)
    time.sleep(0.02)
    write_m_bit(510, 0)


def start_conveyor():
    """Lệnh M14 khởi động băng tải chạy liên tục."""
    try:
        write_m_bit(14, 1)
        time.sleep(0.05)
        write_m_bit(14, 0)
    except Exception as e:
        print(f"[CẢNH BÁO] Không thể kích hoạt M14 chạy băng tải: {e}")


def stop_conveyor():
    """Lệnh M15 dừng băng tải."""
    try:
        write_m_bit(15, 1)
        time.sleep(0.05)
        write_m_bit(15, 0)
    except Exception as e:
        print(f"[CẢNH BÁO] Không thể kích hoạt M15 dừng băng tải: {e}")


def send_robot_go_home():
    """Lệnh M16 đưa Robot về Point 4 (Home: 0, 0, 0) khi hàng đợi trống."""
    write_m_bit(16, 1)
    time.sleep(0.05)
    write_m_bit(16, 0)


def get_adaptive_lead_time(current_pos, user_lead=None):
    if user_lead is not None and user_lead > 0:
        return user_lead
    pos = str(current_pos).upper()
    return ADAPTIVE_LEAD_TIMES.get(pos, 1.02)


def compute_pick_lead_time(current_pos, target_y_mm, cal=None, user_lead=None):
    """Tính Lead Time phát lệnh gắp: HOME dùng home_lead_s riêng, PICK_WAIT dùng waitpick_lead_s + bù Y động."""
    if user_lead is not None and user_lead > 0:
        return (user_lead, user_lead, 0.0)
    pos = str(current_pos).upper()
    if pos == "HOME":
        base_s = float((cal or {}).get("home_lead_s", ADAPTIVE_LEAD_TIMES.get("HOME", HOME_DEFAULT_LEAD_S)))
        return (round(base_s, 3), round(base_s, 3), 0.0)
    if pos == "PICK_WAIT":
        base_s = float((cal or {}).get("waitpick_lead_s", ADAPTIVE_LEAD_TIMES.get("PICK_WAIT", PICK_WAIT_DEFAULT_LEAD_S)))
        y_speed_mm_s = float((cal or {}).get("y_axis_speed_mm_min", 20000.0)) / 60.0
        y_acc_s = float((cal or {}).get("y_axis_accel_decel_s", Y_AXIS_ACCEL_DECEL_S))
        y_accel_mm_s2 = y_speed_mm_s / max(0.02, y_acc_s)
        y_tri_max_mm = y_speed_mm_s * y_acc_s
        y_travel_mm = min(25.0, abs(float(target_y_mm) - NOMINAL_Y_MM))
        if y_travel_mm <= 0.05:
            y_comp_s = 0.0
        elif y_travel_mm <= y_tri_max_mm:
            y_comp_s = 2.0 * math.sqrt(y_travel_mm / y_accel_mm_s2)
        else:
            y_comp_s = (y_travel_mm / y_speed_mm_s) + y_acc_s
        return (round(base_s + y_comp_s, 3), round(base_s, 3), round(y_comp_s, 3))
    base_s = ADAPTIVE_LEAD_TIMES.get(pos, 1.02)
    return (round(base_s, 3), round(base_s, 3), 0.0)


def print_stats(stats):
    total = stats["total"]
    pass_cnt = stats["ok_pass"]
    b1 = stats["box_1_partial"]
    b2 = stats["box_2_wrong"]
    b3 = stats["box_3_empty"]
    missed = stats.get("missed", 0)
    pass_pct = (pass_cnt / total * 100.0) if total > 0 else 0.0

    print("-" * 72)
    print(f"  THỐNG KÊ PHÂN LOẠI: Tổng: {total} | Vỉ Đạt (Pass): {pass_cnt} ({pass_pct:.1f}%) | "
          f"Box 1 (Thiếu): {b1} | Box 2 (Sai): {b2} | Box 3 (Rỗng/Bể): {b3} | Trôi an toàn: {missed}")
    print("-" * 72)


def make_10_pocket_states(pocket_ok=10, pocket_empty=0, pocket_wrong=0, pockets_list=None, parent_bbox=None, is_broken=False):
    """
    Tạo mảng 10 trạng thái cho 10 Word Lamp (D310..D319) trên HMI:
      0 = THIẾU (EMPTY - Đỏ)
      1 = ĐẠT (OK - Xanh lá)
      2 = SAI (WRONG - Vàng cam)
      3 = VỠ / BỂ / MÓP (BROKEN - Xám / Tím / Đỏ sẫm)
    """
    if pockets_list and len(pockets_list) > 0 and parent_bbox:
        bx1, by1, bx2, by2 = parent_bbox
        bw = max(1.0, float(bx2 - bx1))
        bh = max(1.0, float(by2 - by1))
        slots = [None] * 10

        for p in pockets_list:
            cls = p.get("class_name")
            p_bbox = p.get("bbox_xyxy_px")
            conf = p.get("confidence", 0.5)
            if not p_bbox:
                continue
            pcx = (p_bbox[0] + p_bbox[2]) / 2.0
            pcy = (p_bbox[1] + p_bbox[3]) / 2.0

            col = int((pcx - bx1) / (bw / 5.0))
            col = max(0, min(4, col))
            row = 0 if pcy < (by1 + bh / 2.0) else 1
            slot = row * 5 + col

            if 0 <= slot < 10:
                current = slots[slot]
                if current is None:
                    slots[slot] = (cls, conf)
                else:
                    curr_cls, curr_conf = current
                    is_new_defect = cls in ("pocket_empty", "pocket_wrong")
                    is_curr_defect = curr_cls in ("pocket_empty", "pocket_wrong")
                    if is_new_defect and not is_curr_defect:
                        slots[slot] = (cls, conf)
                    elif is_new_defect == is_curr_defect and conf > curr_conf:
                        slots[slot] = (cls, conf)

        states = [1] * 10
        for slot in range(10):
            item = slots[slot]
            if item:
                cls, _ = item
                if cls == "pocket_empty":
                    states[slot] = 0
                elif cls == "pocket_wrong":
                    states[slot] = 2
                elif cls == "pocket_ok":
                    states[slot] = 1
            else:
                # Slot khuyết túi thuốc
                if is_broken:
                    states[slot] = 3
                elif pocket_empty > 0:
                    states[slot] = 0
                else:
                    states[slot] = 1
        return states

    # Fallback khi không có danh sách bbox chi tiết
    if is_broken:
        states = [3] * 10
        idx = 0
        for _ in range(min(pocket_ok, 10)):
            states[idx] = 1
            idx += 1
        for _ in range(min(pocket_wrong, max(0, 10 - idx))):
            states[idx] = 2
            idx += 1
        for _ in range(min(pocket_empty, max(0, 10 - idx))):
            states[idx] = 0
            idx += 1
        return states

    states = [1] * 10
    idx = 0
    for _ in range(min(pocket_empty, 10)):
        states[idx] = 0
        idx += 1
    for _ in range(min(pocket_wrong, max(0, 10 - idx))):
        states[idx] = 2
        idx += 1
    return states


def _normalize_speed_keys(cal, speed_mm_min, robot_speed_mm_min=None):
    speed_key = str(int(round(speed_mm_min))) if speed_mm_min and speed_mm_min > 0 else "2000"
    r_spd = robot_speed_mm_min if (robot_speed_mm_min and robot_speed_mm_min >= 1000.0) else float(cal.get("y_axis_speed_mm_min", 20000.0))
    if abs(r_spd - 10000.0) <= 1000.0:
        robot_key = "10000"
    elif abs(r_spd - 20000.0) <= 1000.0:
        robot_key = "20000"
    else:
        robot_key = str(int(round(r_spd)))
    return speed_key, robot_key, f"{speed_key}_R{robot_key}"


def _handle_console_key(base_distance_mm, cal, speed_mm_min=2000.0, robot_speed_mm_min=None):
    if msvcrt is None:
        return False
    changed = False
    speed_key, robot_key, combo_key = _normalize_speed_keys(cal, speed_mm_min, robot_speed_mm_min)
    by_speed = cal.setdefault("learned_lead_times_by_speed", {})
    by_combo = cal.setdefault("learned_lead_times_by_combo", {})
    try:
        while msvcrt.kbhit():
            ch = msvcrt.getwch()
            if ch in ('+', '=', 'w', 'W'):
                cal["distance_offset_mm"] = round(max(-20.0, min(20.0, cal["distance_offset_mm"] + 0.5)), 2)
                changed = True
                print(f"\n[CHỈNH NHANH +0.5mm] Cự ly đón mới = {base_distance_mm + cal['distance_offset_mm']:.1f} mm (bù {cal['distance_offset_mm']:+.1f}mm)")
            elif ch in ('-', '_', 's', 'S'):
                cal["distance_offset_mm"] = round(max(-20.0, min(20.0, cal["distance_offset_mm"] - 0.5)), 2)
                changed = True
                print(f"\n[CHỈNH NHANH -0.5mm] Cự ly đón mới = {base_distance_mm + cal['distance_offset_mm']:.1f} mm (bù {cal['distance_offset_mm']:+.1f}mm)")
            elif ch in ('a', 'A'):
                cal["y_bias_mm"] = round(max(-15.0, min(15.0, cal["y_bias_mm"] - 0.5)), 2)
                changed = True
                print(f"\n[CHỈNH NHANH Y -0.5mm] Y_BIAS = {cal['y_bias_mm']:+.1f} mm")
            elif ch in ('d', 'D'):
                cal["y_bias_mm"] = round(max(-15.0, min(15.0, cal["y_bias_mm"] + 0.5)), 2)
                changed = True
                print(f"\n[CHỈNH NHANH Y +0.5mm] Y_BIAS = {cal['y_bias_mm']:+.1f} mm")
            elif ch in ('q', 'Q'):
                cur_wp = float(cal.get("waitpick_lead_s", PICK_WAIT_DEFAULT_LEAD_S))
                cal["waitpick_lead_s"] = round(max(0.10, min(1.50, cur_wp - 0.010)), 3)
                ADAPTIVE_LEAD_TIMES["PICK_WAIT"] = cal["waitpick_lead_s"]
                combo_dict = by_combo.setdefault(combo_key, {})
                combo_dict["PICK_WAIT"] = cal["waitpick_lead_s"]
                combo_dict.setdefault("HOME", float(cal.get("home_lead_s", HOME_DEFAULT_LEAD_S)))
                if robot_key == "20000":
                    spd_dict = by_speed.setdefault(speed_key, {})
                    spd_dict["PICK_WAIT"] = cal["waitpick_lead_s"]
                    spd_dict.setdefault("HOME", float(cal.get("home_lead_s", HOME_DEFAULT_LEAD_S)))
                changed = True
                print(f"\n[CHỈNH NHANH PICK_WAIT @ Băng tải {speed_key} / Robot {robot_key}: -0.010s] Lead Time chờ Điểm Gắp = {cal['waitpick_lead_s']:.3f} s (phóng trễ hơn)")
            elif ch in ('e', 'E'):
                cur_wp = float(cal.get("waitpick_lead_s", PICK_WAIT_DEFAULT_LEAD_S))
                cal["waitpick_lead_s"] = round(max(0.10, min(1.50, cur_wp + 0.010)), 3)
                ADAPTIVE_LEAD_TIMES["PICK_WAIT"] = cal["waitpick_lead_s"]
                combo_dict = by_combo.setdefault(combo_key, {})
                combo_dict["PICK_WAIT"] = cal["waitpick_lead_s"]
                combo_dict.setdefault("HOME", float(cal.get("home_lead_s", HOME_DEFAULT_LEAD_S)))
                if robot_key == "20000":
                    spd_dict = by_speed.setdefault(speed_key, {})
                    spd_dict["PICK_WAIT"] = cal["waitpick_lead_s"]
                    spd_dict.setdefault("HOME", float(cal.get("home_lead_s", HOME_DEFAULT_LEAD_S)))
                changed = True
                print(f"\n[CHỈNH NHANH PICK_WAIT @ Băng tải {speed_key} / Robot {robot_key}: +0.010s] Lead Time chờ Điểm Gắp = {cal['waitpick_lead_s']:.3f} s (phóng sớm hơn)")
            elif ch in ('z', 'Z'):
                cur_hm = float(cal.get("home_lead_s", HOME_DEFAULT_LEAD_S))
                cal["home_lead_s"] = round(max(0.30, min(LEAD_TIME_MAX_S, cur_hm - 0.010)), 3)
                ADAPTIVE_LEAD_TIMES["HOME"] = cal["home_lead_s"]
                combo_dict = by_combo.setdefault(combo_key, {})
                combo_dict["HOME"] = cal["home_lead_s"]
                combo_dict.setdefault("PICK_WAIT", float(cal.get("waitpick_lead_s", PICK_WAIT_DEFAULT_LEAD_S)))
                if robot_key == "20000":
                    spd_dict = by_speed.setdefault(speed_key, {})
                    spd_dict["HOME"] = cal["home_lead_s"]
                    spd_dict.setdefault("PICK_WAIT", float(cal.get("waitpick_lead_s", PICK_WAIT_DEFAULT_LEAD_S)))
                changed = True
                print(f"\n[CHỈNH NHANH HOME @ Băng tải {speed_key} / Robot {robot_key}: -0.010s] Lead Time từ HOME = {cal['home_lead_s']:.3f} s (phóng trễ hơn)")
            elif ch in ('c', 'C'):
                cur_hm = float(cal.get("home_lead_s", HOME_DEFAULT_LEAD_S))
                cal["home_lead_s"] = round(max(0.30, min(LEAD_TIME_MAX_S, cur_hm + 0.010)), 3)
                ADAPTIVE_LEAD_TIMES["HOME"] = cal["home_lead_s"]
                combo_dict = by_combo.setdefault(combo_key, {})
                combo_dict["HOME"] = cal["home_lead_s"]
                combo_dict.setdefault("PICK_WAIT", float(cal.get("waitpick_lead_s", PICK_WAIT_DEFAULT_LEAD_S)))
                if robot_key == "20000":
                    spd_dict = by_speed.setdefault(speed_key, {})
                    spd_dict["HOME"] = cal["home_lead_s"]
                    spd_dict.setdefault("PICK_WAIT", float(cal.get("waitpick_lead_s", PICK_WAIT_DEFAULT_LEAD_S)))
                changed = True
                print(f"\n[CHỈNH NHANH HOME @ Băng tải {speed_key} / Robot {robot_key}: +0.010s] Lead Time từ HOME = {cal['home_lead_s']:.3f} s (phóng sớm hơn)")
            elif ch == '0':
                cal["distance_offset_mm"] = 0.0
                cal["y_bias_mm"] = 0.0
                changed = True
                print(f"\n[RESET HIỆU CHỈNH] Cự ly đón = {base_distance_mm:.1f} mm | Y_BIAS = 0.0 mm")
        if changed:
            save_calibration(cal)
    except Exception:
        pass
    return changed


def _sync_lead_times_for_speed(cal, speed_mm_min, robot_speed_mm_min=None):
    speed_key, robot_key, combo_key = _normalize_speed_keys(cal, speed_mm_min, robot_speed_mm_min)
    ADAPTIVE_LEAD_TIMES.clear()
    ADAPTIVE_LEAD_TIMES.update(DEFAULT_LEAD_TIMES)
    by_combo = cal.get("learned_lead_times_by_combo", {})
    by_speed = cal.get("learned_lead_times_by_speed", {})
    saved = by_combo.get(combo_key) if isinstance(by_combo, dict) else None
    preset = DEFAULT_COMBO_LEAD_PROFILES.get(combo_key)
    if not isinstance(saved, dict) and preset is None:
        saved = by_speed.get(speed_key) if isinstance(by_speed, dict) else None
        preset = DEFAULT_SPEED_LEAD_PROFILES.get(speed_key)
    if isinstance(saved, dict):
        for k in ("HOME", "BOX1", "BOX2", "BOX3", "PICK_WAIT"):
            if k in saved and isinstance(saved[k], (int, float)):
                val = float(saved[k])
                min_lim = 0.10 if k == "PICK_WAIT" else (0.30 if k == "HOME" else LEAD_TIME_MIN_S)
                if min_lim <= val <= LEAD_TIME_MAX_S:
                    ADAPTIVE_LEAD_TIMES[k] = round(val, 3)
        if "HOME" not in saved and preset and "HOME" in preset:
            ADAPTIVE_LEAD_TIMES["HOME"] = round(float(preset["HOME"]), 3)
        if "PICK_WAIT" not in saved and preset and "PICK_WAIT" in preset:
            ADAPTIVE_LEAD_TIMES["PICK_WAIT"] = round(float(preset["PICK_WAIT"]), 3)
    elif preset:
        for k, v in preset.items():
            ADAPTIVE_LEAD_TIMES[k] = round(float(v), 3)
    else:
        ADAPTIVE_LEAD_TIMES["HOME"] = round(float(cal.get("home_lead_s", HOME_DEFAULT_LEAD_S)), 3)
        ADAPTIVE_LEAD_TIMES["PICK_WAIT"] = round(float(cal.get("waitpick_lead_s", PICK_WAIT_DEFAULT_LEAD_S)), 3)
    cal["home_lead_s"] = ADAPTIVE_LEAD_TIMES["HOME"]
    cal["waitpick_lead_s"] = ADAPTIVE_LEAD_TIMES["PICK_WAIT"]
    cal["y_axis_speed_mm_min"] = float(robot_key)
    return speed_key


def compute_vision_lag_compensation_s(
    cap_wall_ns,
    enc_wall_ns,
    cam_inf_ms=None,
    baseline_total_lag_ms=VISION_BASELINE_TOTAL_LAG_MS,
    baseline_inf_ms=VISION_BASELINE_INF_MS,
):
    """Return (extra_lag_s, measured_lag_ms, source_label) from camera capture to PLC encoder read."""
    if cap_wall_ns is not None and enc_wall_ns is not None:
        raw_lag_ms = (int(enc_wall_ns) - int(cap_wall_ns)) / 1_000_000.0
        if 0.0 <= raw_lag_ms <= 5000.0:
            extra_s = max(-0.050, min(0.800, (raw_lag_ms - float(baseline_total_lag_ms)) / 1000.0))
            return extra_s, raw_lag_ms, "WALL"
    if cam_inf_ms is not None:
        inf_ms = float(cam_inf_ms)
        extra_s = max(-0.030, min(0.600, (inf_ms - float(baseline_inf_ms)) / 1000.0))
        return extra_s, inf_ms, "INF"
    return 0.0, None, "NONE"


def run_industrial_daemon(pick_x_mm=PICK_X_MM, distance_mm=NOMINAL_DISTANCE_MM):
    cal = load_calibration()
    base_distance_mm = distance_mm
    effective_distance_mm = base_distance_mm + cal["distance_offset_mm"]
    initial_robot_speed = float(cal.get("y_axis_speed_mm_min", 20000.0) or 20000.0)
    _sync_lead_times_for_speed(cal, 2000.0, initial_robot_speed)

    print("=" * 72)
    print("BLISTER AI SYSTEM — DỊCH VỤ TỰ ĐỘNG HÓA CÔNG NGHIỆP THỜI GIAN THỰC")
    print("========================================================================")
    print("  Chế độ điều khiển    : 100% NÚT NHẤN TỦ ĐIỆN (X00 / X01) & MÀN HÌNH HMI")
    print("  Tốc độ vận hành      : Tự động đọc trực tiếp từ thanh ghi D58 của HMI/PLC")
    print("  Chế độ PLC Ladder    : Tự nhận diện SNAPPICK (chờ Box) / WAITPICK (chờ Điểm Gắp D200=55)")
    print(f"  Tọa độ X Điểm Gắp    : {pick_x_mm:.2f} mm | Cự ly đón: {effective_distance_mm:.1f} mm (bù {cal['distance_offset_mm']:+.1f}mm)")
    print(f"  Tâm chuẩn Trục Y     : {NOMINAL_Y_MM:.2f} mm (78445.6 um, Y_BIAS {cal['y_bias_mm']:+.1f}mm)")
    mode_label = "TỰ HỌC AI (BẬT)" if AUTO_ADAPTIVE_ENABLED else "CỐ ĐỊNH (Tắt AI tự chỉnh)"
    print(f"  Chế độ Lead Time     : {mode_label} | HOME={ADAPTIVE_LEAD_TIMES['HOME']:.3f}s | PICK_WAIT={ADAPTIVE_LEAD_TIMES['PICK_WAIT']:.3f}s")
    print("  Tinh chỉnh nóng      : [W]/[S]: Cự ly ±0.5mm | [Z]/[C]: HOME ±0.01s | [Q]/[E]: PICK_WAIT ±0.01s | [A]/[D]: Y ±0.5mm")
    print("  Tầng giám sát        : Web SCADA Dashboard (http://localhost:8000/dashboard/)")
    print("=" * 72)

    # Biến trạng thái máy
    is_running = False
    active_speed_mm_min = 2000.0
    active_robot_speed_mm_min = initial_robot_speed
    current_speed_mm_min = 0.0
    current_robot_speed_mm_min = initial_robot_speed
    v_belt_mm_s = 0.0
    total_exit_pulses = int(TOTAL_CONVEYOR_LENGTH_MM * PULSES_PER_MM)
    last_slow_plc_poll = 0.0
    d58_counts = 200000
    d320_word = int(round(initial_robot_speed))
    enc_wall_ns = None

    # 2 Hàng đợi độc lập
    blister_queue = []
    passthrough_queue = []
    armed_tracks = set()
    triggered_tracks = set()

    current_robot_pos = "HOME"
    robot_busy = False
    robot_target_item = None
    launch_t0 = 0
    touchdown_logged = False
    drop_logged = False
    drop_t0 = 0
    state40_t0 = None
    saw_state55 = False
    startup_homing_to_pick = False
    waitpick_mode_detected = False
    launch_base_lead_s = DEFAULT_LEAD_TIMES["HOME"]
    launch_y_comp_s = 0.0
    idle_timer_start = time.time()
    last_heartbeat_print = 0
    cycle_count = 0

    stats = {
        "total": 0,
        "ok_pass": 0,
        "box_1_partial": 0,
        "box_2_wrong": 0,
        "box_3_empty": 0,
        "missed": 0
    }
    latest_pockets = {
        "pocket_ok": 10,
        "pocket_empty": 0,
        "pocket_wrong": 0
    }

    scada_bridge = None
    latest_adaptation = {
        "pos_error_mm": 0.0,
        "target_box": "HOME",
        "lead_time": DEFAULT_LEAD_TIMES["HOME"],
        "message": f"Chế độ CỐ ĐỊNH ({effective_distance_mm:.1f} mm) — Đã tắt AI tự chỉnh Lead Time."
    }

    print("\n>>> [DAEMON KHỞI ĐỘNG THÀNH CÔNG] Đang kết nối PLC & chờ lệnh từ nút nhấn tủ điện...")
    print("    - Nhấn nút X00 (hoặc chạm START trên HMI) để BẮT ĐẦU CHẠY.")
    print("    - Nhấn nút X01 (hoặc chạm STOP trên HMI) để DỪNG MÁY AN TOÀN.\n")

    try:
        while True:
            if _handle_console_key(base_distance_mm, cal, active_speed_mm_min, active_robot_speed_mm_min):
                effective_distance_mm = base_distance_mm + cal["distance_offset_mm"]

            # 1. ĐỌC TRẠNG THÁI VẬN HÀNH THỜI GIAN THỰC TỪ PLC
            # (Trong lúc Robot đang bay, chỉ đọc D200 & D400 để đạt tốc độ quét ~100 Hz bắt trúng D200=30)
            try:
                now_mono = time.monotonic()
                d200 = read_d_words(200, 1)[0]
                curr_enc = read_d32(400)
                enc_wall_ns = time.time_ns()
                if not robot_busy and (now_mono - last_slow_plc_poll >= 0.25):
                    last_slow_plc_poll = now_mono
                    d58_counts = read_d32(58)
                    d320_word = read_d_words(320, 1)[0]
                    # Kiểm tra đồng bộ nút RESET SẢN LƯỢNG trên HMI (Khi HMI xóa D300=0 và D301=0):
                    d300_d301 = read_d_words(300, 2)
                    if d300_d301[0] == 0 and d300_d301[1] == 0 and stats["total"] > 0:
                        stats["total"] = 0
                        stats["ok_pass"] = 0
                        stats["box_1_partial"] = 0
                        stats["box_2_wrong"] = 0
                        stats["box_3_empty"] = 0
                        stats["missed"] = 0
                        try:
                            write_d_words(251, [0, 0, 0])
                        except Exception:
                            pass
                        print("\n>>> [ĐÃ ĐỒNG BỘ RESET HMI] Đã xóa toàn bộ sản lượng về 0 theo lệnh từ HMI!\n")
            except Exception as ex:
                time.sleep(0.5)
                continue

            # Quy đổi tốc độ băng tải từ D58 (100 counts = 1 mm/min) và tốc độ trục XYZ từ D320 (mm/min)
            plc_speed_mm_min = max(0.0, float(d58_counts) / 100.0)
            plc_robot_speed_mm_min = float(d320_word) if d320_word >= 1000 else active_robot_speed_mm_min
            if (not is_running) and (
                (plc_speed_mm_min > 0 and abs(plc_speed_mm_min - active_speed_mm_min) >= 50.0)
                or abs(plc_robot_speed_mm_min - active_robot_speed_mm_min) >= 100.0
            ):
                if plc_speed_mm_min > 0:
                    active_speed_mm_min = plc_speed_mm_min
                active_robot_speed_mm_min = plc_robot_speed_mm_min
                spd_key = _sync_lead_times_for_speed(cal, active_speed_mm_min, active_robot_speed_mm_min)
                print(
                    f"\n[HMI CHỌN TỔ HỢP {spd_key}_R{cal['y_axis_speed_mm_min']:.0f}] Nạp sẵn Lead Time: "
                    f"HOME={cal['home_lead_s']:.3f}s | PICK_WAIT={cal['waitpick_lead_s']:.3f}s | "
                    f"XYZ={cal['y_axis_speed_mm_min']:.0f} mm/min"
                )

            # -------------------------------------------------------------
            # SỰ KIỆN 1: NGƯỜI VẬN HÀNH BẤM NÚT ON (X00 / START HMI)
            # Bật máy đứng sẵn tại HOME (D200 = 10)
            # -------------------------------------------------------------
            if d200 == 10 and not is_running:
                is_running = True
                current_speed_mm_min = plc_speed_mm_min if plc_speed_mm_min > 0 else 2000.0
                current_robot_speed_mm_min = plc_robot_speed_mm_min
                active_speed_mm_min = current_speed_mm_min
                active_robot_speed_mm_min = current_robot_speed_mm_min
                v_belt_mm_s = current_speed_mm_min / 60.0
                _sync_lead_times_for_speed(cal, current_speed_mm_min, current_robot_speed_mm_min)

                print("\n" + "=" * 72)
                print(f">>> [LỆNH KHỞI ĐỘNG NHẬN ĐƯỢC TỪ TỦ ĐIỆN / HMI]")
                print(f"    Trạng thái PLC D200 : {d200} (SẴN SÀNG AUTO — ĐANG Ở HOME)")
                print(f"    Tốc độ đọc từ HMI   : {current_speed_mm_min:.0f} mm/min ({v_belt_mm_s:.2f} mm/s)")
                print(f"    Đang khởi tạo phiên giám sát thời gian thực trên Web SCADA...")

                # Mở cầu nối SCADA tương ứng tốc độ thực tế
                if FlyPickSCADABridge:
                    try:
                        if scada_bridge:
                            scada_bridge.close()
                        scada_bridge = FlyPickSCADABridge(speed_mm_min=current_speed_mm_min, enabled=True)
                        scada_bridge.start()
                    except Exception as e:
                        pass

                # Khởi động lại hàng đợi sạch sẽ & reset số lượng sản phẩm ca mới
                blister_queue.clear()
                passthrough_queue.clear()
                armed_tracks.clear()
                triggered_tracks.clear()
                startup_homing_to_pick = False
                waitpick_mode_detected = False
                saw_state55 = False
                state40_t0 = None
                current_robot_pos = "HOME"
                robot_busy = False
                idle_timer_start = time.time()
                stats["total"] = 0
                stats["ok_pass"] = 0
                stats["box_1_partial"] = 0
                stats["box_2_wrong"] = 0
                stats["box_3_empty"] = 0
                stats["missed"] = 0
                latest_pockets = {"pocket_ok": 0, "pocket_empty": 0, "pocket_wrong": 0}
                try:
                    write_d_words(300, [0, 0])
                    write_d_words(251, [0, 0, 0])
                    write_d_words(302, [0, 0, 0])
                    write_d_words(310, [1] * 10)
                except Exception:
                    pass

                # Tự động khởi động băng tải qua M14
                start_conveyor()
                print(f">>> [BĂNG TẢI KHỞI ĐỘNG] Lệnh M14 đã kích hoạt băng tải chạy liên tục ({current_speed_mm_min:.0f} mm/min)!")
                print(f">>> [HỆ THỐNG VÀO CA SẢN XUẤT] Sẵn sàng đón phôi vỉ thuốc trên băng tải!\n" + "=" * 72)

            # -------------------------------------------------------------
            # SỰ KIỆN 2: THAY ĐỔI TỐC ĐỘ ĐỘNG TRỰC TIẾP TRÊN HMI KHI ĐANG CHẠY
            # -------------------------------------------------------------
            if is_running and (
                (plc_speed_mm_min > 0 and abs(plc_speed_mm_min - current_speed_mm_min) >= 50.0)
                or abs(plc_robot_speed_mm_min - current_robot_speed_mm_min) >= 100.0
            ):
                if plc_speed_mm_min > 0:
                    current_speed_mm_min = plc_speed_mm_min
                current_robot_speed_mm_min = plc_robot_speed_mm_min
                active_speed_mm_min = current_speed_mm_min
                active_robot_speed_mm_min = current_robot_speed_mm_min
                v_belt_mm_s = current_speed_mm_min / 60.0
                spd_key = _sync_lead_times_for_speed(cal, current_speed_mm_min, current_robot_speed_mm_min)
                print(
                    f"\n[HMI TỐC ĐỘ THAY ĐỔI -> {spd_key}_R{cal['y_axis_speed_mm_min']:.0f} ({v_belt_mm_s:.2f} mm/s)] "
                    f"Tự động nạp Lead Time: HOME={cal['home_lead_s']:.3f}s | PICK_WAIT={cal['waitpick_lead_s']:.3f}s | "
                    f"XYZ={cal['y_axis_speed_mm_min']:.0f} mm/min"
                )

            # -------------------------------------------------------------
            # SỰ KIỆN 3: NGƯỜI VẬN HÀNH BẤM NÚT OFF (X01 / STOP HMI)
            # D200 trở về 0 (IDLE / STOP)
            # -------------------------------------------------------------
            if d200 == 0 and is_running:
                is_running = False
                startup_homing_to_pick = False
                waitpick_mode_detected = False
                saw_state55 = False
                robot_busy = False
                print("\n" + "=" * 72)
                print(f">>> [LỆNH DỪNG NHẬN ĐƯỢC TỪ TỦ ĐIỆN / HMI]")
                print(f"    Trạng thái PLC D200 : {d200} (DỪNG AUTO)")
                stop_conveyor()
                print_stats(stats)
                if scada_bridge:
                    scada_bridge.close()
                    scada_bridge = None
                latest_adaptation = {
                    "pos_error_mm": 0.0,
                    "target_box": "HOME",
                    "lead_time": DEFAULT_LEAD_TIMES["HOME"],
                    "message": f"Chế độ CỐ ĐỊNH ({effective_distance_mm:.1f} mm) — Đã tắt AI tự chỉnh Lead Time."
                }
                print(">>> [MÁY ĐÃ DỪNG AN TOÀN] Băng tải dừng (M15), hệ thống trở về trạng thái Standby chờ lệnh ON tiếp theo...\n" + "=" * 72)

            # -------------------------------------------------------------
            # KHI MÁY ĐANG CHẠY AUTO (is_running = True)
            # -------------------------------------------------------------
            if is_running:
                # Gửi nhịp giữ tươi SCADA
                if scada_bridge:
                    scada_bridge.tick_heartbeat(
                        current_enc=curr_enc,
                        robot_pos=current_robot_pos,
                        queue_len=len(blister_queue) + len(passthrough_queue),
                        stats=stats,
                        latest_adaptation=latest_adaptation,
                        latest_pockets=latest_pockets
                    )

                # =========================================================
                # BƯỚC 1: CAMERA VISION THỜI GIAN THỰC (BẮT VỈ QUA VẠCH ẢO)
                # =========================================================
                obj, cam_inf_ms, cap_wall_ns = read_camera_live_telemetry()
                if obj and obj.get("track_state") == "CONFIRMED":
                    tid = obj.get("track_id")
                    center = obj.get("center_px", [0, 0])
                    v = center[1]

                    if v > (TRIGGER_LINE_V + HYSTERESIS_V) and tid not in triggered_tracks:
                        armed_tracks.add(tid)

                    if (tid in armed_tracks or tid not in triggered_tracks) and v <= TRIGGER_LINE_V and tid not in triggered_tracks:
                        triggered_tracks.add(tid)
                        armed_tracks.discard(tid)

                        # Lấy số lượng túi thuốc thực tế từ AI YOLO (không ép cứng 10 viên để nhận diện vỉ vỡ/bể)
                        pockets_list = obj.get("pockets") or []
                        parent_bbox = obj.get("bbox_xyxy_px")
                        raw_counts = obj.get("live_pocket_counts") or {}
                        pocket_ok = int(raw_counts.get("pocket_ok", 0))
                        pocket_empty = int(raw_counts.get("pocket_empty", 0))
                        pocket_wrong = int(raw_counts.get("pocket_wrong", 0))
                        total_pockets_found = pocket_ok + pocket_empty + pocket_wrong
                        cls_name = obj.get("raw_yolo_class", "unknown")
                        conf = obj.get("confidence", 0.0)

                        latest_pockets = {
                            "pocket_ok": pocket_ok,
                            "pocket_empty": pocket_empty,
                            "pocket_wrong": pocket_wrong
                        }

                        # Phân loại 4 đích chuẩn xác
                        is_broken = False
                        if pocket_wrong > 0:
                            is_ok = False
                            target_box = 2
                            category_name = f"VỈ SAI VIÊN ({pocket_wrong} viên sai)"
                            action_str = "VỈ SAI VIÊN -> GẮP VÀO BOX 2 (Point 7)"
                        elif pocket_empty >= 8 or (pocket_ok == 0 and pocket_empty > 0):
                            is_ok = False
                            target_box = 3
                            category_name = "VỈ RỖNG HOÀN TOÀN"
                            action_str = "VỈ RỖNG -> GẮP VÀO BOX 3 (Point 8)"
                        elif cls_name == "blister_partial" or (total_pockets_found < 10 and pocket_empty == 0 and pocket_wrong == 0):
                            is_ok = False
                            is_broken = True
                            target_box = 3
                            category_name = f"VỈ BỂ / MÓP VIÊN ({pocket_ok}/10 viên)"
                            action_str = "VỈ BỂ / MÓP -> GẮP VÀO BOX 3 (Point 8)"
                        elif pocket_empty > 0:
                            is_ok = False
                            target_box = 1
                            category_name = f"VỈ THIẾU VIÊN ({pocket_empty} túi trống)"
                            action_str = "VỈ THIẾU VIÊN -> GẮP VÀO BOX 1 (Point 6)"
                        elif pocket_ok == 10 and pocket_empty == 0 and pocket_wrong == 0:
                            is_ok = True
                            target_box = None
                            category_name = "VỈ ĐẠT (OK / 10 viên đủ)"
                            action_str = "VỈ ĐẠT (OK) -> PASS-THROUGH (ĐI THẲNG RA CUỐI BĂNG TẢI — KHÔNG GẮP)"
                        else:
                            is_ok = False
                            is_broken = True
                            target_box = 3
                            category_name = f"VỈ KHÔNG ĐẠT ({cls_name})"
                            action_str = "VỈ KHÔNG ĐẠT -> GẮP VÀO BOX 3 (Point 8)"

                        # Tạo mảng trạng thái 10 túi thuốc cho HMI:
                        # 0 = EMPTY, 1 = OK, 2 = WRONG, 3 = BROKEN
                        pocket_states = make_10_pocket_states(
                            pocket_ok=pocket_ok,
                            pocket_empty=pocket_empty,
                            pocket_wrong=pocket_wrong,
                            pockets_list=pockets_list,
                            parent_bbox=parent_bbox,
                            is_broken=is_broken
                        )

                        # Cập nhật ngay các thanh ghi D302-D304 & D310-D319 cho HMI
                        try:
                            write_d_words(302, [
                                pocket_ok,
                                pocket_empty,
                                pocket_wrong
                            ])
                            write_d_words(310, pocket_states)
                        except Exception:
                            pass

                        cycle_count += 1
                        # Bù độ lố vạch Trigger ảo + bù chính xác độ trễ từ lúc chụp Basler đến lúc đọc Encoder (WALL), fallback INF
                        v_overshoot_px = max(0.0, TRIGGER_LINE_V - float(v))
                        v_overshoot_mm = min(MAX_V_OVERSHOOT_COMP_MM, v_overshoot_px * SCALE_V_TO_X_MM)
                        vision_lag_comp_mm = 0.0
                        extra_lag_s, measured_lag_ms, lag_src = compute_vision_lag_compensation_s(
                            cap_wall_ns, enc_wall_ns, cam_inf_ms
                        )
                        if v_belt_mm_s > 0 and lag_src != "NONE":
                            vision_lag_comp_mm = extra_lag_s * v_belt_mm_s
                        e_capture = curr_enc - int(round((v_overshoot_mm + vision_lag_comp_mm) * PULSES_PER_MM))
                        e_intercept = e_capture + int(effective_distance_mm * PULSES_PER_MM)
                        e_exit = e_capture + total_exit_pulses

                        # Tính bù ngang Y quanh tâm gắp chuẩn 78.4456 mm (78445.6 um - cặp 2 đầu hút)
                        u_px = center[0]
                        delta_u = u_px - REF_U_PX
                        delta_y_mm = Y_SIGN * (delta_u * SCALE_U_TO_Y_MM)
                        target_y_mm = max(Y_MIN_SAFE_MM, min(Y_MAX_SAFE_MM, NOMINAL_Y_MM + Y_BIAS_MM + cal["y_bias_mm"] + delta_y_mm))

                        item = {
                            "id": tid,
                            "seq": cycle_count,
                            "class": cls_name,
                            "conf": conf,
                            "pockets": latest_pockets,
                            "category": category_name,
                            "target_box": target_box,
                            "is_ok": is_ok,
                            "e_capture": e_capture,
                            "e_intercept": e_intercept,
                            "e_exit": e_exit,
                            "u_px": u_px,
                            "delta_y_mm": delta_y_mm,
                            "target_y_mm": target_y_mm
                        }

                        if is_ok:
                            passthrough_queue.append(item)
                            stats["ok_pass"] += 1
                        else:
                            blister_queue.append(item)
                            if target_box == 1:
                                stats["box_1_partial"] += 1
                            elif target_box == 2:
                                stats["box_2_wrong"] += 1
                            elif target_box == 3:
                                stats["box_3_empty"] += 1

                        total_ng = stats["box_1_partial"] + stats["box_2_wrong"] + stats["box_3_empty"]
                        stats["total"] = stats["ok_pass"] + total_ng

                        # PHÁT XUNG M-BIT CHO PLC LADDER TỰ ĐẾM CHUẨN XÁC QUA LỆNH INCP:
                        # (Không gọi write_d_words 300/251 ở đây để tránh lỗi cộng dồn trùng lặp +1 trên HMI)
                        try:
                            if is_ok:
                                write_m_bit(511, 1)  # Vỉ Đạt -> PLC Ladder: INCP D300 -> RST M511
                            elif target_box == 1:
                                write_m_bit(512, 1)  # Vỉ Thiếu -> Box 1 -> PLC Ladder: INCP D301, INCP D251 -> RST M512
                            elif target_box == 2:
                                write_m_bit(513, 1)  # Vỉ Sai -> Box 2 -> PLC Ladder: INCP D301, INCP D252 -> RST M513
                            elif target_box == 3:
                                write_m_bit(514, 1)  # Vỉ Bể/Hỏng/Rỗng -> Box 3 -> PLC Ladder: INCP D301, INCP D253 -> RST M514
                        except Exception:
                            pass

                        idle_timer_start = time.time()

                        total_q = len(blister_queue) + len(passthrough_queue)
                        print("\n" + "#" * 72)
                        print(f"[VỈ MỚI #{cycle_count}] Track: {tid} | Loại: {category_name} ({conf*100:.1f}%)")
                        print(f"  Pockets: OK={pocket_ok}, Thiếu={pocket_empty}, Sai={pocket_wrong} | Tổng đếm: {total_pockets_found}/10")
                        print(f"  Hành động: {action_str}")
                        lag_note = f"{lag_src}={measured_lag_ms:.0f}ms" if measured_lag_ms is not None else "N/A"
                        print(f"  Xung chốt E0 = {e_capture} (bù lố vạch: -{v_overshoot_mm:.2f}mm, bù trễ {lag_note}: {-vision_lag_comp_mm:+.2f}mm) | Tọa độ Trục Y bù = {target_y_mm:.2f} mm (lệch {delta_y_mm:+.2f}mm)")
                        print(f"  Hàng đợi: {total_q} vỉ (Cần gắp: {len(blister_queue)}, Trôi thẳng: {len(passthrough_queue)}) | Robot tại: {current_robot_pos}")
                        print("#" * 72)

                # =========================================================
                # BƯỚC 2A: GIÁM SÁT VỈ ĐẠT TRÔI THẲNG (KHÔNG BLOCK ROBOT)
                # =========================================================
                while passthrough_queue and curr_enc >= passthrough_queue[0]["e_exit"]:
                    ok_item = passthrough_queue.pop(0)
                    print(f"\n>>> [PASS-THROUGH HOÀN TẤT] Vỉ ĐẠT #{ok_item['id']} đã trôi ra cuối băng tải an toàn!")
                    print_stats(stats)
                    if scada_bridge:
                        scada_bridge.report_sorted_product(ok_item, curr_enc)

                # =========================================================
                # BƯỚC 2B: ROBOT FLY-PICK EXECUTOR (CHUYÊN BIỆT CHO VỈ LỖI)
                # =========================================================
                if not robot_busy:
                    # Tự về Home sau 10s không có vỉ lỗi mới (áp dụng cả khi đang chờ tại Điểm Gắp PICK_WAIT hay ở BOX1/2/3)
                    if len(blister_queue) == 0 and current_robot_pos != "HOME" and d200 == 10:
                        if time.time() - idle_timer_start > IDLE_HOME_TIMEOUT_S:
                            print(f"\n>>> [TỰ ĐỘNG VỀ HOME] Không có vỉ lỗi mới trong {IDLE_HOME_TIMEOUT_S:.0f}s. Đưa Robot từ {current_robot_pos} về Home Point 4...")
                            send_robot_go_home()
                            current_robot_pos = "HOME"
                            print(">>> [ROBOT ĐÃ VỀ HOME] Đang đỗ an toàn tại Point 4 (Home: 0, 0, 0).\n")

                    if blister_queue:
                        head = blister_queue[0]
                        delta = curr_enc - head["e_capture"]
                        pos_mm = delta / PULSES_PER_MM

                        # Cơ chế bảo vệ quá vùng đón an toàn (> 398mm)
                        if pos_mm > (effective_distance_mm + 30.0):
                            missed_item = blister_queue.pop(0)
                            stats["missed"] += 1
                            print(f"\n>>> [BỎ QUA AN TOÀN — TRÔI VỈ #{missed_item['id']}] Vỉ đã trôi tới {pos_mm:.1f}mm (>{effective_distance_mm + 30.0:.0f}mm do cấp sát nhau).")
                            print(f"    -> Tự động giải phóng Robot để đón vỉ lỗi tiếp theo đúng nhịp!")
                            if scada_bridge:
                                scada_bridge.report_sorted_product(missed_item, curr_enc)
                        elif (d200 == 10):
                            act_lead_s, base_lead_s, y_comp_s = compute_pick_lead_time(current_robot_pos, head["target_y_mm"], cal)
                            act_lead_dist_mm = v_belt_mm_s * act_lead_s
                            act_fire_dist_mm = effective_distance_mm - act_lead_dist_mm
                            act_fire_pulses = head["e_capture"] + int(act_fire_dist_mm * PULSES_PER_MM)

                            if curr_enc >= act_fire_pulses:
                                print(f"\n>>> [PHÓNG ROBOT FLY-PICK #{head['id']}] Vỉ đã đi {pos_mm:.1f}mm / Điểm phóng {act_fire_dist_mm:.1f}mm!")
                                if y_comp_s > 0:
                                    print(f"    Xuất phát từ: {current_robot_pos} (Lead Time: {act_lead_s:.3f}s = Gốc {base_lead_s:.3f}s + Bù Y {y_comp_s:.3f}s, Bù trôi: {act_lead_dist_mm:.1f}mm)")
                                else:
                                    print(f"    Xuất phát từ: {current_robot_pos} (Lead Time: {act_lead_s:.3f}s, Bù trôi: {act_lead_dist_mm:.1f}mm)")
                                print(f"    Mục tiêu: {head['category']} -> BOX {head['target_box']} (X={pick_x_mm:.2f}mm, Y={head['target_y_mm']:.2f}mm)")
                                print(f"    BĂNG TẢI TIẾP TỤC CHẠY ĐỒNG TỐC — ROBOT CẤT CÁNH ĐÓN ĐẦU!")

                                trigger_flypick_motion(
                                    box_id=head["target_box"],
                                    target_x_mm=pick_x_mm,
                                    target_y_mm=head["target_y_mm"],
                                    target_z_mm=20.0
                                )
                                launch_t0 = time.time()
                                robot_busy = True
                                robot_target_item = head
                                robot_launch_lead_s = act_lead_s
                                launch_base_lead_s = base_lead_s
                                launch_y_comp_s = y_comp_s
                                robot_launch_from = current_robot_pos
                                touchdown_logged = False
                                drop_logged = False
                                state40_t0 = None
                                saw_state55 = False

                else:
                    # Giám sát trạng thái Robot đang bay
                    elapsed = time.time() - launch_t0
                    delta = curr_enc - robot_target_item["e_capture"]
                    pos_mm = delta / PULSES_PER_MM

                    # 1. Tiếp đất Point 5 (D200 == 30, hoặc D200 == 35/40 nếu chu kỳ Snap-Pick chuyển qua 30 rất nhanh)
                    if d200 in (30, 35, 40) and not touchdown_logged:
                        touchdown_logged = True
                        touchdown_time = elapsed
                        touchdown_pos = pos_mm
                        pos_error = touchdown_pos - effective_distance_mm

                        print("\n" + "=" * 72)
                        if d200 == 30:
                            print(f">>> [TIẾP ĐẤT POINT 5] Robot tới Điểm Gắp sau {touchdown_time:.3f}s bay từ {robot_launch_from}!")
                        else:
                            print(f">>> [TIẾP ĐẤT POINT 5 • SNAP-PICK] Đã chạm & đang rút Z lên (D200={d200}, sau {touchdown_time:.3f}s)!")
                        print(f"    Vị trí vỉ thuốc thực tế: {touchdown_pos:.2f} mm | Mục tiêu: {effective_distance_mm:.1f} mm")
                        print(f"    Sai số đón đầu (Delta) : {pos_error:+.2f} mm")

                        tuning_action = ""
                        if not AUTO_ADAPTIVE_ENABLED:
                            if robot_launch_from == "PICK_WAIT":
                                tuning_action = (
                                    f"[CHẾ ĐỘ CỐ ĐỊNH • PICK_WAIT @ {current_speed_mm_min:.0f}_R{current_robot_speed_mm_min:.0f}] "
                                    f"Gốc={launch_base_lead_s:.3f}s + Bù Y={launch_y_comp_s:.3f}s "
                                    f"(nếu chạm sớm -> bấm [Q] giảm 0.01s; nếu chạm trễ -> bấm [E] tăng 0.01s)"
                                )
                            elif robot_launch_from == "HOME":
                                tuning_action = (
                                    f"[CHẾ ĐỘ CỐ ĐỊNH • HOME @ {current_speed_mm_min:.0f}_R{current_robot_speed_mm_min:.0f}] "
                                    f"Lead Time HOME={launch_base_lead_s:.3f}s "
                                    f"(nếu chạm sớm -> bấm [Z] giảm 0.01s; nếu chạm trễ -> bấm [C] tăng 0.01s)"
                                )
                            else:
                                fixed_lt = ADAPTIVE_LEAD_TIMES.get(robot_launch_from, DEFAULT_LEAD_TIMES.get("HOME", HOME_DEFAULT_LEAD_S))
                                tuning_action = f"[CHẾ ĐỘ CỐ ĐỊNH] Giữ nguyên Lead Time chuẩn {robot_launch_from}={fixed_lt:.3f}s (tắt AI tự chỉnh)."
                        elif d200 != 30:
                            tuning_action = f"[SNAP-PICK NHANH] Giữ nguyên Lead Time chuẩn để tránh lệch nhịp."
                        elif abs(pos_error) <= PERFECT_SYNC_TOLERANCE_MM:
                            tuning_action = f"[ĐỒNG TỐC HOÀN HẢO] Đón trúng tâm vỉ thuốc (sai số chỉ {pos_error:+.2f}mm)!"
                        elif abs(pos_error) <= 25.0:
                            # Tự học thích ứng trực tuyến (chỉ chạy khi AUTO_ADAPTIVE_ENABLED = True)
                            delta_lead = (pos_error / v_belt_mm_s) * ADAPTIVE_GAIN
                            current_lt = ADAPTIVE_LEAD_TIMES.get(robot_launch_from, 0.938)
                            new_lead = max(LEAD_TIME_MIN_S, min(LEAD_TIME_MAX_S, current_lt + delta_lead))
                            ADAPTIVE_LEAD_TIMES[robot_launch_from] = round(new_lead, 3)
                            speed_key, _, combo_key = _normalize_speed_keys(
                                cal, current_speed_mm_min, current_robot_speed_mm_min
                            )
                            cal.setdefault("learned_lead_times_by_combo", {})[combo_key] = dict(ADAPTIVE_LEAD_TIMES)
                            cal.setdefault("learned_lead_times_by_speed", {})[speed_key] = dict(ADAPTIVE_LEAD_TIMES)
                            save_calibration(cal)
                            if pos_error > 0:
                                tuning_action = f"[CHẬM NHỊP {pos_error:+.1f}mm] AI tự động bù Lead Time {robot_launch_from} lên {new_lead:.3f}s cho lần sau!"
                            else:
                                tuning_action = f"[SỚM NHỊP {abs(pos_error):.1f}mm] AI tự động giảm Lead Time {robot_launch_from} xuống {new_lead:.3f}s cho lần sau!"
                        else:
                            tuning_action = f"[CẢNH BÁO TRỄ DỒN HÀNG {pos_error:+.1f}mm] Giữ Lead Time chuẩn."

                        print(f"    -> {tuning_action}")
                        latest_adaptation = {
                            "pos_error_mm": round(pos_error, 2),
                            "target_box": robot_launch_from,
                            "lead_time": round(robot_launch_lead_s, 3),
                            "message": f"Sai số đón đầu (Delta) : {pos_error:+.2f} mm -> {tuning_action}"
                        }

                        print(f"    -> Van hút Y0 BẬT — Đang hút vỉ trên mặt băng tải đang chạy!")
                        print("=" * 72)

                    # Ghi nhận thời điểm Robot bắt đầu chuyển sang State 40 (phóng sang Box) và State 55 (bay về Điểm Gắp)
                    if d200 == 40 and state40_t0 is None:
                        state40_t0 = time.time()
                    if d200 == 55:
                        saw_state55 = True
                        waitpick_mode_detected = True

                    # 2. Xả vỉ vào Box thành công:
                    #    - PLC tự chuyển State 50, State 55 (về Điểm Gắp) hoặc State 10
                    #    - HOẶC Watchdog an toàn STATE40_WATCHDOG_S (nới lên 2.80s hỗ trợ khi giảm tốc độ Robot)
                    is_at_box = (d200 in (50, 55, 10)) or (d200 == 40 and state40_t0 is not None and (time.time() - state40_t0 >= STATE40_WATCHDOG_S))
                    if is_at_box and touchdown_logged and not drop_logged:
                        drop_logged = True
                        drop_t0 = time.time()
                        box_sorted = robot_target_item["target_box"]

                        # CHỦ ĐỘNG NGẮT GIÁC HÚT Y0: ĐẢM BẢO RELAY NHẢ 100% KỂ CẢ KHI LADDER CHƯA SỬA!
                        write_m_bit(1210, 0)
                        print(f"\n>>> [XẢ THÀNH CÔNG] Đã thả Vỉ #{robot_target_item['id']} vào BOX {box_sorted}! Van hút Y0 đã ngắt (Relay nhả vỉ).")
                        print_stats(stats)
                        if scada_bridge:
                            scada_bridge.report_sorted_product(robot_target_item, curr_enc)
                        # Ghi chú: M512, M513, M514 đã được phát xung tức thời ngay tại lúc Camera nhận diện vỉ lỗi (dòng 533)
                        # đồng bộ với xung M511 của Vỉ Đạt, do đó không phát xung lần 2 ở đây để tránh đếm trùng.

                        for idx, q_item in enumerate(blister_queue):
                            if q_item["id"] == robot_target_item["id"]:
                                blister_queue.pop(idx)
                                break

                    # 3. Chuẩn bị đón vỉ tiếp theo:
                    #    - Chu trình mới WAITPICK (D200 qua 55): chờ PLC bay về tới Điểm Gắp và tự về D200=10
                    #    - Chu trình cũ SNAPPICK (không có D200=55): đợi 0.20s tại Box rồi đứng chờ tại BOX{1/2/3}
                    if drop_logged:
                        if saw_state55:
                            wait_return_elapsed = time.time() - drop_t0
                            if d200 == 10 or wait_return_elapsed >= STATE55_WATCHDOG_S:
                                write_m_bit(1210, 0)
                                current_robot_pos = "PICK_WAIT"
                                if d200 != 10:
                                    print(f"\n[CẢNH BÁO] Quá {STATE55_WATCHDOG_S:.1f}s chưa thấy D200=10 sau STATE 55, giải phóng chu kỳ an toàn.")
                                    write_d_words(200, [10])
                                robot_busy = False
                                robot_target_item = None
                                drop_logged = False
                                state40_t0 = None
                                saw_state55 = False
                                idle_timer_start = time.time()
                                print(f">>> [ROBOT SẴN SÀNG TẠI ĐIỂM GẮP (PICK_WAIT)] Đã về chờ tại X={pick_x_mm:.2f}mm, Y={NOMINAL_Y_MM:.2f}mm (trong {wait_return_elapsed:.2f}s)!")
                        elif (time.time() - drop_t0 >= 0.20):
                            box_sorted = robot_target_item["target_box"]
                            current_robot_pos = f"BOX{box_sorted}"

                            # Đảm bảo van hút Y0 chắc chắn ngắt
                            write_m_bit(1210, 0)

                            if d200 != 10:
                                write_d_words(200, [10])

                            robot_busy = False
                            robot_target_item = None
                            drop_logged = False
                            state40_t0 = None
                            saw_state55 = False
                            idle_timer_start = time.time()
                            print(f">>> [ROBOT SẴN SÀNG TẠI {current_robot_pos}] Đang đứng chờ tại BOX {box_sorted}!")

                if time.time() - last_heartbeat_print > 3.0:
                    q_len = len(blister_queue) + len(passthrough_queue)
                    print(f"[{time.strftime('%H:%M:%S')}] Băng tải đang chạy ({current_speed_mm_min:.0f} mm/min, D400={curr_enc}). Hàng đợi: {q_len} vỉ | Vị trí Robot: {current_robot_pos}...", end="\r")
                    last_heartbeat_print = time.time()

            else:
                # KHI MÁY ĐANG STANDBY (CHỜ LỆNH BẬT NÚT X00)
                if time.time() - last_heartbeat_print > 5.0:
                    print(f"[{time.strftime('%H:%M:%S')}] [CHẾ ĐỘ CHỜ STANDBY] Đang chờ nhấn nút ON (X00) tủ điện hoặc START HMI... (D200={d200}, D58={plc_speed_mm_min:.0f} mm/min)", end="\r")
                    last_heartbeat_print = time.time()
                time.sleep(0.05)

    except KeyboardInterrupt:
        print("\n\n[DỪNG DAEMON] Người vận hành tắt dịch vụ.")
        if scada_bridge:
            scada_bridge.close()
    except Exception as ex:
        print(f"\n[LỖI HỆ THỐNG] Ngoại lệ ngoài ý muốn: {ex}")
        if scada_bridge:
            scada_bridge.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BLISTER AI SYSTEM — Autonomous Industrial Daemon (PLC/HMI Driven)")
    parser.add_argument("--distance", type=float, default=NOMINAL_DISTANCE_MM, help="Cự ly vạch Camera đến Point 5 (mặc định: 374.0 mm)")
    parser.add_argument("--pick-x", type=float, default=PICK_X_MM, help="Tọa độ X Điểm Gắp Point 5 (mặc định: 130.0 mm)")
    args, _ = parser.parse_known_args()
    run_industrial_daemon(pick_x_mm=args.pick_x, distance_mm=args.distance)
