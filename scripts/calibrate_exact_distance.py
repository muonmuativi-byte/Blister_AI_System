"""
One-Touch Exact Distance Calibration Tool (Camera Crossing Line -> Robot Point 5)
1. User aligns blister at Camera Center Line (v ~ 480 px).
2. Press ENTER: Script latches E0 and starts conveyor.
3. User watches blister travel. When blister is centered under Suction Cup at Point 5, press ENTER.
4. Script stops conveyor, calculates EXACT distance in mm and pulses.
"""
import sys
import time
import json
import socket
from pathlib import Path

PLC_IP = "192.168.0.10"
PLC_PORT = 5040
PULSES_PER_MM = 10733.34
STATUS_JSON_PATH = Path("D:/Blister_AI_System/.runtime/canonical_runtime/active_status.json")

def send_mc(body):
    frame = bytes.fromhex("50 00 00 ff ff 03 00") + len(body).to_bytes(2, "little") + body
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(2.0)
    try:
        s.sendto(frame, (PLC_IP, PLC_PORT))
        resp, _ = s.recvfrom(1024)
        return resp[11:]
    finally:
        s.close()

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

def get_camera_v():
    try:
        if STATUS_JSON_PATH.exists():
            with open(STATUS_JSON_PATH, "r", encoding="utf-8") as f:
                d = json.load(f)
            obj = d.get("camera", {}).get("latest_object")
            if obj and obj.get("center_px"):
                return obj["center_px"][1]
    except Exception:
        pass
    return None

def calibrate():
    print("="*65)
    print("CALIBRATION TOOL: EXACT DISTANCE FROM CAMERA TO POINT 5")
    print("="*65)
    print("1. Place blister under Camera.")
    print("2. Looking at Camera GUI, center it around v ~ 480 px.")

    while True:
        v = get_camera_v()
        v_str = f"{v:.1f} px" if v is not None else "No detection"
        print(f"[PREVIEW] Current Camera v = {v_str} | Press ENTER to start running belt...", end="\r")
        time.sleep(0.2)
        # Check if user pressed enter (non-blocking in simple input)
        break

    input("\n[READY] Blister placed. Press ENTER to start conveyor...")

    # Set speed to 500 mm/min for slow, precise observation
    val = 50000
    body = bytes.fromhex("10 00 01 14 00 00") + (58).to_bytes(3, "little") + b"\xa8\x02\x00" + (val & 0xFFFF).to_bytes(2, "little") + ((val >> 16) & 0xFFFF).to_bytes(2, "little")
    send_mc(body)

    e0 = read_d32(400)
    print(f"\n>>> [CONVEYOR STARTED] Initial Encoder E0 = {e0}")
    print(">>> WATCH THE BLISTER ARRIVE UNDER THE ROBOT SUCTION CUP AT POINT 5.")
    print(">>> AS SOON AS IT IS CENTERED UNDER THE SUCTION CUP, PRESS ENTER IMMEDIATELY!")

    # Start conveyor M14
    write_m_bit(14, 1)
    time.sleep(0.05)
    write_m_bit(14, 0)

    # Wait for user to press enter
    input()

    # Stop conveyor M15
    write_m_bit(15, 1)
    time.sleep(0.05)
    write_m_bit(15, 0)

    time.sleep(0.3)
    e1 = read_d32(400)
    delta_pulses = e1 - e0
    distance_mm = delta_pulses / PULSES_PER_MM

    print("\n" + "="*65)
    print("CALIBRATION RESULT:")
    print(f"Start Encoder E0 : {e0}")
    print(f"Stop Encoder  E1 : {e1}")
    print(f"Delta Pulses     : {delta_pulses} pulses")
    print(f"EXACT DISTANCE   : {distance_mm:.2f} mm")
    print("="*65)
    print(f"-> Use this exact distance: --distance {distance_mm:.1f} in production!")

if __name__ == "__main__":
    calibrate()
