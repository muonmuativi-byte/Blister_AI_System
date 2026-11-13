"""
Continuous High-Speed Multi-Object Streaming & Tracking Daemon (1000 mm/min)
Features:
1. High-Speed Conveyor (1000 mm/min = 16.67 mm/s).
2. Virtual Crossing Trigger Line (v = 480 px): Guarantees E0 is latched at the exact same physical position.
3. Multi-Object FIFO Queue: Handles continuous blister feeding (e.g. 1 blister every 3 seconds).
4. Direct stepping stone to Synchronous Fly-Pick.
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

# Fixed Virtual Crossing Line in Camera (vertical axis v)
TRIGGER_LINE_V = 480.0
HYSTERESIS_V = 20.0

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
    write_m_bit(510, 1) # Pulse M510

    pick_t0 = time.time()
    while time.time() - pick_t0 < 25.0:
        d200 = read_d_words(200, 1)[0]
        if d200 == 40:
            time.sleep(1.8)
            write_m_bit(502, 1) # Reset
            time.sleep(0.05)
            write_m_bit(500, 1) # Auto Start -> 10
            break
        time.sleep(0.05)

def run_multi_stream(
    distance_mm=365.0,
    speed_mm_min=1000.0,
    force_pick_all=True
):
    print("="*65)
    print("BLISTER AI SYSTEM — HIGH-SPEED MULTI-OBJECT STREAMING DAEMON")
    print(f"Conveyor Speed : {speed_mm_min:.0f} mm/min (16.67 mm/s)")
    print(f"Trigger Line   : v = {TRIGGER_LINE_V:.0f} px")
    print(f"Pick Distance  : {distance_mm:.1f} mm")
    print(f"Mode           : {'FORCE PICK ALL' if force_pick_all else 'AUTO SORT (OK PASS, NG PICK)'}")
    print("Press Ctrl+C to stop.")
    print("="*65)

    # 1. Setup Speed in D58 (1000 mm/min = 100,000)
    speed_counts = int(speed_mm_min * 100)
    write_d_words(58, [speed_counts & 0xFFFF, (speed_counts >> 16) & 0xFFFF])
    print(f"[SPEED] D58 set to {speed_counts} ({speed_mm_min:.0f} mm/min)")

    # 2. Reset PLC state
    write_m_bit(502, 1)
    time.sleep(0.05)
    write_m_bit(500, 1)
    time.sleep(0.05)

    # 3. Start Conveyor
    print("\n>>> [CONVEYOR RUNNING] High-speed continuous transport active.")
    print(">>> [READY] Feed blisters continuously (e.g. 1 blister every 3-5 seconds)!\n")
    start_conveyor()

    # Multi-Object FIFO Tracking Queue
    fifo_queue = []
    armed_tracks = set()     # Seen approaching line
    triggered_tracks = set() # Crossed line and added to queue

    last_print = 0
    cycle_count = 0
    pulses_to_pick = int(distance_mm * PULSES_PER_MM)
    pulses_to_exit = int(520.0 * PULSES_PER_MM)

    try:
        while True:
            curr_enc = read_d32(400)

            # --- A. CAMERA CROSSING LINE DETECTION ---
            obj = read_camera_latest_object()
            if obj and obj.get("track_state") == "CONFIRMED":
                tid = obj.get("track_id")
                center = obj.get("center_px", [0, 0])
                v = center[1]

                # Armed condition: blister approaching line from bottom (v > TRIGGER_LINE_V + HYSTERESIS_V)
                if v > (TRIGGER_LINE_V + HYSTERESIS_V) and tid not in triggered_tracks:
                    armed_tracks.add(tid)

                # Triggered condition: blister crossed line towards top (v <= TRIGGER_LINE_V)
                if (tid in armed_tracks or tid not in triggered_tracks) and v <= TRIGGER_LINE_V and tid not in triggered_tracks:
                    triggered_tracks.add(tid)
                    armed_tracks.discard(tid)

                    cls_name = obj.get("raw_yolo_class", "unknown")
                    conf = obj.get("confidence", 0.0)

                    # Classify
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
                    blister_item = {
                        "id": tid,
                        "seq": cycle_count,
                        "e_capture": curr_enc,
                        "e_target_pick": curr_enc + pulses_to_pick,
                        "e_target_exit": curr_enc + pulses_to_exit,
                        "cls_name": cls_name,
                        "conf": conf,
                        "target_box": target_box,
                        "is_ok": is_ok,
                        "u_px": center[0],
                        "v_px": center[1]
                    }
                    fifo_queue.append(blister_item)

                    print(f"\n[CROSSING EVENT #{cycle_count}] Track: {tid} | Class: {cls_name} ({conf*100:.1f}%) | v={v:.1f}px")
                    print(f" -> Latched E0={curr_enc} | Target Pick Enc = {blister_item['e_target_pick']}")
                    print(f" -> Queue Depth: {len(fifo_queue)} blisters active on belt.")

            # --- B. PROCESS FIFO QUEUE ---
            if fifo_queue:
                head = fifo_queue[0]
                delta = curr_enc - head["e_capture"]
                travelled_mm = delta / PULSES_PER_MM

                if time.time() - last_print > 0.5:
                    print(f"[FIFO Head #{head['id']}] Travelled: {travelled_mm:5.1f}mm / {distance_mm:.1f}mm | Active on belt: {len(fifo_queue)}")
                    last_print = time.time()

                # Check if head blister has reached Pick Zone
                if curr_enc >= head["e_target_pick"]:
                    if head["is_ok"] and not force_pick_all:
                        # Blister OK -> Pass through!
                        if curr_enc >= head["e_target_exit"]:
                            print(f"\n>>> [PASS-THROUGH EXIT] Blister #{head['id']} exited off the end. Removed from queue.")
                            fifo_queue.pop(0)
                    else:
                        # Blister NG or Force Pick -> Pick it!
                        print(f"\n>>> [PICK ARRIVAL] Blister #{head['id']} arrived at Point 5! Stopping conveyor...")
                        stop_conveyor()
                        time.sleep(0.3)

                        print(f">>> [ROBOT PICK] Sorting Blister #{head['id']} to Box {head['target_box']}...")
                        execute_robot_pick(box_id=head["target_box"])

                        print(f">>> [PICK DONE] Sorted! Removing #{head['id']} from queue.")
                        fifo_queue.pop(0)

                        print(f">>> [CONVEYOR RESTART] Resuming belt for remaining {len(fifo_queue)} blisters...\n")
                        start_conveyor()

            else:
                if time.time() - last_print > 3.0:
                    print(f"[{time.strftime('%H:%M:%S')}] Belt running at {speed_mm_min} mm/min. Queue empty. Ready for blisters...", end="\r")
                    last_print = time.time()

            time.sleep(0.01)

    except KeyboardInterrupt:
        print("\n[STOPPING] Stopping conveyor...")
        stop_conveyor()
        print("[STOPPED] Daemon shutdown safely.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run High-Speed Multi-Object Streaming Daemon")
    parser.add_argument("--distance", type=float, default=365.0, help="Pick distance in mm (default: 365.0)")
    parser.add_argument("--speed", type=float, default=1000.0, help="Conveyor speed in mm/min (default: 1000.0)")
    parser.add_argument("--no-force-pick", action="store_true", help="Allow OK blisters to pass through, only pick defects")
    args = parser.parse_args()

    run_multi_stream(
        distance_mm=args.distance,
        speed_mm_min=args.speed,
        force_pick_all=not args.no_force_pick
    )
