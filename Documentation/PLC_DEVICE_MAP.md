# PLC Device Map — Real Hardware Template

**Phase:** H0-SW — documentation/contract preparation only
**Status:** NOT VERIFIED / NOT COMMISSIONED / NOT SAFE TO RUN
**Updated:** 2026-09-26 (Asia/Saigon)

> Đây là template thu thập và xác minh device map. Không có PLC device address hoặc lệnh ghi nào được phê duyệt trong tài liệu này. Mọi ô `TBD` phải được xác minh từ hardware label, GX Works project đang chạy, electrical drawing và test commissioning có kiểm soát.

## 1. Current hardware checkpoint

Các model dưới đây được ghi nhận từ checkpoint H0-SW của người dùng; hệ thống chưa được đấu dây hoặc commissioning nên đây chưa phải bằng chứng vận hành.

| Function | Recorded hardware | Status / notes |
| --- | --- | --- |
| Base | Mitsubishi Q33B | Recorded; physical installation evidence TBD |
| PLC power | Mitsubishi Q61P | Recorded; wiring/ratings TBD |
| CPU | Mitsubishi Q04UDEHCPU | Recorded; firmware/project/communication settings TBD |
| Motion | Mitsubishi QD77MS4 | 4-axis Simple Motion, SSCNET III/H; parameters and axis assignment not commissioned |
| Digital input | Mitsubishi QX42 | Terminal/wiring/device assignment TBD |
| Digital output | Mitsubishi QY42P | Terminal/wiring/device assignment TBD; no output is approved for forcing |
| Multi-axis servo amplifier | Mitsubishi MR-J4W3-444B | Recorded; X/Y/Z assignment below requires manual/electrical verification |
| Conveyor servo amplifier | Mitsubishi MR-J4-10B | Recorded; parameters and wiring TBD |
| Axis X motor | Mitsubishi HF-KP23 | Recorded; **compatibility with MR-J4W3-444B must be verified from Mitsubishi manuals/nameplates before power or commissioning** |
| Axis Y motor | **TBD — likely Mitsubishi HG-KR13** | Candidate only; do not treat as confirmed |
| Axis Z motor | Mitsubishi HG-KR13B | Recorded; brake wiring/control and compatibility TBD |
| Conveyor motor | Mitsubishi HG-KR13 | Recorded; compatibility, gearing and scaling TBD |

### Motion topology checkpoint

```text
Mitsubishi QD77MS4
  |
  +-- Mitsubishi MR-J4W3-444B
  |     +-- X = Mitsubishi HF-KP23
  |     +-- Y = TBD, likely Mitsubishi HG-KR13
  |     +-- Z = Mitsubishi HG-KR13B
  |
  +-- Mitsubishi MR-J4-10B
        +-- Conveyor = Mitsubishi HG-KR13
```

Axis Y remains **TBD**. This topology is a recorded planning checkpoint, not proof of correct wiring, parameterization or safe operation.

## 2. Communication checkpoint

| Item | Current value |
| --- | --- |
| PLC communication method/module | TBD |
| Protocol/library | TBD |
| PLC IP/port | TBD |
| Industrial PC NIC/IP/subnet | TBD |
| GX Works project/version | TBD |
| Byte/word order | TBD |
| Reconnect/timeout policy | TBD |
| Read polling rate | TBD |
| Write allowlist | **NONE APPROVED** |

No previous IP address or protocol example is current configuration evidence.

## 3. Authority and safety rules

- PLC owns realtime sequence, motion, interlock and safety.
- QD77MS4/servo system owns motion execution according to reviewed PLC/motion logic.
- Web SCADA is supervisory only and consumes normalized API/domain data.
- AI is advisory and must not write PLC or issue machine motion.
- Every future write requires a reviewed semantic command, explicit allowlist, role/policy, PLC interlock, acknowledgement and timeout behavior.
- A row in this table does **not** grant permission to read or write it.
- Missing device values remain `TBD`, `UNKNOWN` or `NOT_AVAILABLE`; they must not be replaced with `0`, `false`, `NORMAL` or `READY`.

## 4. Real device map template

