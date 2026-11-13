"""
BLISTER AI SYSTEM — SYNCHRONOUS HIGH-SPEED FLY-PICK & 4-WAY SORTING DAEMON
===========================================================================
Physical Sorting Specification:
  - Vỉ ĐẠT (OK / Full): PASS-THROUGH (Cho trôi thẳng ra cuối băng tải, KHÔNG GẮP).
  - Box 1 (Point 6): Vỉ thiếu viên (Missing / Partial).
  - Box 2 (Point 7): Vỉ sai viên (Wrong model).
  - Box 3 (Point 8): Vỉ bể / rỗng (Broken / Empty).

High-Speed Dynamic Intercept & Smart Staging Architecture:
  - Băng tải chạy liên tục không dừng (500, 1000 hoặc 2000 mm/min).
  - Camera Basler GigE bắt vỉ tại vạch kích hoạt ảo (v = 480 px), chốt xung E0.
  - Tốc độ QD75 tối ưu (Command speed 10,000 mm/min, Accel/Decel 300ms):
    Thời gian bay đón đầu thực tế ~0.90s - 1.03s!
  - Trục XYZ ở lại vị trí Box (Box 1, 2, 3) sau khi xả vỉ để sẵn sàng đón vỉ tiếp theo,
    tiết kiệm thời gian bay về Home giữa các vỉ liên tiếp.
  - Tự động điều chỉnh thời gian đón (Lead Time) theo vị trí xuất phát hiện tại (Home / Box 1 / Box 2 / Box 3).
  - Tự động quay về Home (Point 4) qua lệnh M16 nếu sau 10 giây băng tải không có vỉ mới.
"""
import sys
import os
import time
import json
import socket
import argparse
import subprocess
from pathlib import Path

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

# Base Pick Distance from Camera Line to Point 5 (Calibrated by user)
NOMINAL_DISTANCE_MM = 365.0

# Base Nominal Y Center on Belt
NOMINAL_Y_MM = 57.9
REF_U_PX = 648.0
SCALE_U_TO_Y_MM = 0.0772  # mm per pixel across belt

# Total Conveyor Length to Exit (for Pass-through completion)
TOTAL_CONVEYOR_LENGTH_MM = 510.0

# Idle Auto-Home timeout in seconds
IDLE_HOME_TIMEOUT_S = 10.0

STATUS_JSON_PATH = Path("D:/Blister_AI_System/.runtime/canonical_runtime/active_status.json")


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
    return [int.from_bytes(raw[i*2:(i+1)*2], "little") for i in range(count)]


def read_d32(addr):
    words = read_d_words(addr, 2)
    val = words[0] | (words[1] << 16)
    if val >= 2**31:
        val -= 2**32
    return val


