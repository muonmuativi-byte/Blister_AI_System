# Hardware Integration Handoff

**Updated:** 2026-09-26 (Asia/Saigon)
**Phase:** H0-SW — Hardware Contract & Device Map Sanitation
**Status:** DOCUMENTATION ONLY / NOT WIRED / NOT COMMISSIONED / NOT SAFE TO RUN
**Git state inspected:** `1464630` (`docs: reconcile project context with git state`)

H0-SW prepares contracts and verification gates only. No PLC/camera connection, output force, servo enable, motion, communication library installation, database migration or runtime implementation was performed.

## 1. Current software baseline

- Simulation baseline: commit `08f9382`, tag `simulation-baseline-v1`.
- Current runtime sources are `FakePLC` and `SimulatedVision`, both producing `SIMULATION` data.
- Mitsubishi PLC, QD77 motion, servo hardware, VisionPro and camera are **NOT INTEGRATED**.
- MAIN database remains `blister_ai`; H0-SW does not read or write it.
- Software evidence and remaining limitations are in `FINAL_SOFTWARE_E2E.md`.

Current architecture:

```text
FakePLC → simulation Gateway runner → PostgreSQL → FastAPI → Web SCADA
SimulatedVision ────────────────────────┘
```

Intended architecture after staged validation:

```text
MitsubishiPLC adapter ─┐
                       ├→ normalized domain contracts → Gateway → PostgreSQL → FastAPI → Web SCADA
VisionPro/Basler adapter┘
```

Frontend/API/business services must remain independent of Mitsubishi device addresses and vendor payloads.

## 2. Current hardware checkpoint

These models are recorded from the H0-SW checkpoint supplied by the user. Physical labels, manuals, electrical drawings, firmware, parameters and wiring still require evidence during commissioning.

| Function | Recorded hardware | Status / uncertainty |
| --- | --- | --- |
| Base | Mitsubishi Q33B | Recorded; installation evidence TBD |
| PLC power | Mitsubishi Q61P | Recorded; wiring/ratings TBD |
| CPU | Mitsubishi Q04UDEHCPU | Recorded; active project/firmware/network TBD |
| Motion | Mitsubishi QD77MS4 | 4-axis Simple Motion, SSCNET III/H; not commissioned |
| Digital input | Mitsubishi QX42 | Wiring and terminal assignment TBD |
| Digital output | Mitsubishi QY42P | Wiring and terminal assignment TBD; no force/output write approved |
| XYZ amplifier | Mitsubishi MR-J4W3-444B | Recorded; compatibility and parameters require manual verification |
| Conveyor amplifier | Mitsubishi MR-J4-10B | Recorded; compatibility and parameters TBD |
| X motor | Mitsubishi HF-KP23 | Recorded; **HF-KP23 / MR-J4W3-444B compatibility must be manually verified** |
| Y motor | **TBD — likely Mitsubishi HG-KR13** | Candidate only; not final |
| Z motor | Mitsubishi HG-KR13B | Recorded; brake wiring and compatibility TBD |
| Conveyor motor | Mitsubishi HG-KR13 | Recorded; gearing/scaling/compatibility TBD |

```text
QD77MS4
  |
  +-- MR-J4W3-444B
  |     +-- X = HF-KP23
  |     +-- Y = TBD, likely HG-KR13
  |     +-- Z = HG-KR13B
  |
  +-- MR-J4-10B
        +-- Conveyor = HG-KR13
```

Axis Y remains **TBD**. The system is not wired or commissioned and must be treated as **not safe to run**.

## 3. Current software contract verified from source

