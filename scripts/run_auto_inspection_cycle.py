"""
Unified AUTO Inspection & Pick Cycle
1. Configures Conveyor Speed D58 (default 500 mm/min = 50,000 counts)
2. Starts Conveyor (M14)
3. Tracks D400 encoder in real time until blister travels target distance (~300 mm to Point 5)
4. Stops Conveyor (M15) exactly at Point 5
5. Triggers XYZ Gantry Pick: Moves to Point 5, Lowers Z, Suction Y0 ON, Transports to Box 1, Vacuum OFF, Resets to Ready.
"""
import sys
import time
import socket
import argparse

PLC_IP = "192.168.0.10"
PLC_PORT = 5040

# Calibration: 100 mm = 1,073,334 pulses => ~10,733.34 pulses/mm
PULSES_PER_MM = 10733.34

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

def run_auto_cycle(distance_mm=300.0, speed_mm_min=500.0, box_id=1, force_pick=True):
    print("="*65)
    print("BLISTER AI SYSTEM — INTEGRATED CONVEYOR & PICK CYCLE")
    print(f"Target Distance : {distance_mm:.1f} mm (~Point 5 Pick Zone)")
    print(f"Conveyor Speed  : {speed_mm_min:.0f} mm/min")
    print(f"Destination Box : Box {box_id}")
    print("="*65)

    # 1. Configure Conveyor Speed in D58 (32-bit in 0.01 mm/min units)
    speed_counts = int(speed_mm_min * 100)
    write_d_words(58, [speed_counts & 0xFFFF, (speed_counts >> 16) & 0xFFFF])
    print(f"[SETUP] Conveyor Speed D58 set to {speed_counts} ({speed_mm_min:.0f} mm/min)")

    # 2. Reset and Ready PLC State Machine (D200)
    d200 = read_d_words(200, 1)[0]
    if d200 != 10:
        print(f"[RESET] Current D200={d200}. Pulsing M502 (Reset)...")
        write_m_bit(502, 1)
        time.sleep(0.05)
        print("[READY] Pulsing M500 (Auto Start)...")
        write_m_bit(500, 1)
        time.sleep(0.05)
        d200 = read_d_words(200, 1)[0]
    print(f"[STATE] PLC State Machine D200 = {d200} (10 = AUTO READY)")

    # 3. Read initial encoder
    start_encoder = read_d32(400)
    target_pulses = int(distance_mm * PULSES_PER_MM)
    stop_target_encoder = start_encoder + target_pulses
    print(f"[ENCODER] Start D400 = {start_encoder}")
    print(f"[ENCODER] Target Pulses = {target_pulses} (+{distance_mm:.1f} mm)")

    # 4. Start Conveyor (M14)
    print("\n>>> [CONVEYOR START] Pulsing M14 to run conveyor...")
    write_m_bit(14, 1)
    time.sleep(0.05)
    write_m_bit(14, 0)

    # Calculate expected travel time
    expected_sec = (distance_mm / (speed_mm_min / 60.0))
    safety_timeout = expected_sec + 25.0
    print(f"[TRACKING] Expected transport time: ~{expected_sec:.1f}s (Timeout: {safety_timeout:.1f}s)")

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
            print(f"[{elapsed:4.1f}s] D400={curr_encoder:10d} | Delta={delta:8d} ({travelled_mm:5.1f} mm / {distance_mm:.1f} mm) [{pct:5.1f}%]")
            last_print = time.time()

        if delta >= target_pulses:
            print(f"\n>>> [POINT 5 REACHED] Delta {delta} >= {target_pulses}! Stopping conveyor...")
            # Pulse M15 (Stop Conveyor)
            write_m_bit(15, 1)
            time.sleep(0.05)
            write_m_bit(15, 0)
            stopped = True
            break

        time.sleep(0.02)

    if not stopped:
        print("[WARNING] Safety timeout reached! Stopping conveyor...")
        write_m_bit(15, 1)
        time.sleep(0.05)
        write_m_bit(15, 0)

    # Settle time
    time.sleep(0.5)
    final_encoder = read_d32(400)
    actual_mm = (final_encoder - start_encoder) / PULSES_PER_MM
    error_mm = actual_mm - distance_mm
    print(f"[CONVEYOR STOPPED] Final D400={final_encoder} | Traveled={actual_mm:.2f} mm | Delta={error_mm:+.2f} mm")

    if not force_pick:
        print("[INFO] Force pick disabled. Cycle complete.")
        return

    # 5. Trigger Robot XYZ Pick Sequence
    print("\n" + "="*65)
    print(">>> [ROBOT PICK TRIGGER] Conveyor stopped at Point 5. Starting XYZ Gantry Pick!")
    print("="*65)

    # Target: Point 5 (Pick) -> X=130mm, Y=57.9mm, Z=20mm
    target_x_mm = 130.0
    target_y_mm = 57.9
    target_z_mm = 20.0

    x_counts = int(target_x_mm * 1000) # um
    y_counts = int(target_y_mm * 1000)
    z_counts = int(target_z_mm * 1000)

    words_d210_d216 = [
        x_counts & 0xFFFF, (x_counts >> 16) & 0xFFFF,
        y_counts & 0xFFFF, (y_counts >> 16) & 0xFFFF,
        z_counts & 0xFFFF, (z_counts >> 16) & 0xFFFF,
        box_id
    ]
    write_d_words(210, words_d210_d216)
    print(f"[DATA] Written Target to D210..D216: X={target_x_mm}mm, Y={target_y_mm}mm, Z={target_z_mm}mm -> Box {box_id}")

    # Pulse M510 (Blister Data Ready)
    print("[TRIGGER] Pulsing M510 (Blister Data Ready)...")
    write_m_bit(510, 1)

    state_names = {
        0: "IDLE / STOP",
        10: "AUTO READY (Waiting for Blister)",
        20: "MOVING TO POINT 5 (Pick Position)",
        30: "PICKING: LOWER Z & VACUUM Y0 ON",
        40: "PLACING: MOVING TO BOX & DROP",
        50: "CYCLE DONE: RETURNING TO HOME"
    }

    last_state = -1
    pick_start_t = time.time()
    while time.time() - pick_start_t < 35.0:
        d200 = read_d_words(200, 1)[0]
        y0 = read_m_bit(1210)
        if d200 != last_state:
            state_desc = state_names.get(d200, f"UNKNOWN({d200})")
            print(f"[{time.time()-pick_start_t:4.1f}s] State Transition -> D200={d200}: {state_desc} (Y0 Vacuum={y0})")
            last_state = d200

        if d200 == 40:
            # Check if vacuum dropped and motion completed
            time.sleep(2.0)
            print("[RESET] Placing phase completed. Resetting state machine to ready...")
            write_m_bit(502, 1) # Reset
            time.sleep(0.05)
            write_m_bit(500, 1) # Auto Start -> 10
            break

        if d200 == 10 and last_state > 20:
            print("[COMPLETE] Successfully returned to State 10 (AUTO READY)!")
            break

        time.sleep(0.1)

    print("\n" + "="*65)
    print("AUTO CYCLE COMPLETED! Check blister placement in Box and gantry position.")
    print("="*65)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Auto Inspection & Pick Cycle")
    parser.add_argument("--distance", type=float, default=300.0, help="Conveyor distance in mm (default: 300.0)")
    parser.add_argument("--speed", type=float, default=500.0, help="Conveyor speed in mm/min (default: 500.0)")
    parser.add_argument("--box", type=int, default=1, help="Box ID (1, 2, or 3, default: 1)")
    parser.add_argument("--no-pick", action="store_true", help="Do not execute robot pick (only conveyor transport)")
    args = parser.parse_args()

    run_auto_cycle(
        distance_mm=args.distance,
        speed_mm_min=args.speed,
        box_id=args.box,
        force_pick=not args.no_pick
    )
