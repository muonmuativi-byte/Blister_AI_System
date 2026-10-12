# PLC Device Map — Real Hardware Template

**Phase:** SW-MC-02 — reusable read-only MC UDP component; runtime map chưa duyệt
**Status:** NOT VERIFIED / NOT COMMISSIONED / NOT SAFE TO RUN
**Updated:** 2026-10-12 (Asia/Saigon)

> Đây là semantic map template, không phải Mitsubishi physical Device Map. Mọi physical X/Y/M/D address, datatype, unit và scaling giữ `TBD / UNVERIFIED` cho tới khi được đối chiếu với GX Works2 I/O Assignment, electrical drawing và commissioning evidence. Không có PLC write nào được phê duyệt.

## 1. Current hardware checkpoint — HW-R02

| Function | Current recorded hardware | Status / notes |
| --- | --- | --- |
| Base | Mitsubishi Q33B | Current HW-R02; installation evidence TBD |
| PLC power | Mitsubishi Q61P | Current HW-R02; wiring/ratings TBD |
| CPU | Mitsubishi Q04UDEHCPU | Current HW-R02; firmware/project/communication settings TBD |
| Digital output | Mitsubishi QY42P | Terminal/wiring/device assignment TBD; no output forcing/write approved |
| Digital input | Mitsubishi QX42 | Terminal/wiring/device assignment TBD |
| Motion | Mitsubishi QD75MH4 | **FINAL for HW-R02**; parameters, axis/device assignment and commissioning evidence TBD |
| XYZ amplifier | Mitsubishi MR-J4W3-444B | Current assignment; electrical/parameter verification TBD |
| Conveyor amplifier | Mitsubishi MR-J4-10B | Current assignment; electrical/parameter verification TBD |
| Axis X motor | Mitsubishi HF-KP23 | Current assignment; physical nameplate/cable/commissioning evidence TBD |
| Axis Y motor | Mitsubishi HG-KRO53B | Exact HW-R02 string; do not silently rename; physical evidence TBD |
| Axis Z motor | Mitsubishi HG-KR13B | Current assignment; brake/wiring/commissioning evidence TBD |
| Conveyor motor | Mitsubishi HG-KR13 | Current assignment; gearing/scaling/commissioning evidence TBD |

Rack order:

```text
Q61P → Q04UDEHCPU → QY42P → QX42 → QD75MH4
```

Motion assignment:

```text
QD75MH4
  |
  +-- MR-J4W3-444B
  |     +-- X = HF-KP23
  |     +-- Y = HG-KRO53B
  |     +-- Z = HG-KR13B
  |
  +-- MR-J4-10B
        +-- Conveyor = HG-KR13
```

The recorded topology is not proof of correct wiring, parameterization, compatibility or safe operation.

## 2. Communication and physical-address checkpoint

| Item | Current value |
| --- | --- |
| GX Works2 I/O Assignment trên ảnh theo bàn giao SW-MC-01 | QY42P Start XY `0000H`; QX42 `0040H`; QD75MH4 `0080H`; active PLC status chưa xác minh |
| PLC communication method/module | Q04UDEHCPU built-in Ethernet; người dùng báo MC read D100 thành công, end code 0000, GX khớp 833 |
| Protocol/library | UDP / Binary / QnA-compatible 3E, 0401/0000; shared stdlib reader `gateway/plc/mc_udp.py`, chưa nối Gateway REAL |
| PLC IP/port | `192.168.0.10:5040` DEC theo kết quả live người dùng bàn giao; không đọc lại PLC trong SW-MC-02 |
| Industrial PC NIC/IP/subnet | TBD / UNVERIFIED |
| X/Y/M/D devices | TBD / UNVERIFIED |
| Datatype, signedness and width | D100 uint16/1 word đã thử theo bàn giao; semantic int32 của D100:D101 và D104:D105 vẫn UNVERIFIED |
| Byte/word order | Decoder little-endian/low word trước được kiểm thử offline; cách Ladder lưu từng semantic vẫn UNVERIFIED |
| Units/scaling/rollover | TBD / UNVERIFIED |
| Reconnect/timeout policy | TBD / UNVERIFIED |
| Read polling rate | TBD / UNVERIFIED |
| Write allowlist | **NONE APPROVED** |