| Source | Current behavior | Confirmed gap / integration consequence |
| --- | --- | --- |
| `gateway/plc/interface.py` | `PLCInterface` exposes only abstract `read_data(self)` | No return type/schema; no typed connection quality, trigger or command contract |
| `gateway/plc/fake_plc.py` | Returns a dict with position, speed, counter, alarm, running, servo ready and connected | `product_event` is mutable adapter state outside `PLCInterface`; simulation values/units are not machine evidence |
| `gateway/main.py` | Creates collection source `SIMULATION`, instantiates `FakePLC()` and `SimulatedVision()` directly | Runner is simulation-specific; no source selection/dependency injection or REAL runner exists |
| `gateway/main.py` | `build_frame()` calls `plc.read_data()` then reads `plc.product_event` | A real adapter cannot comply cleanly using only the current abstract PLC contract |
| `gateway/main.py` | Rejects non-SIMULATION triggers/results and uses synthetic `simulate_sorting()` | Correct guard for simulation, but not an implementation path for real inspection/sort acknowledgement |
| `vision/interface.py` | `VisionInterface.inspect(product_id: str) -> Inspection` | Stronger than PLC contract; still lacks explicit trigger context/cycle ID and adapter health contract |
| `vision/simulator.py` | Produces normalized OK/NG/ERROR/TIMEOUT and synthetic sorting acknowledgement | `inspection_time=0`, default metadata and sort result are simulation-only; no image or real performance evidence |
| `core/models.py` — `Machine` | `position_x`, `speed`, `counter`, `alarm`, `connected` are mandatory; `running` and `servo_ready` may be null | Mandatory numeric/bool fields cannot represent all REAL unavailable states without fabrication; contract review is required before REAL ingestion |
| `core/models.py` — `Frame` | Timezone-aware timestamp, run/sequence, `Machine`, boolean `product_event` | Trigger is only boolean; no durable PLC cycle ID or encoder-at-trigger field |
| `core/models.py` — `Inspection` | Result enum OK/NG/ERROR/TIMEOUT; NG requires `defect_type`; OK forbids it; source SIMULATION/REAL/UNKNOWN | Camera/model defaults are simulation-oriented; no cavity/location or encoder trigger position; `sorted_to` is a separate field |
| `database/repository.py` | Validates normalized `Frame`, persists samples/transitions/triggers atomically and idempotently | Assumes current `Machine` shape; REAL adapter must not bypass model/source/lifecycle checks |
| `database/products.py` | Durable product trigger precedes terminal inspection; preserves source and rejects conflicting retry payload | Useful hardware boundary; result association still depends on robust product/cycle correlation supplied upstream |
| `database/service.py` | Snapshot/API/AI share normalized source and freshness data | Missing REAL fields must remain unavailable; no frontend device address dependency should be introduced |

### Confirmed runtime gaps

1. `PLCInterface.read_data()` has no typed return contract.
2. `product_event` is outside the abstract PLC interface.
3. The gateway runner hard-codes `FakePLC` and collection source `SIMULATION`.
4. The runner hard-codes `SimulatedVision` and synthetic sorting.
5. A REAL source runner/adapter composition is not implemented.
6. Required `Machine` fields cannot express every unavailable hardware state without a contract change.
7. `Inspection` supports OK/NG/ERROR/TIMEOUT and `defect_type`, but lacks optional defect location/cavity and encoder-at-trigger context.
8. Real sort acknowledgement must come from a verified PLC/actuator feedback path; it must not be inferred from the vision classification or `Vision Done`.

## 4. Normalized source and quality rules

SCADA/API/domain values must carry source semantics:

- `SIMULATION`: generated only by FakePLC/SimulatedVision or explicit simulation tooling.
- `REAL`: accepted only from an implemented and validated real adapter path.
- `UNKNOWN`: origin or quality cannot be established.

Connection/freshness and source are separate. Hardware not connected must not generate fake `REAL` samples. Missing or unsupported values remain `UNKNOWN`, `TBD` or `NOT_AVAILABLE` as appropriate; never substitute `0`, `false`, `NORMAL` or `READY` merely to satisfy the current model.

A small reviewed model evolution may be required before REAL ingestion. Do not loosen validation silently or encode missing data using valid-looking numbers.

