"""
Script to test conveyor transport from Camera to Pick Zone.
Monitors encoder D400 in real time.
Pulses M14 (Run Conveyor), waits for delta encoder counts (e.g. ~30cm),
then pulses M15 (Stop Conveyor) and optionally triggers Pick sequence!
"""
import sys
import time
import socket

PLC_IP = "192.168.0.10"
PLC_PORT = 5040

# Calibration: 100mm = 1,073,334 pulses => ~10,733.34 pulses/mm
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

def write_m_bit(addr, value):
    body = bytes.fromhex("10 00 01 14 01 00") + addr.to_bytes(3, "little") + b"\x90\x01\x00" + bytes([0x10 if value else 0x00])
    send_mc(body)

def read_d32(addr):
    body = bytes.fromhex("10 00 01 04 00 00") + addr.to_bytes(3, "little") + b"\xa8\x02\x00"
    raw = send_mc(body)
    low = int.from_bytes(raw[0:2], "little")
    high = int.from_bytes(raw[2:4], "little")
    val = low | (high << 16)
    if val >= 2**31: val -= 2**32
    return val

def run_conveyor_distance(target_distance_mm=300.0, auto_pick=False):
    target_pulses = int(target_distance_mm * PULSES_PER_MM)
    start_encoder = read_d32(400)
    print("="*60)
    print("CONVEYOR TRANSPORT & TRACKING TEST")
    print(f"Start Encoder (D400): {start_encoder}")
    print(f"Target Distance: {target_distance_mm} mm ({target_pulses} pulses)")
    print(f"Stop Encoder Target: {start_encoder + target_pulses}")
    print("="*60)

    # Start Conveyor (M14)
    print("[RUN] Pulsing M14 to start conveyor...")
    write_m_bit(14, 1)
    time.sleep(0.05)
    write_m_bit(14, 0)

    start_t = time.time()
    last_print = 0
    while time.time() - start_t < 25.0: # 25s safety timeout
        curr_encoder = read_d32(400)
        delta = curr_encoder - start_encoder
        travelled_mm = delta / PULSES_PER_MM

        if time.time() - last_print > 0.5:
            print(f"[{time.time()-start_t:5.1f}s] D400={curr_encoder} | Delta={delta} pulses ({travelled_mm:.1f} mm / {target_distance_mm} mm)")
            last_print = time.time()

        if delta >= target_pulses:
            print(f"[TARGET REACHED] Delta {delta} >= {target_pulses}! Stopping conveyor...")
            # Stop Conveyor (M15)
            write_m_bit(15, 1)
            time.sleep(0.05)
            write_m_bit(15, 0)
            break
        time.sleep(0.02)

    final_encoder = read_d32(400)
    actual_mm = (final_encoder - start_encoder) / PULSES_PER_MM
    print(f"[STOPPED] Final Encoder D400={final_encoder} | Actual Distance: {actual_mm:.1f} mm")

if __name__ == "__main__":
    dist = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0
    run_conveyor_distance(dist)