Possible default ranges for QY42P/QX42 are reference-only until the live GX Works2 I/O Assignment is verified. Labels such as `Y00` or `X40` are not final confirmed addresses and must not be placed in runtime configuration.

SW-MC-02 cập nhật kết quả **do người dùng bàn giao**: D100 uint16=833, MC end code 0x0000, valid response YES, GX Device Monitor=833. Không có raw capture của lần thành công trong yêu cầu này; không tự nhận đã quan sát/đọc lại. Log WinError 10054 trước đó là lần thử riêng được giữ nguyên trong lịch sử. Start XY và đọc đúng một raw word không chứng minh semantic map hoặc commissioning. Approval một lần trước không tạo allowlist đọc thường xuyên hay cho phép đọc word liền kề. Xem `MC_UDP_ADAPTER.md` và `MC_UDP_PROBE.md`.

### Tương quan vị trí đang điều tra (chưa chốt mapping)

| Evidence người dùng cung cấp | Phép kiểm tra số học | Trạng thái |
| --- | --- | --- |
| D100=833, D101=1; QD75MH4 Axis #1 current feed=6636.9 micro-m | `(1*65536+833)/10=6636.9` | Phù hợp 32-bit low word trước; mẫu dương không phân biệt signed/unsigned |
| D104=-20, D105=-1; Axis #2 current feed=-2.0 micro-m | Raw words `FFEC FFFF` → int32 `FFFFFFEC` = -20; `/10=-2.0` | Phù hợp giả thuyết int32, scale 0.1; chưa có rung/scaling evidence |

Không tìm thấy current GX Works2 project/Ladder export hoặc HMI source để chỉ ra rung/instruction ghi D100/D101/D104/D105. Chưa xác minh buffer readback QD75, axis-to-physical-X/Y binding, đơn vị, offset, atomic update hay độ ổn định khi đọc. Giữ cách ghi đơn vị `micro-m` từ bàn giao, không đổi thành mm. **Không gán D100=X_POSITION, D104=Y_POSITION và không suy luận Z.** Mọi dòng semantic dưới đây vẫn TBD; cần Ladder cross-reference, module parameter và HMI binding trước khi sửa.

Trong SW-MC-02: **không hardware access, không request/write PLC, không đổi runtime SIMULATION.**

## 3. Authority, unknown and safety rules

- PLC owns realtime sequence, motion, interlock and safety; QD75MH4/servo logic owns motion execution after reviewed commissioning.
- Web SCADA consumes normalized API/domain data and has no approved machine-control path.
- AI is advisory and must not write PLC or issue motion.
- A row below does not grant permission to read or write a device.
- Unconfirmed/unavailable does not mean `0`, `false`, `READY` or `NORMAL`; use `None`, `UNKNOWN` or `NOT_AVAILABLE` according to the software contract.
- No command allowlist is created by HW-R02 documentation.

## 4. Semantic device map — all physical mappings TBD

Every `PLC Device`, datatype, unit and scaling cell remains TBD until verified evidence exists.

