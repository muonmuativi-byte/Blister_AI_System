"""
Continuous Real-Time Streaming & Conveyor Tracking Daemon
1. Runs Conveyor continuously at configured speed (D58).
2. Monitors Camera live stream in real time.
3. When a blister is fed onto the belt and enters the Camera FOV:
   - Automatically detects and classifies the blister (OK vs NG).
   - Latches the belt encoder E0 = D400 on-the-fly.
   - Tracks the moving blister towards the Pick Zone (Point 5).
   - Stops conveyor right as blister arrives at Point 5.
   - Robot XYZ immediately picks and sorts into Box 1/2/3.
   - Automatically restarts the conveyor to receive the next blister!
4. Serves as the direct foundation for Synchronous Fly-Pick.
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

def execute_robot_pick(box_id=1, target_x_mm=130.0, target_y_mm=57.9, target_z_mm=20.0):
    x_counts = int(target_x_mm * 10000)
    y_counts = int(target_y_mm * 10000)
    z_counts = int(target_z_mm * 10000)

    words = [
        x_counts & 0xFFFF, (x_counts >> 16) & 0xFFFF,
        y_counts & 0xFFFF, (y_counts >> 16) & 0xFFFF,
        z_counts & 0xFFFF, (z_counts >> 16) & 0xFFFF,
        box_id
    ]
    write_d_words(210, words)
    # Pulse M510
    write_m_bit(510, 1)

    # Wait for completion
    pick_t0 = time.time()
    while time.time() - pick_t0 < 25.0:
        d200 = read_d_words(200, 1)[0]
        if d200 == 40:
            # Drop phase
            time.sleep(1.8)
            write_m_bit(502, 1) # Reset
            time.sleep(0.05)
            write_m_bit(500, 1) # Auto Start -> 10
            break
        time.sleep(0.1)

def run_continuous_daemon(
    distance_mm=360.0,
    speed_mm_min=500.0,
    force_pick_all=True
):
    print("="*65)
    print("BLISTER AI SYSTEM — CONTINUOUS STREAMING & TRACKING DAEMON")
    print(f"Conveyor Speed : {speed_mm_min:.0f} mm/min")
    print(f"Pick Distance  : {distance_mm:.1f} mm")
    print(f"Mode           : {'FORCE PICK ALL' if force_pick_all else 'AUTO SORT (OK PASS, NG PICK)'}")
    print("Press Ctrl+C to stop.")
    print("="*65)

    # 1. Setup Speed in D58
    speed_counts = int(speed_mm_min * 100)
    write_d_words(58, [speed_counts & 0xFFFF, (speed_counts >> 16) & 0xFFFF])

    # 2. Reset PLC state
    write_m_bit(502, 1)
    time.sleep(0.05)
    write_m_bit(500, 1)
    time.sleep(0.05)

    # 3. Start Conveyor
    print("\n>>> [CONVEYOR STARTED] Conveyor is running continuously.")
    print(">>> [READY] You can now feed blister packs from the inlet!\n")
    start_conveyor()

    state = "WAITING_FOR_BLISTER"
    processed_tracks = set()
    current_track_id = None
    e_capture = 0
    e_target_stop = 0
    target_box = 1
    last_print = 0
    cycle_count = 0

    try:
        while True:
            curr_enc = read_d32(400)

            if state == "WAITING_FOR_BLISTER":
                obj = read_camera_latest_object()
                if obj and obj.get("track_state") == "CONFIRMED":
                    tid = obj.get("track_id")
                    if tid and tid not in processed_tracks:
                        # New blister detected on moving belt!
                        current_track_id = tid
                        processed_tracks.add(tid)
                        e_capture = curr_enc
                        target_pulses = int(distance_mm * PULSES_PER_MM)
                        e_target_stop = e_capture + target_pulses

                        cls_name = obj.get("raw_yolo_class", "unknown")
                        conf = obj.get("confidence", 0.0)
                        u, v = obj.get("center_px", [0, 0])
                        pockets = obj.get("live_pocket_counts", {})

                        # Determine action & box
                        if cls_name == "blister_full":
                            target_box = 1
                            is_ok = True
                        elif cls_name == "blister_partial":
                            target_box = 1
                            is_ok = False
                        elif cls_name == "pocket_wrong":
                            target_box = 2
                            is_ok = False
                        else:
                            target_box = 3
                            is_ok = False

                        cycle_count += 1
                        print("\n" + "#"*65)
                        print(f"[BLISTER DETECTED #{cycle_count}] Track ID: {tid} | Class: {cls_name} ({conf*100:.1f}%)")
                        print(f"Center: ({u:.1f}, {v:.1f}) px | Encoder E0 = {e_capture}")
                        print(f"Pockets: {pockets}")

                        if is_ok and not force_pick_all:
                            print(">>> Decision: BLISTER OK -> Let pass through (NO PICK)!")
                            state = "PASS_THROUGH"
                        else:
                            print(f">>> Decision: TARGET PICK -> Sort to Box {target_box} at distance {distance_mm:.1f}mm")
                            state = "TRACKING_TO_PICK"
                        print("#"*65)

                if time.time() - last_print > 2.0:
                    print(f"[{time.strftime('%H:%M:%S')}] Conveyor running (D400={curr_enc}). Waiting for blister...", end="\r")
                    last_print = time.time()

            elif state == "TRACKING_TO_PICK":
                delta = curr_enc - e_capture
                traveled_mm = delta / PULSES_PER_MM
                pct = min(100.0, (delta / (e_target_stop - e_capture)) * 100.0)

                if time.time() - last_print > 0.4:
                    print(f"[TRACKING #{current_track_id}] Travelled: {traveled_mm:5.1f}mm / {distance_mm:.1f}mm [{pct:5.1f}%] (D400={curr_enc})")
                    last_print = time.time()

                if curr_enc >= e_target_stop:
                    print(f"\n>>> [ARRIVAL AT POINT 5] Distance {traveled_mm:.1f}mm reached! Stopping conveyor...")
                    stop_conveyor()
                    time.sleep(0.4)

                    print(f">>> [ROBOT PICK] Gantry XYZ picking blister -> Dropping into Box {target_box}...")
                    execute_robot_pick(box_id=target_box)

                    print(f">>> [PICK COMPLETED] Blister sorted! Restarting conveyor for next blister...\n")
                    start_conveyor()
                    state = "WAITING_FOR_BLISTER"

            elif state == "PASS_THROUGH":
                # Blister travels out of camera to the end of conveyor
                delta = curr_enc - e_capture
                if delta >= int(520.0 * PULSES_PER_MM):
                    print(f"[PASS-THROUGH COMPLETED] Blister #{current_track_id} exited conveyor belt.")
                    state = "WAITING_FOR_BLISTER"

            time.sleep(0.02)

    except KeyboardInterrupt:
        print("\n[STOPPING] User interrupted. Stopping conveyor...")
        stop_conveyor()
        print("[STOPPED] Daemon shutdown safely.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Continuous Streaming & Tracking Daemon")
    parser.add_argument("--distance", type=float, default=360.0, help="Pick distance in mm (default: 360.0)")
    parser.add_argument("--speed", type=float, default=500.0, help="Conveyor speed in mm/min (default: 500.0)")
    parser.add_argument("--no-force-pick", action="store_true", help="Allow OK blisters to pass through, only pick defects")
    args = parser.parse_args()

    run_continuous_daemon(
        distance_mm=args.distance,
        speed_mm_min=args.speed,
        force_pick_all=not args.no_force_pick
    )