## 5. PLC integration prerequisites

Use `PLC_DEVICE_MAP.md` as the only active map template. Before implementation, confirm:

- physical model/nameplate and module slot order;
- active GX Works project/revision and owner;
- communication path, PLC/PC network configuration, protocol/library and reconnect behavior;
- exact devices, datatype/signedness/width, byte/word order, scaling, units and rollover;
- RUN/mode/safety/servo semantics and behavior during disconnect/restart;
- product trigger edge, product/cycle ID, encoder position and retry/reset behavior;
- heartbeat and quality rules;
- alarm codebook and raise/clear/latch semantics;
- read ownership and a separately reviewed command allowlist.

No PLC write is approved in H0-SW. Start with read-only access in H1.

## 6. Vision and product tracking contract

The desired classification and handshake are specified in `VISION_HARDWARE_CONTRACT.md`.

High-speed tracking concept:

```text
Photoelectric trigger
  → durable Product ID + cycle ID + trigger timestamp
  → conveyor encoder position at trigger
  → vision classification
  → encoder-based product tracking
  → pick window
  → XYZ flying pick
  → fixed defect bin
```

Routing concept:

- OK: pass through conveyor.
- MISSING: Bin 1.
- BROKEN: Bin 2.
- MISALIGNED: Bin 3.

Tracking must be position/encoder based, not delay-timer based. No pick-station sensor is assumed; that decision remains subject to commissioning evidence. Classification, pick request, pick completion and confirmed destination are distinct lifecycle facts.

## 7. Staged hardware integration roadmap

| Stage | Scope / acceptance intent |
| --- | --- |
| H1 | **READ-ONLY PLC CONNECTION** — connect with reviewed network configuration; read only confirmed harmless devices; no output/servo/motion |
| H2 | Heartbeat and connection quality — distinguish connected/stale/disconnected/unknown and test recovery |
| H3 | Real telemetry normalization — map verified datatype/scaling/unit/source without fake defaults |
| H4 | REAL vs SIMULATION comparison — same normalized contract and APIs, clearly separated source |
| H5 | Safe command handshake design and allowlist — design/review only before enabling any write; PLC retains interlocks/safety |
| H6 | VisionPro/Basler adapter — normalized inspection and adapter health without database writes inside adapter |
| H7 | PLC/Vision trigger-result handshake — cycle correlation, ready/busy/done/error, timeout/retry/reset |
| H8 | Encoder product tracking — deterministic trigger-to-pick association and rollover/restart handling |
| H9 | Static reject test — isolated, guarded, low-risk physical validation with confirmed feedback |
| H10 | Low-speed continuous tracking — observe misses/duplicates and recovery at controlled speed |
| H11 | Slow flying pick — validate motion window, vacuum/release feedback and failed-pick handling |
| H12 | Speed increase / Hardware E2E — staged speed increase, final PLC→Gateway→DB→API→SCADA/reporting/recovery evidence |

No full-speed commissioning before H1–H11 evidence and safety review are complete.

## 8. Safety ownership and stop conditions

- PLC/safety circuit owns emergency stop, permissives, interlocks and realtime motion.
- Web SCADA may become a supervisory command client only after H5 and must receive explicit acknowledgement.
- AI remains advisory and cannot issue machine commands.
- Stop integration if hardware identity, wiring, device semantics, feedback, source quality or safety ownership is ambiguous.
- Do not force outputs, enable servo, jog axes or run motion merely to discover mapping.

## 9. H0-SW deliverables and next gate

H0-SW produces documentation only:

- sanitized `PLC_DEVICE_MAP.md` with every device/write permission at `TBD`;
- normalized vision contract and transient handshake concept;
- source-verified software gap list;
- staged H1–H12 roadmap.

Next hardware gate after review is **H1 — READ-ONLY PLC CONNECTION**. H1 still requires the communication/network/device prerequisites above and must be authorized separately.