| Semantic signal | PLC Device | Data Type | R/W | Unit / Scaling | Meaning / verification requirement |
| --- | --- | --- | --- | --- | --- |
| X_READY | TBD | TBD | TBD; no write approved | TBD | Axis X ready/available; polarity and fault behavior TBD |
| Y_READY | TBD | TBD | TBD; no write approved | TBD | Axis Y ready/available; polarity and fault behavior TBD |
| Z_READY | TBD | TBD | TBD; no write approved | TBD | Axis Z ready/available; polarity and fault behavior TBD |
| CONVEYOR_READY | TBD | TBD | TBD; no write approved | TBD | Conveyor ready/available; polarity and fault behavior TBD |
| X_POSITION | TBD | TBD | TBD; no write approved | TBD | Actual X position; origin/sign/scaling TBD |
| Y_POSITION | TBD | TBD | TBD; no write approved | TBD | Actual Y position; origin/sign/scaling TBD |
| Z_POSITION | TBD | TBD | TBD; no write approved | TBD | Actual Z position; origin/sign/scaling TBD |
| CONVEYOR_POSITION | TBD | TBD | TBD; no write approved | TBD | Real conveyor encoder position; width/rollover/scaling TBD |
| X_SPEED | TBD | TBD | TBD; no write approved | TBD | Actual X speed; unit/sign/source TBD |
| Y_SPEED | TBD | TBD | TBD; no write approved | TBD | Actual Y speed; unit/sign/source TBD |
| Z_SPEED | TBD | TBD | TBD; no write approved | TBD | Actual Z speed; unit/sign/source TBD |
| CONVEYOR_SPEED | TBD | TBD | TBD; no write approved | TBD | Actual conveyor speed; unit/scaling TBD |
| X_RUNNING | TBD | TBD | TBD; no write approved | TBD | Axis X running state; unavailable must remain unknown |
| Y_RUNNING | TBD | TBD | TBD; no write approved | TBD | Axis Y running state; unavailable must remain unknown |
| Z_RUNNING | TBD | TBD | TBD; no write approved | TBD | Axis Z running state; unavailable must remain unknown |
| CONVEYOR_RUNNING | TBD | TBD | TBD; no write approved | TBD | Conveyor running state; unavailable must remain unknown |
| X_ALARM | TBD | TBD | TBD; no write approved | TBD | Axis X alarm/status code; codebook/latch/reset TBD |
| Y_ALARM | TBD | TBD | TBD; no write approved | TBD | Axis Y alarm/status code; codebook/latch/reset TBD |
| Z_ALARM | TBD | TBD | TBD; no write approved | TBD | Axis Z alarm/status code; codebook/latch/reset TBD |
| CONVEYOR_ALARM | TBD | TBD | TBD; no write approved | TBD | Conveyor alarm/status code; codebook/latch/reset TBD |
| VACUUM_CMD | TBD | TBD | TBD; no write approved | TBD | Request to energize vacuum under PLC interlocks; no Web SCADA command approval |
| VACUUM_OK | TBD | TBD | TBD; no write approved | TBD | Verified vacuum feedback; sensor/polarity/threshold/timeout TBD |
| BLOW_OFF_CMD | TBD | TBD | TBD; no write approved | TBD | Future release command; behavior/interlocks TBD |
| PRODUCT_DETECTED | TBD | TBD | TBD; no write approved | TBD | Product sensor state/edge; final sensor/wiring/debounce TBD |
| VISION_TRIGGER | TBD | TBD | TBD; no write approved | TBD | Correlated trigger request; ownership/edge/ack TBD |
| VISION_BUSY | TBD | TBD | TBD; no write approved | TBD | Vision processing in progress; correlation TBD |
| VISION_DONE | TBD | TBD | TBD; no write approved | TBD | Terminal result available; not proof of sorting |
| VISION_ERROR | TBD | TBD | TBD; no write approved | TBD | Vision handshake/acquisition failure; reset/code TBD |
| PRODUCT_RESULT | TBD | TBD | TBD; no write approved | TBD | OK/MISSING/BROKEN/WRONG_MODEL or distinct ERROR/TIMEOUT encoding TBD |
| CONFIDENCE | TBD | TBD | TBD; no write approved | TBD | Optional measured confidence; null when unavailable |
| DEFECT_LOCATION | TBD | TBD | TBD; no write approved | TBD | Optional cavity/coordinate; coordinate system/unit TBD |
| PRODUCT_ID | TBD | TBD | TBD; no write approved | TBD | Durable product identity transport/encoding TBD |
| CYCLE_TRIGGER_ID | TBD | TBD | TBD; no write approved | TBD | Independent cycle correlation; width/rollover/restart TBD |
| EMERGENCY_STOP_STATUS | TBD | TBD | TBD; no write approved | TBD | Observed safety status; safety circuit/PLC remains authority |
| SAFETY_READY | TBD | TBD | TBD; no write approved | TBD | Reviewed aggregate safety readiness; never infer from missing data |
| SERVO_READY | TBD | TBD | TBD; no write approved | TBD | Servo system/axis readiness semantics TBD |
| SERVO_ALARM | TBD | TBD | TBD; no write approved | TBD | Servo diagnostic/alarm mapping TBD |
| AIR_PRESSURE_OK | TBD | TBD | TBD; no write approved | TBD | Pneumatic pressure feedback; sensor/threshold/polarity TBD |
| FLS | TBD | TBD | TBD; no write approved | TBD | Forward limit switch mapping/polarity TBD |
| RLS | TBD | TBD | TBD; no write approved | TBD | Reverse limit switch mapping/polarity TBD |
| DOG_HOME_STATUS | TBD | TBD | TBD; no write approved | TBD | DOG/home state and axis ownership TBD |
| STO_STATE | TBD | TBD | TBD; no write approved | TBD | Observed STO state; safety ownership remains external/PLC |
| MAIN_CONTROL_POWER_STATE | TBD | TBD | TBD; no write approved | TBD | Observed main control power state; source/polarity TBD |
| MACHINE_RUNNING | TBD | TBD | TBD; no write approved | TBD | Normalized aggregate machine running state |
| MACHINE_MODE | TBD | TBD | TBD; no write approved | TBD | Actual mode vocabulary/encoding from active PLC project |
| SORT_ACKNOWLEDGEMENT | TBD | TBD | TBD; no write approved | TBD | Verified physical sort outcome; not Vision classification |
| HEARTBEAT | TBD | TBD | TBD; no write approved | TBD | PLC/Gateway liveness with quality/age/rollover semantics TBD |

