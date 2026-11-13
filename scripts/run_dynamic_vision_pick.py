"""
Dynamic Vision Tracking & Compensated Pick Cycle
1. Reads live object detection and center (u, v) from active_status.json
2. Computes dynamic offsets (delta X, delta Y) to compensate for blister placement variation
3. Runs conveyor to dynamically calculated distance (compensating for arrival position)
4. Writes dynamic Y coordinate into D212 and triggers XYZ pick at true blister center
"""
import sys
import time
import json
import socket
import argparse
from pathlib import Path

PLC_IP = "192.168.0.10"
PLC_PORT = 5040

# Calibration: 100 mm = 1,073,334 pulses => ~10,733.34 pulses/mm
PULSES_PER_MM = 10733.34

# Nominal reference point (where Point 5: X=130, Y=57.9, Dist=360mm was centered)
REF_U = 648.0  # px (horizontal / lateral across conveyor)
REF_V = 470.0  # px (vertical / longitudinal along conveyor)

# Scale factors (mm per pixel, measured from live camera board coordinates)
SCALE_U_TO_Y_MM = 0.0772   # ~12.95 px/mm across conveyor width
SCALE_V_TO_X_MM = 0.0775   # ~12.90 px/mm along conveyor length

# Safe mechanical limits for Gantry Point 5
Y_NOMINAL_MM = 57.9
Y_MIN_SAFE_MM = 30.0
Y_MAX_SAFE_MM = 90.0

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
    if val >= 2**31: val -= 2**32
    return val

def read_m_bit(addr):
    body = bytes.fromhex("10 00 01 04 01 00") + addr.to_bytes(3, "little") + b"\x90\x01\x00"
    raw = send_mc(body)
    return (raw[0] >> 4) & 1