def read_camera_latest_object():
    try:
        if STATUS_JSON_PATH.exists():
            with open(STATUS_JSON_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get("camera", {}).get("latest_object")
    except Exception:
        pass
    return None


def start_conveyor():
    write_m_bit(14, 1)
    time.sleep(0.05)
    write_m_bit(14, 0)


def stop_conveyor():
    write_m_bit(15, 1)
    time.sleep(0.05)
    write_m_bit(15, 0)


def trigger_flypick_motion(box_id=1, target_x_mm=130.0, target_y_mm=57.9, target_z_mm=20.0):
    x_counts = int(target_x_mm * 10000)
    y_counts = int(target_y_mm * 10000)
    z_counts = int(target_z_mm * 10000)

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


def send_robot_go_home():
    """Lệnh M16 đưa Robot về Point 4 (Home: 0, 0, 0) khi hàng đợi trống."""
    write_m_bit(16, 1)
    time.sleep(0.05)
    write_m_bit(16, 0)


# Bảng tham số Lead Time thích ứng trực tuyến (Đo thực nghiệm: Trục XY tới Point 5 rồi Trục Z hạ xuống)
ADAPTIVE_LEAD_TIMES = {
    "HOME": 1.385,  # Mốc thực tế mới: XY bay (~0.88s) + Trục Z hạ (~0.50s) = 1.385s
    "BOX1": 1.470,  # Từ Box 1 về Point 5 + Trục Z hạ = 1.470s
    "BOX2": 1.370,  # Từ Box 2 về Point 5 + Trục Z hạ = 1.370s
    "BOX3": 1.510   # Từ Box 3 về Point 5 + Trục Z hạ = 1.510s
}


def get_adaptive_lead_time(current_pos, user_lead=None):
    """Lấy thời gian đón đầu thích ứng từ vị trí hiện tại của Robot."""
    if user_lead is not None and user_lead > 0:
        return user_lead

    pos = str(current_pos).upper()
    return ADAPTIVE_LEAD_TIMES.get(pos, 1.40)


def run_flypick(
    speed_mm_min=1000.0,
    distance_mm=365.0,
    lead_time_s=None,
    y_nominal_mm=57.9,
    y_bias_mm=0.0,
    invert_y=False,
    force_box=None,
    enable_scada=True
):
    v_belt_mm_s = speed_mm_min / 60.0
    nominal_lead = get_adaptive_lead_time("HOME", lead_time_s)
    nominal_lead_dist = v_belt_mm_s * nominal_lead
    nominal_fire_dist = distance_mm - nominal_lead_dist

    total_pick_pulses = int(distance_mm * PULSES_PER_MM)
    total_exit_pulses = int(TOTAL_CONVEYOR_LENGTH_MM * PULSES_PER_MM)

    print("=" * 72)
    print("BLISTER AI SYSTEM — GẮP ĐỘNG FLY-PICK & PHÂN LOẠI ĐA ĐÍCH TỐC ĐỘ CAO")
    print(f"  Vận tốc băng tải     : {speed_mm_min:.0f} mm/min ({v_belt_mm_s:.2f} mm/s)")
    print(f"  Cự ly từ Camera -> P5: {distance_mm:.1f} mm (Thời gian trôi: {distance_mm / v_belt_mm_s:.2f}s)")
    print(f"  Thời gian bay chuẩn  : ~{nominal_lead:.2f}s (tự động điều chỉnh theo vị trí Home/Box 1/2/3)")
    print(f"  Điểm bắn đón đầu     : ~{nominal_fire_dist:.1f} mm (bù trôi ~{nominal_lead_dist:.1f} mm)")
    print(f"  Tâm ngang Y chuẩn    : {y_nominal_mm:.1f} mm (bias: {y_bias_mm:+.1f} mm, đảo chiều: {invert_y})")
    print("  Chiến lược vị trí    : ĐỨNG CHỜ TẠI BOX SAU KHI XẢ (Tự về Home sau 10s không có vỉ)")
    if force_box:
        print(f"  Chế độ hoạt động     : [TEST THỦ CÔNG] ÉP TOÀN BỘ VÀO BOX {force_box}")
    else:
        print(f"  Chế độ hoạt động     : [CHUẨN DỰ ÁN] Vỉ ĐẠT -> Pass-through, Vỉ LỖI -> Box 1/2/3")
        print("                         - Vỉ ĐẠT (OK): Trôi thẳng cuối băng tải (KHÔNG GẮP)")
        print("                         - Box 1: Vỉ thiếu viên (Missing / Partial)")
        print("                         - Box 2: Vỉ sai viên (Wrong model)")
        print("                         - Box 3: Vỉ bể / rỗng (Broken / Empty)")
    print("=" * 72)

    # 1. Ghi tốc độ băng tải vào thanh ghi D58 (đơn vị: 0.01 mm/min)
    speed_counts = int(speed_mm_min * 100)
    write_d_words(58, [speed_counts & 0xFFFF, (speed_counts >> 16) & 0xFFFF])
    print(f"[PLC] Đã ghi tốc độ D58 = {speed_counts} counts ({speed_mm_min:.0f} mm/min).")

    # 2. Khởi tạo trạng thái AUTO Sequencer D200 & Đảm bảo van hút Y0 ngắt
    write_m_bit(1210, 0) # Ngắt van hút Y0 ban đầu
    write_m_bit(502, 1)  # Reset về 0
    time.sleep(0.05)
    write_m_bit(500, 1)  # Đưa về 10 (READY)
    time.sleep(0.05)
    write_m_bit(1210, 0) # Khẳng định van hút ngắt
    d200 = read_d_words(200, 1)[0]
    print(f"[PLC] Trạng thái AUTO State Machine D200 = {d200} (10 = SẴN SÀNG). Van hút Y0 = OFF.")

    # 3. Khởi tạo liên kết Web SCADA
    scada_bridge = None
    if FlyPickSCADABridge and enable_scada:
        scada_bridge = FlyPickSCADABridge(speed_mm_min=speed_mm_min, enabled=True)
        scada_bridge.start()

    # 4. Khởi động băng tải chạy liên tục
    print("\n>>> [BĂNG TẢI KHỞI ĐỘNG] Băng tải đang chạy liên tục, không bao giờ dừng.")
    print(">>> [SẴN SÀNG ĐÓN VỈ] Hãy thả vỉ thuốc từ đầu băng tải (qua vùng Camera)!\n")
    start_conveyor()

    # 2 Hàng đợi độc lập (Dual Queue) để Vỉ ĐẠT không bao giờ làm nghẽn Robot
    blister_queue = []       # Vỉ LỖI cần Robot gắp (Box 1, 2, 3)
    passthrough_queue = []   # Vỉ ĐẠT (OK) chỉ cần theo dõi trôi ra cuối băng tải
    armed_tracks = set()
    triggered_tracks = set()

    current_robot_pos = "HOME"  # HOME, BOX1, BOX2, BOX3
    robot_busy = False
    robot_target_item = None
    launch_t0 = 0
    touchdown_logged = False
    drop_logged = False
    drop_t0 = 0
    idle_timer_start = time.time()
    last_print = 0
    cycle_count = 0

    stats = {
        "total": 0,
        "ok_pass": 0,
        "box_1_partial": 0,
        "box_2_wrong": 0,
        "box_3_empty": 0,
        "missed": 0
    }

    was_running = True

    try:
        while True:
            # Luôn đọc trạng thái PLC D200 và Encoder D400
            d200 = read_d_words(200, 1)[0]
            curr_enc = read_d32(400)

            # =========================================================
            # KIỂM SOÁT AN TOÀN: NÚT DỪNG / E-STOP TỦ ĐIỆN (X13 / M502)
            # =========================================================
            if d200 == 0:
                if was_running:
                    was_running = False
                    robot_busy = False
                    robot_target_item = None
                    drop_logged = False
                    touchdown_logged = False
                    blister_queue.clear()
                    passthrough_queue.clear()
                    armed_tracks.clear()
                    triggered_tracks.clear()
                    write_m_bit(1210, 0)  # Ngắt van hút Y0 lập tức

                    if scada_bridge:
                        scada_bridge.update_machine_status(running=False, speed=0.0, counter=curr_enc)

                    print("\n" + "=" * 72)
                    print(">>> [HỆ THỐNG ĐÃ DỪNG / E-STOP] Đã nhận tín hiệu Dừng từ nút tủ điện (X13) / HMI (M502)!")
                    print(f"    Trạng thái PLC: D200 = 0 | Băng tải & Robot dừng an toàn.")
                    print("    Web SCADA: STOP (Tốc độ: 0.0 mm/min).")
                    print("    Hệ thống đang TẠM DỪNG. Nhấn nút START (X10) trên tủ điện để chạy lại...")
                    print("=" * 72 + "\n")

                if scada_bridge:
                    scada_bridge.tick_heartbeat(
                        current_enc=curr_enc,
                        robot_pos="STOPPED",
                        queue_len=0,
                        stats=stats,
                        running=False,
                        speed=0.0
                    )

                if time.time() - last_print > 3.0:
                    print(f"[{time.strftime('%H:%M:%S')}] [DỪNG / E-STOP] Đang chờ nhấn nút START (X10 tủ điện / M500 HMI) để tiếp tục...", end="\r")
                    last_print = time.time()

                time.sleep(0.05)
                continue

            # =========================================================
            # TỰ ĐỘNG PHỤC HỒI KHI NHẤN START (X10 / M500 -> D200 = 10)
            # =========================================================
            if not was_running and d200 >= 10:
                was_running = True
                idle_timer_start = time.time()
                last_print = time.time()
                start_conveyor()
                if scada_bridge:
                    scada_bridge.update_machine_status(running=True, speed=speed_mm_min, counter=curr_enc)
                print("\n" + "=" * 72)
                print(f">>> [TÁI KHỞI ĐỘNG HỆ THỐNG] Đã nhận tín hiệu START từ nút X10 tủ điện / HMI (D200 = {d200})!")
                print(f"    Web SCADA & Băng tải: RUN ({speed_mm_min:.0f} mm/min).")
                print("    Sẵn sàng đón vỉ tiếp theo trên băng tải!")
                print("=" * 72 + "\n")

            if scada_bridge:
                scada_bridge.tick_heartbeat(
                    current_enc=curr_enc,
                    robot_pos=current_robot_pos,
                    queue_len=len(blister_queue) + len(passthrough_queue),
                    stats=stats,
                    running=True,
                    speed=speed_mm_min
                )

            # =========================================================
            # SECTION 1: ALWAYS-ON CAMERA INGESTION (Chạy liên tục mọi tick)
            # =========================================================
            obj = read_camera_latest_object()
            if obj and obj.get("track_state") == "CONFIRMED":
                tid = obj.get("track_id")
                center = obj.get("center_px", [0, 0])
                v = center[1]

                # Chuẩn bị kích hoạt khi vỉ ở dưới vạch kích hoạt
                if v > (TRIGGER_LINE_V + HYSTERESIS_V) and tid not in triggered_tracks:
                    armed_tracks.add(tid)

                # Kích hoạt chốt xung khi tâm vỉ cắt qua vạch ảo v = 480 px
                if (tid in armed_tracks or tid not in triggered_tracks) and v <= TRIGGER_LINE_V and tid not in triggered_tracks:
                    triggered_tracks.add(tid)
                    armed_tracks.discard(tid)

                    pockets = obj.get("live_pocket_counts") or {}
                    pocket_ok = pockets.get("pocket_ok", 0)
                    pocket_empty = pockets.get("pocket_empty", 0)
                    pocket_wrong = pockets.get("pocket_wrong", 0)
                    total_pockets_found = pocket_ok + pocket_empty + pocket_wrong
                    cls_name = obj.get("raw_yolo_class", "unknown")
                    conf = obj.get("confidence", 0.0)

                    # -------------------------------------------------
                    # QUY TẮC PHÂN LOẠI CHUẨN XÁC THEO BẢN CHẤT DỰ ÁN
                    # -------------------------------------------------
                    if force_box is not None:
                        is_ok = False
                        target_box = int(force_box)
                        category_name = f"TEST THỦ CÔNG -> BOX {target_box}"
                        action_str = f"MANUAL OVERRIDE -> GẮP VÀO BOX {target_box}"
                    elif pocket_wrong > 0:
                        # Vỉ có bất kỳ viên sai loại nào -> Bắt buộc vào Box 2
                        is_ok = False
                        target_box = 2
                        category_name = f"VỈ SAI VIÊN ({pocket_wrong} viên sai)"
                        action_str = f"VỈ SAI VIÊN -> GẮP VÀO BOX 2 (Point 7)"
                    elif pocket_empty >= 8 or (pocket_ok == 0 and pocket_empty > 0):
                        # Vỉ rỗng hoàn toàn -> Box 3
                        is_ok = False
                        target_box = 3
                        category_name = "VỈ RỖNG HOÀN TOÀN"
                        action_str = "VỈ RỖNG -> GẮP VÀO BOX 3 (Point 8)"
                    elif cls_name == "blister_partial" or (total_pockets_found < 10 and pocket_empty == 0):
                        # Vỉ bị bể/vỡ/móp viên: Không thấy túi rỗng nguyên vẹn mà thiếu hẳn pocket -> Box 3
                        is_ok = False
                        target_box = 3
                        category_name = f"VỈ BỂ / MÓP VIÊN ({pocket_ok}/10 viên)"
                        action_str = "VỈ BỂ / MÓP -> GẮP VÀO BOX 3 (Point 8)"
                    elif pocket_empty > 0:
                        # Vỉ thiếu viên (có túi rỗng nguyên vẹn) -> Box 1
                        is_ok = False
                        target_box = 1
                        category_name = f"VỈ THIẾU VIÊN ({pocket_empty} túi trống)"
                        action_str = "VỈ THIẾU VIÊN -> GẮP VÀO BOX 1 (Point 6)"
                    elif cls_name == "blister_full" and pocket_ok >= 10 and pocket_wrong == 0 and pocket_empty == 0:
                        # Vỉ ĐẠT: Đúng chuẩn 10 viên OK, 0 sai, 0 thiếu -> Cho trôi thẳng cuối băng tải
                        is_ok = True
                        target_box = None
                        category_name = "VỈ ĐẠT (OK / 10 viên đủ)"
                        action_str = "VỈ ĐẠT (OK) -> PASS-THROUGH (ĐI THẲNG RA CUỐI BĂNG TẢI — KHÔNG GẮP)"
                    else:
                        # Bất thường khác -> Gắp vào Box 3 để kiểm tra
                        is_ok = False
                        target_box = 3
                        category_name = f"VỈ KHÔNG ĐẠT ({cls_name})"
                        action_str = "VỈ KHÔNG ĐẠT -> GẮP VÀO BOX 3 (Point 8)"

                    cycle_count += 1
                    e_capture = curr_enc
                    e_intercept = e_capture + total_pick_pulses
                    e_exit = e_capture + total_exit_pulses

                    # Tính bù độ lệch ngang Trục Y từ Camera pixel
                    u_px = center[0]
                    delta_u = u_px - REF_U_PX
                    sign_y = -1.0 if invert_y else 1.0
                    delta_y_mm = sign_y * (delta_u * SCALE_U_TO_Y_MM)
                    target_y_mm = y_nominal_mm + y_bias_mm + delta_y_mm
                    target_y_mm = max(35.0, min(80.0, target_y_mm))

                    item = {
                        "id": tid,
                        "seq": cycle_count,
                        "class": cls_name,
                        "conf": conf,
                        "pockets": pockets,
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
                    else:
                        blister_queue.append(item)
                    idle_timer_start = time.time()  # Reset bộ đếm rảnh khi có phôi mới

                    total_q = len(blister_queue) + len(passthrough_queue)
                    print("\n" + "#" * 72)
                    print(f"[VỈ MỚI #{cycle_count}] Track: {tid} | Loại: {category_name} ({conf*100:.1f}%)")
                    print(f"  Pockets: OK={pocket_ok}, Thiếu={pocket_empty}, Sai={pocket_wrong} | Tổng đếm: {total_pockets_found}/10")
                    print(f"  Hành động: {action_str}")
                    print(f"  Xung chốt E0 = {e_capture} | Tọa độ Trục Y bù = {target_y_mm:.2f} mm (lệch {delta_y_mm:+.2f}mm)")
                    print(f"  Hàng đợi trên băng tải: {total_q} vỉ (Robot cần gắp: {len(blister_queue)}, Đạt trôi thẳng: {len(passthrough_queue)}) | Robot đang ở: {current_robot_pos}")
                    print("#" * 72)

            # =========================================================
            # SECTION 2A: NON-BLOCKING PASS-THROUGH HANDLER (VỈ ĐẠT)
            # =========================================================
            # Giám sát và ghi nhận vỉ ĐẠT ra cuối băng tải độc lập, không block Robot!
            while passthrough_queue and curr_enc >= passthrough_queue[0]["e_exit"]:
                ok_head = passthrough_queue.pop(0)
                stats["ok_pass"] += 1
                stats["total"] += 1
                print(f"\n>>> [PASS-THROUGH HOÀN TẤT] Vỉ ĐẠT #{ok_head['id']} đã trôi ra cuối băng tải an toàn!")
                print_stats(stats)
                if scada_bridge:
                    scada_bridge.report_sorted_product(ok_head, curr_enc)

            # =========================================================
            # SECTION 2B: SMART FIFO ROBOT FLY-PICK EXECUTOR (VỈ LỖI)
            # =========================================================
            if not robot_busy:
                # Kiểm tra auto-home khi hàng đợi gắp rảnh rỗi > 10s
                if len(blister_queue) == 0 and current_robot_pos != "HOME":
                    if time.time() - idle_timer_start > IDLE_HOME_TIMEOUT_S:
                        print(f"\n>>> [TỰ ĐỘNG VỀ HOME] Không có vỉ lỗi mới trong {IDLE_HOME_TIMEOUT_S:.0f}s. Đưa Robot từ {current_robot_pos} về Home Point 4...")
                        send_robot_go_home()
                        current_robot_pos = "HOME"
                        print(">>> [ROBOT ĐÃ VỀ HOME] Đang đỗ an toàn tại Point 4 (Home: 0, 0, 0).\n")

                if blister_queue:
                    head = blister_queue[0]

                    delta = curr_enc - head["e_capture"]
                    pos_mm = delta / PULSES_PER_MM

                    # CƠ CHẾ BẢO VỆ VÙNG ĐÓN AN TOÀN (Over-run Safety Protection):
                    # Nếu vỉ lỗi đã trôi vượt cự ly an toàn (> 395mm) do nạp dồn dập nhiều vỉ lỗi < 1.2s:
                    # Tự động bỏ qua vỉ này để tránh Robot lao theo nguy hiểm, giải phóng Robot cho vỉ tiếp theo!
                    if pos_mm > (distance_mm + 30.0):
                        missed_item = blister_queue.pop(0)
                        stats["missed"] += 1
                        stats["total"] += 1
                        print(f"\n>>> [BỎ QUA AN TOÀN — TRÔI VỈ #{missed_item['id']}] Vỉ đã trôi tới {pos_mm:.1f}mm (>395mm do cấp sát nhau).")
                        print(f"    -> Tự động giải phóng Robot để đón vỉ lỗi tiếp theo đúng nhịp!")
                        if scada_bridge:
                            scada_bridge.report_sorted_product(missed_item, curr_enc)
                    else:
                        # Tính lead time thích ứng từ vị trí Robot hiện tại
                        act_lead_s = get_adaptive_lead_time(current_robot_pos, lead_time_s)
                        act_lead_dist_mm = v_belt_mm_s * act_lead_s
                        act_fire_dist_mm = distance_mm - act_lead_dist_mm
                        act_fire_pulses = head["e_capture"] + int(act_fire_dist_mm * PULSES_PER_MM)

                        # Kiểm tra nếu vỉ đã đến Điểm Phóng Robot (Fire Point)
                        if curr_enc >= act_fire_pulses:
                            print(f"\n>>> [PHÓNG ROBOT FLY-PICK #{head['id']}] Vỉ đã đi {pos_mm:.1f}mm / Điểm phóng {act_fire_dist_mm:.1f}mm!")
                            print(f"    Xuất phát từ: {current_robot_pos} (Lead Time: {act_lead_s:.2f}s, Bù trôi: {act_lead_dist_mm:.1f}mm)")
                            print(f"    Mục tiêu: {head['category']} -> BOX {head['target_box']} (Y={head['target_y_mm']:.2f}mm)")
                            print(f"    BĂNG TẢI TIẾP TỤC CHẠY ĐỒNG TỐC — ROBOT CẤT CÁNH ĐÓN ĐẦU!")

                            trigger_flypick_motion(
                                box_id=head["target_box"],
                                target_x_mm=130.0,
                                target_y_mm=head["target_y_mm"],
                                target_z_mm=20.0
                            )
                            launch_t0 = time.time()
                            robot_busy = True
                            robot_target_item = head
                            robot_launch_lead_s = act_lead_s
                            robot_launch_from = current_robot_pos
                            touchdown_logged = False
                            drop_logged = False
                            state40_t0 = None

                if time.time() - last_print > 3.0:
                    q_len = len(blister_queue)
                    print(f"[{time.strftime('%H:%M:%S')}] Băng tải đang chạy ({speed_mm_min:.0f} mm/min, D400={curr_enc}). Hàng đợi: {q_len} vỉ | Vị trí Robot: {current_robot_pos}...", end="\r")
                    last_print = time.time()

            else:
                # Robot đang trong chu trình bay / gắp / thả
                d200 = read_d_words(200, 1)[0]
                if d200 == 0:
                    # E-Stop hoặc Dừng khẩn cấp giữa chu trình gắp
                    robot_busy = False
                    continue

                elapsed = time.time() - launch_t0
                delta = curr_enc - robot_target_item["e_capture"]
                pos_mm = delta / PULSES_PER_MM

                # 1. Ghi nhận khoảnh khắc tiếp đất Point 5 (D200 chuyển từ 20 sang 30)
                if d200 == 30 and not touchdown_logged:
                    touchdown_logged = True
                    touchdown_time = elapsed
                    touchdown_pos = pos_mm
                    pos_error = touchdown_pos - distance_mm

                    print("\n" + "=" * 72)
                    print(f">>> [TIẾP ĐẤT POINT 5] Robot tới Điểm Gắp sau {touchdown_time:.3f}s bay từ {robot_launch_from}!")
                    print(f"    Vị trí vỉ thuốc thực tế: {touchdown_pos:.2f} mm | Mục tiêu: {distance_mm:.1f} mm")
                    print(f"    Sai số đón đầu (Delta) : {pos_error:+.2f} mm")

                    if abs(pos_error) <= 2.0:
                        print(f"    -> [ĐỒNG TỐC HOÀN HẢO] Đón trúng tâm vỉ thuốc (sai số chỉ {pos_error:+.2f}mm)!")
                    elif abs(pos_error) <= 25.0:
                        # Thuật toán tự học thích ứng trực tuyến (Online Adaptive Learning)
                        delta_lead = (pos_error / v_belt_mm_s) * 0.5  # Học 50% độ lệch
                        current_lt = ADAPTIVE_LEAD_TIMES.get(robot_launch_from, 1.40)
                        new_lead = max(1.10, min(1.85, current_lt + delta_lead))
                        ADAPTIVE_LEAD_TIMES[robot_launch_from] = round(new_lead, 3)
                        if pos_error > 0:
                            print(f"    -> [CHẬM NHỊP {pos_error:+.1f}mm] AI tự động bù Lead Time {robot_launch_from} lên {new_lead:.3f}s cho vỉ tiếp theo!")
                        else:
                            print(f"    -> [SỚM NHỊP {abs(pos_error):.1f}mm] AI tự động giảm Lead Time {robot_launch_from} xuống {new_lead:.3f}s cho vỉ tiếp theo!")
                    else:
                        print(f"    -> [CẢNH BÁO TRỄ DỒN HÀNG {pos_error:+.1f}mm] Do các vỉ lỗi dồn sát nhau, giữ Lead Time chuẩn.")
                    print(f"    -> Van hút Y0 BẬT — Đang hút vỉ trên mặt băng tải đang chạy!")
                    print("=" * 72)

                # Ghi nhận thời điểm Robot bắt đầu chuyển sang State 40 (phóng sang Box)
                if d200 == 40 and state40_t0 is None:
                    state40_t0 = time.time()

                # 2. Khi Robot đã thả vỉ vào Box xong:
                #    - PLC tự chuyển sang State 50 hoặc 10
                #    - HOẶC Watchdog: Robot đã ở State 40 đủ thời gian bay sang Box (>= 0.95s)
                is_at_box = (d200 in (50, 10)) or (d200 == 40 and state40_t0 is not None and (time.time() - state40_t0 >= 0.95))
                if is_at_box and touchdown_logged and not drop_logged:
                    drop_logged = True
                    drop_t0 = time.time()
                    box_sorted = robot_target_item["target_box"]

                    # CHỦ ĐỘNG NGẮT GIÁC HÚT Y0: ĐẢM BẢO RELAY NHẢ 100% KỂ CẢ KHI LADDER CHƯA SỬA!
                    write_m_bit(1210, 0)
                    print(f"\n>>> [XẢ THÀNH CÔNG] Đã thả Vỉ #{robot_target_item['id']} vào BOX {box_sorted}! Van hút Y0 đã ngắt (Relay nhả vỉ).")

                    if box_sorted == 1:
                        stats["box_1_partial"] += 1
                    elif box_sorted == 2:
                        stats["box_2_wrong"] += 1
                    elif box_sorted == 3:
                        stats["box_3_empty"] += 1
                    stats["total"] += 1
                    print_stats(stats)
                    if scada_bridge:
                        scada_bridge.report_sorted_product(robot_target_item, curr_enc)

                    # Xóa phần tử đã hoàn thành khỏi hàng đợi gắp
                    for idx, q_item in enumerate(blister_queue):
                        if q_item["id"] == robot_target_item["id"]:
                            blister_queue.pop(idx)
                            break

                # 3. Sau khi xả vào Box (chờ 0.20s cho vỉ rơi tự do hoàn tất)
                # Đưa Robot về trạng thái READY (D200 = 10) ngay tại Box hiện tại!
                if drop_logged and (time.time() - drop_t0 >= 0.20):
                    box_sorted = robot_target_item["target_box"]
                    current_robot_pos = f"BOX{box_sorted}"

                    # Đảm bảo van hút Y0 chắc chắn ngắt
                    write_m_bit(1210, 0)

                    # Đảm bảo PLC trở về D200 = 10 để sẵn sàng đón vỉ tiếp theo
                    if d200 != 10:
                        write_d_words(200, [10])
                        write_m_bit(501, 1)

                    robot_busy = False
                    robot_target_item = None
                    drop_logged = False
                    state40_t0 = None
                    idle_timer_start = time.time()

                    print(f">>> [ROBOT SẴN SÀNG TẠI {current_robot_pos}] Robot đang đứng chờ tại BOX {box_sorted}!")
                    print(f"    Sẵn sàng đón vỉ tiếp theo ngay từ {current_robot_pos} (không cần về Home). Còn {len(blister_queue)} vỉ trên băng tải.\n")

                if robot_busy and robot_target_item is not None and (time.time() - last_print > 0.4):
                    print(f"[FLY-PICK #{robot_target_item['id']}] Bay T+{elapsed:4.2f}s | D200={d200} | Vị trí vỉ={pos_mm:.1f}/{distance_mm:.1f}mm | Hàng đợi={len(blister_queue)}")
                    last_print = time.time()

            # Giãn cách vòng lặp 10ms (100 Hz), hoàn toàn không block!
            time.sleep(0.01)

    except KeyboardInterrupt:
        print("\n\n[DỪNG HỆ THỐNG] Người vận hành nhấn dừng (Ctrl+C). Đang dừng băng tải an toàn...")
        stop_conveyor()
        if scada_bridge:
            scada_bridge.close()
        print("[ĐÃ DỪNG] Băng tải đã dừng. Thống kê phiên làm việc:")
        print_stats(stats)


def print_stats(stats):
    total = stats["total"]
    ok = stats["ok_pass"]
    b1 = stats["box_1_partial"]
    b2 = stats["box_2_wrong"]
    b3 = stats["box_3_empty"]
    yield_pct = (ok / total * 100.0) if total > 0 else 0.0
    print("-" * 72)
    print(f"  THỐNG KÊ PHÂN LOẠI: Tổng: {total} | Vỉ Đạt (Pass): {ok} ({yield_pct:.1f}%) | "
          f"Box 1 (Thiếu): {b1} | Box 2 (Sai): {b2} | Box 3 (Rỗng/Bể): {b3}")
    print("-" * 72)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BLISTER AI SYSTEM — Fly-Pick & Multi-Box Sorting")
    parser.add_argument("--speed", type=float, default=1000.0, help="Tốc độ băng tải mm/min (500, 1000, 2000; mặc định: 1000)")
    parser.add_argument("--distance", type=float, default=365.0, help="Cự ly từ vạch Camera đến Point 5 mm (mặc định: 365.0)")
    parser.add_argument("--lead", type=float, default=None, help="Thời gian bay Robot giây (mặc định: tự động tính theo vị trí Home/Box)")
    parser.add_argument("--y-nominal", type=float, default=57.9, help="Tọa độ Y chuẩn giữa băng tải mm (mặc định: 57.9)")
    parser.add_argument("--y-bias", type=float, default=0.0, help="Bù sai số cơ khí thủ công mm (vd: +2.0 hoặc -3.0)")
    parser.add_argument("--invert-y", action="store_true", help="Đảo chiều bù trục Y nếu chiều quét camera ngược hướng motor")
    parser.add_argument("--force-box", type=int, choices=[1, 2, 3], default=None, help="Ép gắp toàn bộ vỉ vào Box 1, 2 hoặc 3 để test cơ cấu (mặc định: None = Phân loại AI)")
    parser.add_argument("--no-scada", action="store_true", help="Tắt liên kết Web SCADA (chạy chế độ PLC độc lập)")
    args = parser.parse_args()

    run_flypick(
        speed_mm_min=args.speed,
        distance_mm=args.distance,
        lead_time_s=args.lead,
        y_nominal_mm=args.y_nominal,
        y_bias_mm=args.y_bias,
        invert_y=args.invert_y,
        force_box=args.force_box,
        enable_scada=not args.no_scada
    )