| Semantic Signal | PLC Device | Data Type | Read/Write | Unit | Scaling | Meaning | Safety Ownership | Verification Status | Verification Evidence / Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Machine Running | TBD | TBD | TBD; no write approved | TBD | TBD | Normalized machine running state | PLC sequence | TBD | Confirm semantics, transitions and behavior on disconnect |
| Machine Mode | TBD | TBD | TBD; no write approved | TBD | TBD | AUTO/MANUAL/SETUP or actual mode vocabulary | PLC sequence/safety | TBD | Mode set and encoding must come from active PLC project |
| Emergency/Safety State | TBD | TBD | TBD; no write approved | TBD | TBD | Safety chain/emergency state without inferring safe from missing data | Safety circuit/PLC | TBD | Confirm fail-safe polarity and source; SCADA is observation only |
| Servo System Ready | TBD | TBD | TBD; no write approved | TBD | TBD | Aggregate ready/fault/unavailable state | PLC/motion/servo | TBD | Define whether all axes are included and distinguish unavailable |
| Conveyor Position | TBD | TBD | TBD; no write approved | TBD | TBD | Conveyor encoder/current position | PLC/motion | TBD | Counter width, rollover, origin and physical unit TBD |
| Conveyor Speed | TBD | TBD | TBD; no write approved | TBD | TBD | Actual conveyor speed | PLC/motion | TBD | Actual vs command, sign, unit and scaling TBD |
| Product Trigger | TBD | TBD | TBD; no write approved | TBD | TBD | Edge/event indicating a new blister at inspection reference | PLC sequence/sensor | TBD | Edge polarity, debounce, hold and acknowledgement TBD |
| Product Sequence / Cycle ID | TBD | TBD | TBD; no write approved | TBD | TBD | Correlation ID that survives retry and prevents duplicate products | PLC/Gateway contract | TBD | Width, rollover and reset behavior TBD |
| Vision Ready | TBD | TBD | TBD; no write approved | TBD | TBD | Vision path able to accept a trigger | PLC/Vision boundary | TBD | Handshake direction and failure semantics TBD |
| Vision Busy | TBD | TBD | TBD; no write approved | TBD | TBD | Vision processing in progress for correlated cycle | PLC/Vision boundary | TBD | Must correlate to cycle/product ID |
| Vision Done | TBD | TBD | TBD; no write approved | TBD | TBD | Vision terminal response available | PLC/Vision boundary | TBD | Does not mean sorting succeeded |
| Vision Error | TBD | TBD | TBD; no write approved | TBD | TBD | Vision handshake/inspection failed | PLC/Vision boundary | TBD | Define reset, timeout and terminal behavior |
| Vision Error Code | TBD | TBD | TBD; no write approved | TBD | TBD | Diagnostic code for Vision Error | PLC/Vision boundary | TBD | Code list and unknown-code behavior TBD |
| Vision Result/Class | TBD | TBD | TBD; no write approved | TBD | TBD | Normalized classification OK/MISSING/BROKEN/WRONG_MODEL or error state | Vision classification; PLC consumes reviewed result | TBD | WRONG_MODEL means a different product model; encoding and error/timeout separation TBD |
| Vision Current Product ID | TBD | TBD | TBD; no write approved | TBD | TBD | Correlation identity for current trigger/result | PLC/Vision/Gateway contract | TBD | Encoding/length and lifecycle TBD |
| Axis X Position | TBD | TBD | TBD; no write approved | TBD | TBD | Actual X position, not a motion command | PLC/motion | TBD | Feedback source, sign, unit, origin and scaling TBD |
| Axis Y Position | TBD | TBD | TBD; no write approved | TBD | TBD | Actual Y position, not a motion command | PLC/motion | TBD | Axis Y hardware remains TBD |
| Axis Z Position | TBD | TBD | TBD; no write approved | TBD | TBD | Actual Z position, not a motion command | PLC/motion | TBD | Brake/release and safe-height semantics TBD |
| Vacuum ON Command | TBD | TBD | TBD; no write approved | TBD | TBD | Request to energize vacuum subject to PLC interlocks | PLC sequence/safety | TBD | Command ownership, permissives and reset TBD |
| Vacuum OK Feedback | TBD | TBD | TBD; no write approved | TBD | TBD | Verified vacuum reached/maintained | PLC/sensor | TBD | Sensor type, polarity, threshold and timeout TBD |
| Blow-off Command | TBD | TBD | TBD; no write approved | TBD | TBD | Request to release product subject to PLC interlocks | PLC sequence/safety | TBD | Command ownership, pulse/level semantics and feedback TBD |
| Pick Request | TBD | TBD | TBD; no write approved | TBD | TBD | Request/queue item for a tracked defect pick | PLC sequence/motion | TBD | Must include correlation and pick window; not an immediate motion bit |
| Pick Complete | TBD | TBD | TBD; no write approved | TBD | TBD | Confirmed terminal outcome of a pick cycle | PLC sequence/motion | TBD | Success/failure/cancel states and cycle ID TBD |
| Target Bin | TBD | TBD | TBD; no write approved | TBD | TBD | Requested/confirmed destination bin for classified defect | PLC sequence | TBD | Encoding: MISSING/BROKEN/WRONG_MODEL bins must be reviewed |
| Alarm Code | TBD | TBD | TBD; no write approved | TBD | TBD | Current/latched equipment diagnostic code | PLC/safety/drive owner | TBD | Codebook, severity, raise/clear and latch/reset behavior TBD |
| Heartbeat | TBD | TBD | TBD; no write approved | TBD | TBD | Communication/liveness sequence with quality and age | PLC/Gateway contract | TBD | Direction, counter width, rollover, interval and timeout TBD |

## 5. Verification evidence required per row

A row may move from `TBD` only after recording:

1. hardware/electrical source and revision;
2. GX Works symbol/device and active project revision;
3. datatype, signedness, width, byte/word order;
4. engineering unit, scaling, limits and rollover;
5. read/write owner and any allowed command semantics;
6. behavior at startup, disconnect, timeout, reset and PLC restart;
7. witnessed read-only result first, then separately approved write/handshake test where applicable;
8. reviewer/date in the Evidence / Notes column or linked commissioning record.

## 6. Legacy quarantine

The previous document contained `Q03UDV`, `QD75D2N`, `QD75MH4`, `HC-MFS13`, a historical PLC IP, and sample M/D mappings. They are classified:

**LEGACY / UNVERIFIED / DO NOT USE FOR COMMISSIONING**

- They are not evidence for the current Q04UDEHCPU/QD77MS4 hardware checkpoint.
- The old sample addresses have been removed from the active template to prevent accidental use.
- Historical details remain recoverable from Git history only for traceability.
- Do not copy the former IP, addresses, datatypes, units or scaling into configuration without independent verification.

## 7. Commissioning gate

This map is not approved for implementation until critical rows have verified devices and evidence, the read-only path has passed H1–H4, and a separate H5 review approves any command allowlist. Full-speed operation is prohibited until the staged hardware roadmap and safety review are complete.
