"""
Trigger and monitor 1-Click AUTO Pick Job on Mitsubishi Q04UDEH PLC.
Writes target registers D210..D216 and pulses M500 / M510,
then monitors D200 State Machine progression in real time.
"""
import sys
import time
import socket
from pathlib import Path

PLC_IP = "192.168.0.10"
PLC_PORT = 5040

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
    # MC 3E binary write D words: 01 14 00 00
    count = len(words)
    payload = b"".join(w.to_bytes(2, "little") for w in words)
    body = bytes.fromhex("10 00 01 14 00 00") + addr.to_bytes(3, "little") + b"\xa8" + count.to_bytes(2, "little") + payload
    send_mc(body)

def write_m_bit(addr, value):
    # MC 3E binary write M bit: 01 14 01 00
    body = bytes.fromhex("10 00 01 14 01 00") + addr.to_bytes(3, "little") + b"\x90\x01\x00" + bytes([0x10 if value else 0x00])
    send_mc(body)

def read_d_words(addr, count):
    body = bytes.fromhex("10 00 01 04 00 00") + addr.to_bytes(3, "little") + b"\xa8" + count.to_bytes(2, "little")
    raw = send_mc(body)
    return [int.from_bytes(raw[i*2:(i+1)*2], "little") for i in range(count)]

def read_m_bit(addr):
    body = bytes.fromhex("10 00 01 04 01 00") + addr.to_bytes(3, "little") + b"\x90\x01\x00"
    raw = send_mc(body)
    return (raw[0] >> 4) & 1

def execute_auto_pick(target_x_mm=130.0, target_y_mm=57.9, target_z_mm=20.0, box_id=1):
    print("="*60)
    print("BLISTER AI SYSTEM — 1-CLICK AUTO PICK TEST")
    print(f"Target: X={target_x_mm}mm, Y={target_y_mm}mm, Z={target_z_mm}mm -> Box {box_id}")
    print("="*60)

    # 1. Read current state
    d200 = read_d_words(200, 1)[0]
    print(f"[PRECHECK] Current D200 State: {d200}")
    
    # 2. Write Target Registers D210..D216
    # In QD75, units are typically 0.1um (10,000 counts / mm) or pulses
    x_counts = int(target_x_mm * 1000) # um
    y_counts = int(target_y_mm * 1000)
    z_counts = int(target_z_mm * 1000)
    
    words_d210_d216 = [
        x_counts & 0xFFFF, (x_counts >> 16) & 0xFFFF, # D210, D211 (X 32-bit)
        y_counts & 0xFFFF, (y_counts >> 16) & 0xFFFF, # D212, D213 (Y 32-bit)
        z_counts & 0xFFFF, (z_counts >> 16) & 0xFFFF, # D214, D215 (Z 32-bit)
        box_id                                         # D216 (Box destination)
    ]
    write_d_words(210, words_d210_d216)
    print(f"[DATA] Written to D210..D216: X={x_counts}um, Y={y_counts}um, Z={z_counts}um, Box={box_id}")

    # 3. If D200 == 0 (IDLE), pulse M500 (AUTO START)
    if d200 == 0:
        print("[START] Pulsing M500 (AUTO START)...")
        write_m_bit(500, 1)
        time.sleep(0.1)
        d200 = read_d_words(200, 1)[0]
        print(f"[STATE] After M500 -> D200 = {d200}")

    # 4. Pulse M510 (BLISTER DATA READY)
    print("[TRIGGER] Pulsing M510 (Blister Data Ready)...")
    write_m_bit(510, 1)
    
    # 5. Monitor State progression
    state_names = {
        0: "IDLE / STOP",
        10: "AUTO READY (Waiting for Blister)",
        20: "MOVING TO PICK (Point 5)",
        30: "PICKING: LOWER Z & VACUUM Y0 ON",
        40: "PLACING: MOVING TO BOX & VACUUM Y0 OFF",
        50: "CYCLE DONE: RETURNING TO STANDBY"
    }

    last_state = -1
    start_time = time.time()
    while time.time() - start_time < 30.0: # 30s timeout
        d200 = read_d_words(200, 1)[0]
        m501 = read_m_bit(501)
        y0 = read_d_words(200, 1)[0] # Check state
        if d200 != last_state:
            print(f"[{time.time()-start_time:5.2f}s] State Transition -> D200 = {d200}: {state_names.get(d200, 'UNKNOWN')}")
            last_state = d200
        if d200 == 10 and last_state > 20:
            print(f"[SUCCESS] Cycle Completed! Returned to State 10 (READY). Duration: {time.time()-start_time:.2f}s")
            break
        time.sleep(0.2)

if __name__ == "__main__":
    execute_auto_pick()