`VACUUM_OK` appears in both vacuum and safety/auxiliary discussions but represents one feedback semantic until the verified electrical/device map proves otherwise.

## 5. Vacuum concept

```text
QY42P → relay K1 → 4V210-08 → vacuum generator → suction cup
```

This is a hardware concept only. `VACUUM_CMD` and `VACUUM_OK` have no confirmed physical address. Relay coil/interface ratings, flyback/suppression, output common/polarity, valve voltage, pneumatic design, interlock and feedback remain TBD/UNVERIFIED.

## 6. Vision taxonomy reconciliation

Canonical software/Web SCADA production taxonomy:

- OK → PASS_THROUGH
- MISSING → BIN_1
- BROKEN → BIN_2
- WRONG_MODEL → BIN_3
- ERROR/TIMEOUT → UNRESOLVED

`WRONG_MODEL` means a different blister/product model mixed into the single-model line. Any `MISALIGNED` entry in HW-R02 is **STALE CROSS-TEAM SEMANTIC / REQUIRES HARDWARE CHECKPOINT CORRECTION** and must not be implemented as the current production taxonomy.

## 7. Verification evidence required

A row may move from TBD only after recording the hardware/electrical source and revision, live GX Works2 project/device, datatype/width/order, units/scaling/limits, owner/direction, startup/disconnect/reset behavior, controlled read-only evidence and reviewer/date. Commissioning PASS/FAIL evidence is still required.

Remaining hardware blockers include final GX Works2 I/O Assignment; verified PLC IP/communication; final X/Y/M/D map; VACUUM_CMD/VACUUM_OK; FLS/RLS/DOG; servo status/alarm; ballscrew leads; strokes; pulley diameter; conveyor scaling; units/scaling; final product trigger sensor; Vision trigger wiring/handshake; and commissioning evidence.

## 8. Legacy quarantine

`Q03UDV`, `QD75D2N`, `QD77MS4`, `HC-MFS13`, the previous Y=HG-KR13 axis assignment, historical IPs and sample device mappings are:

**LEGACY / SUPERSEDED / DO NOT USE FOR CURRENT COMMISSIONING**

They are not evidence for current HW-R02. Historical details remain in Git for traceability and must not be copied into configuration without independent verification.

## 9. Commissioning gate

This map is not approved for implementation until critical rows have verified evidence, the read-only path has passed staged review, and a separate safety review approves any future command contract. Full-speed operation remains prohibited until the hardware roadmap and safety review are complete.