def get_live_camera_object(timeout_s=10.0):
    start_t = time.time()
    while time.time() - start_t < timeout_s:
        try:
            if STATUS_JSON_PATH.exists():
                with open(STATUS_JSON_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                cam = data.get("camera", {})
                obj = cam.get("latest_object")
                if obj and obj.get("center_px"):
                    return obj
        except Exception:
            pass
        time.sleep(0.05)
    return None

def run_dynamic_pick(
    nominal_distance_mm=360.0,
    speed_mm_min=500.0,
    box_id=1,
    invert_y=False,
    force_pick=True
):
    print("="*65)
    print("BLISTER AI SYSTEM — DYNAMIC VISION TRACKING & PICK CYCLE")
    print(f"Conveyor Speed : {speed_mm_min:.0f} mm/min")
    print(f"Base Distance  : {nominal_distance_mm:.1f} mm")
    print(f"Nominal Y      : {Y_NOMINAL_MM:.1f} mm")
    print("="*65)

    # 1. Acquire live blister detection from Camera
    print("[CAMERA] Waiting for blister under camera...")
    obj = get_live_camera_object(timeout_s=5.0)
    if not obj:
        print("[WARNING] No live object detected in active_status.json! Using nominal center.")
        u_px, v_px = REF_U, REF_V
        cls_name = "blister_manual"
        conf = 1.0
    else:
        u_px, v_px = obj["center_px"]
        cls_name = obj.get("raw_yolo_class", "unknown")
        conf = obj.get("confidence", 0.0)
        print(f"[DETECTED] Class='{cls_name}' (conf {conf:.3f}) at pixel ({u_px:.1f}, {v_px:.1f})")

    # 2. Compute dynamic spatial compensation
    delta_u = u_px - REF_U
    delta_v = v_px - REF_V

    # Lateral compensation (Trục Y)
    # If invert_y is set, flip sign
    sign_y = -1.0 if invert_y else 1.0
    delta_y_mm = sign_y * (delta_u * SCALE_U_TO_Y_MM)
    target_y_mm = Y_NOMINAL_MM + delta_y_mm
    # Clamp to safe physical limits
    target_y_mm = max(Y_MIN_SAFE_MM, min(Y_MAX_SAFE_MM, target_y_mm))

    # Longitudinal compensation (Trục X / Băng tải)
    # If blister was placed further downstream (v smaller) or upstream (v larger)
    delta_x_mm = delta_v * SCALE_V_TO_X_MM
    target_distance_mm = nominal_distance_mm + delta_x_mm
    # Clamp distance
    target_distance_mm = max(300.0, min(420.0, target_distance_mm))

    print(f"[COMPENSATION] Delta_u={delta_u:+.1f}px -> Delta_Y={delta_y_mm:+.2f}mm | Target Y = {target_y_mm:.2f} mm")
    print(f"[COMPENSATION] Delta_v={delta_v:+.1f}px -> Delta_X={delta_x_mm:+.2f}mm | Target Dist = {target_distance_mm:.2f} mm")

    # 3. Decision check: If OK blister and not force_pick -> pass through
    if cls_name == "blister_full" and not force_pick:
        print("\n>>> [DECISION: BLISTER OK] Vỉ ĐẠT -> Cho trôi qua cuối băng tải (Pass-through, KHÔNG GẮP)!")
        # Run conveyor past the end (e.g. 510 mm)
        target_distance_mm = 520.0

    # 4. Configure PLC Speed in D58
    speed_counts = int(speed_mm_min * 100)
    write_d_words(58, [speed_counts & 0xFFFF, (speed_counts >> 16) & 0xFFFF])

    # 5. Reset & Ready PLC State Machine (D200)
    d200 = read_d_words(200, 1)[0]
    if d200 != 10:
        write_m_bit(502, 1) # Reset
        time.sleep(0.05)
        write_m_bit(500, 1) # Auto Start
        time.sleep(0.05)
    print(f"[PLC] State Machine D200 = 10 (AUTO READY)")

    # 6. Start Conveyor
    start_encoder = read_d32(400)
    target_pulses = int(target_distance_mm * PULSES_PER_MM)
    print(f"\n>>> [CONVEYOR START] Pulsing M14 to run conveyor for {target_distance_mm:.1f} mm...")
    write_m_bit(14, 1)
    time.sleep(0.05)
    write_m_bit(14, 0)

    expected_sec = target_distance_mm / (speed_mm_min / 60.0)
    safety_timeout = expected_sec + 25.0
    start_t = time.time()
    last_print = 0
    stopped = False

    while time.time() - start_t < safety_timeout:
        curr_encoder = read_d32(400)
        delta = curr_encoder - start_encoder
        travelled_mm = delta / PULSES_PER_MM

        if time.time() - last_print >= 0.5:
            pct = min(100.0, (delta / target_pulses) * 100.0)
            elapsed = time.time() - start_t
            print(f"[{elapsed:4.1f}s] D400={curr_encoder:10d} | Delta={delta:8d} ({travelled_mm:5.1f} mm / {target_distance_mm:.1f} mm) [{pct:5.1f}%]")
            last_print = time.time()

        if delta >= target_pulses:
            print(f"\n>>> [TARGET ARRIVAL] Delta {delta} >= {target_pulses}! Stopping conveyor...")
            write_m_bit(15, 1)
            time.sleep(0.05)
            write_m_bit(15, 0)
            stopped = True
            break
        time.sleep(0.02)

    if not stopped:
        write_m_bit(15, 1)
        time.sleep(0.05)
        write_m_bit(15, 0)

    time.sleep(0.5)
    final_encoder = read_d32(400)
    actual_mm = (final_encoder - start_encoder) / PULSES_PER_MM
    print(f"[CONVEYOR STOPPED] Actual Traveled = {actual_mm:.2f} mm")

    if cls_name == "blister_full" and not force_pick:
        print("[COMPLETE] Blister exited safely to end of conveyor. PASS-THROUGH DONE!")
        return

    # 7. Execute Dynamic Pick & Place
    print("\n" + "="*65)
    print(f">>> [DYNAMIC ROBOT PICK] Moving to compensated target: X=130.0 mm, Y={target_y_mm:.2f} mm -> Box {box_id}")
    print("="*65)

    # In QD75, units are 0.1 um (10,000 counts per mm)
    target_x_mm = 130.0
    target_z_mm = 20.0

    x_counts = int(target_x_mm * 10000) # 0.1um
    y_counts = int(target_y_mm * 10000) # 0.1um
    z_counts = int(target_z_mm * 10000) # 0.1um

    words_d210_d216 = [
        x_counts & 0xFFFF, (x_counts >> 16) & 0xFFFF, # D210, D211 (X 32-bit)
        y_counts & 0xFFFF, (y_counts >> 16) & 0xFFFF, # D212, D213 (Y 32-bit DYNAMIC!)
        z_counts & 0xFFFF, (z_counts >> 16) & 0xFFFF, # D214, D215 (Z 32-bit)
        box_id                                         # D216 (Box destination)
    ]
    write_d_words(210, words_d210_d216)
    print(f"[PLC DATA] Written to D210..D216: X={target_x_mm}mm, Dynamic Y={target_y_mm:.2f}mm, Z={target_z_mm}mm -> Box {box_id}")

    # Pulse M510 (Blister Data Ready)
    print("[TRIGGER] Pulsing M510 (Blister Data Ready)...")
    write_m_bit(510, 1)

    state_names = {
        0: "IDLE / STOP",
        10: "AUTO READY",
        20: f"MOVING TO DYNAMIC POINT 5 (X={target_x_mm:.1f}, Y={target_y_mm:.1f})",
        30: "PICKING: LOWER Z & VACUUM Y0 ON",
        40: f"PLACING: MOVING TO BOX {box_id} & DROP",
        50: "CYCLE DONE"
    }

    last_state = -1
    pick_start_t = time.time()
    while time.time() - pick_start_t < 35.0:
        d200 = read_d_words(200, 1)[0]
        y0 = read_m_bit(1210)
        if d200 != last_state:
            print(f"[{time.time()-pick_start_t:4.1f}s] State Transition -> D200={d200}: {state_names.get(d200, f'State {d200}')} (Y0={y0})")
            last_state = d200

        if d200 == 40:
            time.sleep(2.0)
            print("[RESET] Placing completed. Resetting state machine to ready...")
            write_m_bit(502, 1)
            time.sleep(0.05)
            write_m_bit(500, 1)
            break
        time.sleep(0.1)

    print("\n" + "="*65)
    print("DYNAMIC PICK CYCLE COMPLETED! Check if suction cup hit true center.")
    print("="*65)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Dynamic Vision Tracking & Pick Cycle")
    parser.add_argument("--distance", type=float, default=360.0, help="Base conveyor distance in mm (default: 360.0)")
    parser.add_argument("--speed", type=float, default=500.0, help="Conveyor speed in mm/min (default: 500.0)")
    parser.add_argument("--box", type=int, default=1, help="Box ID (1, 2, or 3, default: 1)")
    parser.add_argument("--invert-y", action="store_true", help="Invert Y lateral compensation sign")
    parser.add_argument("--no-force-pick", action="store_true", help="Allow OK blisters to pass through without picking")
    args = parser.parse_args()

    run_dynamic_pick(
        nominal_distance_mm=args.distance,
        speed_mm_min=args.speed,
        box_id=args.box,
        invert_y=args.invert_y,
        force_pick=not args.no_force_pick
    )
