# Hardware Integration Handoff

**Updated:** 2026-10-05 (Asia/Saigon)
**Phase:** SW-HW-SYNC-01 — reconcile hardware checkpoint HW-R02
**Status:** SOFTWARE REFACTOR ONLY / NO MITSUBISHI DRIVER / NO HARDWARE ACCESS / NOT COMMISSIONED
**Git state inspected:** `b90d9c4` (`feat: complete simulation tracking mvp`)

H0-SW is complete at `15aca4d`; H0-HW is complete at `3add357`; SW-H1A is complete at `38a43d8`; SW-H1B is complete at `7856710`; SW-H1C is complete at `f291265`; SW-V1A is complete at `6ac8f07`; SW-V1B is complete at `986b807`; SW-V1C is complete at `6a0b2dd`; SW-P1A is complete at `8086c41`; SW-P1B is complete at `351a1f0`; SW-P1C is complete at `0337b02`; SW-SIM-MVP is complete at `b90d9c4` and freezes hardware-independent tracking work. HW-R02 is the current hardware documentation authority. No Mitsubishi/VisionPro communication or driver, functional REAL runner, Device Map consumption, PLC/camera connection, wiring change, mains energization, output force, servo enable, motion, dependency installation, database migration or hardware/database access was performed.

Read these H0-HW documents before any physical work:

- `ELECTRICAL_ARCHITECTURE.md`
- `HARDWARE_BOM_STATUS.md`
- `WIRING_CHECKLIST.md`
- `COMMISSIONING_CHECKLIST.md`

Current blocking items include verifying that the physical MR-J4W3-444B software is D0 or later, AC/24 V load and protection design, exact cables/connectors, QX42/QY42P common/polarity, camera/lighting/vacuum hardware and the full E-stop/STO safety design. These remain unverified even where user-confirmed hardware is available.

## 1. Current software baseline

- Simulation baseline: commit `08f9382`, tag `simulation-baseline-v1`.
- Current functional runtime sources are `FakePLC` and `SimulatedVision`, both producing `SIMULATION` data. PLC and Vision each have an independent SIMULATION/REAL selector; unsupported REAL values fail without fallback.
- Mitsubishi PLC, QD77 motion, servo hardware, VisionPro and camera are **NOT INTEGRATED**.
- MAIN database remains `blister_ai`; SW-H1C does not read or write it and needs no migration.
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

These models combine the H0-SW checkpoint and the H0-HW fact reconciliation supplied by the user. User confirmation records assignment/availability; physical labels, software revision, electrical drawings, parameters and wiring still require evidence during commissioning.

| Function | Recorded hardware | Status / uncertainty |
| --- | --- | --- |
| Base | Mitsubishi Q33B | Recorded; installation evidence TBD |
| PLC power | Mitsubishi Q61P | Recorded; wiring/ratings TBD |
| CPU | Mitsubishi Q04UDEHCPU | Recorded; active project/firmware/network TBD |
| Rack order | Q61P → Q04UDEHCPU → QY42P → QX42 → QD75MH4 | Current HW-R02 order; slot/I/O assignment evidence remains TBD |
| Motion | Mitsubishi QD75MH4 | **FINAL for HW-R02**; parameters, addresses and commissioning evidence TBD |
| Digital input | Mitsubishi QX42 | Wiring and terminal/device assignment TBD/UNVERIFIED |
| Digital output | Mitsubishi QY42P | Wiring and terminal/device assignment TBD/UNVERIFIED; no force/output write approved |
| XYZ amplifier | Mitsubishi MR-J4W3-444B | Available; actual software revision TBD. HF-KP23 requires D0 or later |
| Conveyor amplifier | Mitsubishi MR-J4-10B | Recorded; compatibility and parameters TBD |
| X motor | Mitsubishi HF-KP23 | Available/user-confirmed; official transition handbook supports MR-J4W3-444B with software D0 or later; physical revision unverified |
| Y motor | Mitsubishi HG-KRO53B | Exact HW-R02 checkpoint string; do not silently rename; physical nameplate/cable/commissioning evidence TBD |
| Z motor | Mitsubishi HG-KR13B | Motor and brake cable available; cable identity/brake design, ballscrew pitch and travel TBD |
| Conveyor motor | Mitsubishi HG-KR13 | User-confirmed; pulley diameter and gear ratio TBD; gearbox likely present but unverified |
| 24 VDC PSU | Exact model TBD | Available/user-confirmed: 24 VDC, rated 5 A; load adequacy and wiring unverified |
| 5 VDC PSU | Exact model/rating TBD | Available; final requirement TBD/possibly not required |
| Product trigger | OPTEX FA FASTUS Z3D-100N | Available/model confirmed; diffuse-reflective, NPN, 10–30 VDC, ≤500 µs; wiring/QX assignment unverified |
| Motion cable | SSCNET III/H, exact part TBD | Available; part number/length/condition/station order unverified |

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

Axis Y is recorded exactly as **HG-KRO53B** in HW-R02. Do not normalize this string without newer evidence. QD77MS4 and the earlier Y=HG-KR13 assignment are **LEGACY / SUPERSEDED / DO NOT USE FOR CURRENT COMMISSIONING**. The system is not wired or commissioned and must be treated as **not safe to run**.

Vacuum hardware concept: `QY42P → relay K1 → 4V210-08 → vacuum generator → suction cup`. Software-facing command is `VACUUM_CMD`; feedback is `VACUUM_OK`; `BLOW_OFF_CMD` is future. Physical address, polarity, interlocks, pressure threshold and feedback wiring remain TBD/UNVERIFIED. No output write or Web SCADA command path is approved.

## 3. Current software contract verified from source

| Source | Current behavior | Confirmed gap / integration consequence |
| --- | --- | --- |
| `gateway/plc/interface.py` | `MachineSnapshot` keeps seven normalized fields and permits unavailable live values; `AdapterHealth` exposes CONNECTED/DISCONNECTED/ERROR, last success and optional diagnostic; `PLCInterface` requires telemetry, product-event and health methods | Health is adapter communication only; no ladder heartbeat/reconnect policy or cycle/encoder identity |
| `gateway/plc/fake_plc.py` | Implements all interface methods; connected ticks keep existing values/cadence; deterministic disconnect ticks expose null live fields and preserve last success | Simulation values/units are not machine evidence; disconnect is the existing lifecycle, not random failure |
| `gateway/plc/factory.py` | `BLISTER_PLC_SOURCE` resolves to enum SIMULATION/REAL; absence defaults SIMULATION; invalid is an error. Factory creates FakePLC only for SIMULATION and guards REAL | MitsubishiPLC/REAL communication remains unimplemented; no fallback from REAL or invalid input |
| `gateway/main.py` | Resolves PLC and Vision source independently, creates both through factories before collection creation and labels the run from validated PLC source | Current processing remains simulation-only and rejects REAL triggers; REAL/hybrid orchestration requires implemented adapters and later reviewed orchestration |
| `gateway/main.py` | `build_frame()` reads telemetry, health and optional trigger only through `PLCInterface`; rejects inconsistent health/snapshot and disconnected trigger | No retry/reconnect loop; a future REAL adapter must normalize its own transport failures |
| `gateway/main.py` | Rejects non-SIMULATION triggers/results and uses synthetic `simulate_sorting()` | Correct guard for simulation, but not an implementation path for real inspection/sort acknowledgement |
| `vision/interface.py` | `VisionInterface.inspect(product_id: str) -> Inspection` | Stronger than PLC contract; still lacks explicit trigger context/cycle ID and adapter health contract |
| `vision/factory.py` | `BLISTER_VISION_SOURCE` resolves to SIMULATION/REAL independently of PLC; missing defaults SIMULATION; invalid/REAL fail without simulator fallback | VisionProAdapter/REAL acquisition remains unimplemented |
| `vision/simulator.py` | Produces normalized OK/NG/ERROR/TIMEOUT and canonical MISSING/BROKEN/WRONG_MODEL defects; unknown inspection time is null; synthetic sorting acknowledgement is an explicit separate helper | Explicit simulation identity and sort acknowledgement are simulation-only; no image or real performance evidence |
| `core/models.py` — `Machine` | All seven keys remain required; six live values may be null, while `connected` remains bool. Disconnected snapshots with known live values are rejected | `None` means UNKNOWN/UNAVAILABLE. Alarm remains compatible 0/1/None; no valid-looking zero/false is fabricated |
| `core/models.py` — `Frame` | Timezone-aware timestamp, run/sequence, `Machine`, boolean `product_event` | Trigger is only boolean; no durable PLC cycle ID or encoder-at-trigger field |
| `core/models.py` — `Inspection` | Result enum OK/NG/ERROR/TIMEOUT; NG requires MISSING/BROKEN/WRONG_MODEL; OK/ERROR/TIMEOUT forbid a defect; optional confidence/time/camera/model/image use null when unknown and preserve numeric 0.0; `sorted_to` is separate | No structured error code/detail, cavity/location or encoder trigger position; sorting still requires PLC/sorter feedback |
| `database/repository.py` | Validates normalized `Frame` and stores telemetry in JSONB; JSON null passes without replacing it with zero/false | Payload object is NOT NULL, but individual JSON values may be null; no schema migration is required |
| `database/products.py` | Durable product trigger precedes terminal inspection; preserves source and rejects conflicting retry payload | Useful hardware boundary; result association still depends on robust product/cycle correlation supplied upstream |
| `database/service.py` | Snapshot/API/AI return null normalized fields; alarm assessment stays UNKNOWN when RUN/speed/alarm input is unavailable | FRESH describes sample/transport freshness, not completeness, machine safety or NORMAL state |

### SW-H1C result and remaining runtime gaps

SW-H1C introduces one validated PLC source key and a centralized adapter factory. Missing configuration preserves SIMULATION; explicit SIMULATION creates FakePLC; invalid or REAL configuration fails without fallback. REAL fails before collection creation, so no fake REAL run/frame can be persisted. Vision remains independently constructed as SimulatedVision. Focused runtime/contract/product/run tests passed 40/40; full Python regression passed 131/131. No frontend changed, so JavaScript regression was not required for this phase.

### SW-V1B Vision source boundary

`BLISTER_VISION_SOURCE` now follows the same strict selection style through a separate Vision enum/factory. SIMULATION constructs the normalized `SimulatedVision`; malformed values error; REAL fails before collection/session/frame/inspection persistence because no real adapter exists. Gateway resolves both source settings and creates both adapters before `create_run()`. PLC and Vision settings remain structurally independent and no simulator can emit a fake REAL inspection.

Focused Vision/config/V1A/PLC/product tests passed 33/33; full Python regression passed 146/146; AST passed. Frontend was unchanged, so JavaScript regression was not required.

### SW-V1C Vision result and failure semantics

The normalized contract now treats `OK` and `NG` as completed classifications, while `ERROR` and `TIMEOUT` are terminal failures without a defect class. ERROR/TIMEOUT remain visible, keep `defect_type=null` and `sorted_to=UNKNOWN`, and are never counted or routed as NG. New inspections begin with unknown sorting outcome; only the separate simulation helper can create simulated sorting acknowledgement.

Unknown `confidence`, `inspection_time`, `camera_id`, `model_version` and `image_path` are null. Measured numeric `0.0` remains valid, while empty identity/path strings are rejected. SimulatedVision and Gateway failure fallback no longer fabricate `inspection_time=0`. Existing JSONB/API/SCADA/export paths already support null and distinguish all four result values, so no migration or frontend change is required. Focused Vision/product tests passed 28/28 and full Python regression passed 148/148.

### SW-P1A Product and trigger/cycle identity

Product ID is the durable software/domain identity for one physical blister. The current runtime creates it only after an accepted trigger sample belongs to an active machine run, persists it in `blister.product_events`, passes the same value to Vision, requires Inspection to return it unchanged, and uses it as the durable product/result key. Primary/unique constraints plus exact retry comparison prevent a retry from creating a second logical product or silently replacing its result.

The standalone legacy Vision generator and batch helper now also require caller-supplied Product IDs; they can no longer create identities through ProductManager. Product identity ownership therefore remains outside both normalized and legacy Vision inspection functions.

Trigger/Cycle ID is a separate machine-side correlation concept. It must not be assumed equal to Product ID, frame sequence, telemetry counter or a future PLC register. No verified PLC cycle representation exists yet, so SW-P1A intentionally leaves `ProductEvent` as a consume-once marker and does not invent a synthetic field, device address or schema. No runtime association uses “latest product”; pending work is tied to the originating sample and exact Product ID. Focused product/regression/PLC/Vision tests passed 62/62; full Python passed 149/149.

### SW-P1B Product process/tracking state

`ProductTracking` is a top-level frozen pure-domain contract with five process stages: CREATED (durable identity exists), INSPECTION_PENDING (inspection requested/waiting), NO_ACTION_REQUIRED (valid OK classification requires no reject action, but does not confirm physical conveyor exit), ACTION_PENDING (valid NG classification requires later machine action), and EXCEPTION (ERROR/TIMEOUT left unresolved). Product ID never changes through its transition methods, while result and defect remain solely in the attached `Inspection`.

The original P1B contract had no routing destination, encoder data or physical-completion state. It only accepts an Inspection whose `sorted_to` remains UNKNOWN. Repeated identical begin/complete transitions are deterministic no-ops; mismatch, conflict, skipped pending state and backward transition are rejected. `simulate_sorting()` remains a separate synthetic SIMULATION acknowledgement and cannot be treated as routing intent or REAL sorter feedback. SW-P1B focused tests passed 70/70 and full Python passed 157/157.

### SW-P1C Simulation runtime integration

For each durable pending product event, `process_frame()` now constructs `ProductTracking` from the exact Product ID, enters INSPECTION_PENDING before calling Vision, applies the raw Inspection while `sorted_to` is UNKNOWN, and only then calls `simulate_sorting()` for the existing simulation-only acknowledgement and persistence. OK, NG and ERROR/TIMEOUT therefore resolve respectively to NO_ACTION_REQUIRED, ACTION_PENDING and EXCEPTION before synthetic sorting occurs.

The final tracking object and acknowledged Inspection live only in the existing same-frame database-retry cache. A retry reuses both and does not call Vision or advance the process state again; the cache is cleared after successful persistence. There is no global registry and process state does not survive a process restart. The existing schema has no separate process-state persistence field, so SW-P1C deliberately adds no migration and makes no durability claim.

Focused product/tracking/regression/PLC/Vision tests passed 71/71; full Python passed 158/158 and AST parsing passed for 77 Python files. Frontend remained unchanged, so JavaScript regression was not required.

### SW-SIM-MVP Routing intent and software freeze

The runtime-only `routing_intent` is separate from process state, Vision classification and `sorted_to`. Canonical decisions are OK→PASS_THROUGH, MISSING→BIN_1, BROKEN→BIN_2, WRONG_MODEL→BIN_3 and ERROR/TIMEOUT→UNRESOLVED. PASS_THROUGH does not confirm conveyor exit; BIN destinations are desired future actions rather than arrival acknowledgements; UNRESOLVED does not invent a PLC fail-safe policy.

Gateway ordering is raw Inspection → ProductTracking completion → routing intent → simulation-only `simulate_sorting()` → persistence. Routing is retained in the same-frame retry cache, keyed and cross-checked by durable Product ID, then discarded after success. It does not survive restart and no schema field was overloaded or added.

Automated simulation E2E exercised actual `FakePLC`, Gateway, a repository memory double, `SimulatedVision`, routing, synthetic acknowledgement and persistence for six sequential products. IDs, defects, process states and routing decisions remained independent. This does not demonstrate PostgreSQL integration, encoder-based simultaneous conveyor tracking or hardware behavior. Focused tests passed 74/74, full Python passed 161/161 and AST parsing passed for 77 files; frontend remained unchanged.

**SIMULATION TRACKING MVP is complete. Hardware-independent tracking software is frozen.** Do not implement the remaining items using guessed hardware data. The freeze permits bug fixes and later integration after verified hardware handoff.

Deferred work is grouped as:

- **A. REAL hardware adapters:** MitsubishiPLC, verified PLC protocol/IP and Device Map, VisionProAdapter/Basler acquisition, PLC/Vision handshake and REAL sort acknowledgement.
- **B. Encoder/conveyor tracking:** Trigger/Cycle ID, trigger encoder position, verified pulse/mm scaling, conveyor position correlation and pick window.
- **C. Hardware E2E / flying pick:** commissioned safety/interlocks, real multi-product correlation, motion execution, feedback and flying-pick validation.

Remaining gaps:

1. PLC and Vision source selection are explicit and independent, but the only functional adapter for each is SIMULATION. `process_frame()` is still simulation-only and future REAL/hybrid commissioning needs implemented adapters and reviewed orchestration.
2. No MitsubishiPLC adapter, communication library/protocol, functional REAL runner or Device Map integration exists.
3. Product ID and runtime process-state ordering are defined. `ProductEvent` is still only the trigger marker; durable/cross-frame tracking, a separate verified Trigger/Cycle ID, encoder position and hardware correlation remain future work.
4. Adapter communication health and unavailable values are defined. PLC ladder heartbeat, diagnostic taxonomy and reconnect policy remain future work; never fabricate zero/false/NORMAL/READY.
5. `Inspection` lacks a reviewed structured error code/detail for ERROR/TIMEOUT, optional defect location/cavity and encoder-at-trigger context. Diagnostic prose must not be placed in `defect_type`.
6. Real sort acknowledgement must come from verified PLC/actuator feedback, never from vision classification or `Vision Done`.
7. The standalone legacy `vision_simulator`/`vision_trigger`/`vision_logger` utility is outside the Gateway contract and supports only OK/NG; do not promote it into the REAL runtime path.

### HW-R02 normalized-contract gap audit

The current software foundation already provides PLC/Vision adapter boundaries, unavailable-value semantics, adapter health, independent SIMULATION/REAL source selection with REAL fail-fast guards, canonical Inspection semantics, durable Product ID ownership, ProductTracking, RoutingIntent and the simulation tracking MVP.

The current normalized runtime models still need future reviewed extension for:

- per-axis X/Y/Z/Conveyor ready, position, speed, running and alarm;
- vacuum command state and vacuum feedback state;
- emergency-stop, safety-ready, servo-ready/alarm, air-pressure, FLS, RLS, DOG/home, STO and main-control-power states;
- transient Vision trigger/busy/done/error correlation and defect location;
- real conveyor encoder position and verified units/scaling;
- independent Cycle/Trigger correlation; and
- real sorter acknowledgement from PLC/actuator feedback.

These are documented gaps only. The current aggregate `MachineSnapshot` fields must not be relabeled as verified per-axis or safety data, and unavailable input must remain `None`/`UNKNOWN`/`NOT_AVAILABLE`, never fabricated as zero, false, READY or NORMAL.

## 4. Normalized source and quality rules

SCADA/API/domain values must carry source semantics:

- `SIMULATION`: generated only by FakePLC/SimulatedVision or explicit simulation tooling.
- `REAL`: accepted only from an implemented and validated real adapter path.
- `UNKNOWN`: origin or quality cannot be established.

Connection/freshness and source are separate. Hardware not connected must not generate fake `REAL` samples. Missing or unsupported values remain `UNKNOWN`, `TBD` or `NOT_AVAILABLE` as appropriate; never substitute `0`, `false`, `NORMAL` or `READY` merely to satisfy the current model.

SW-H1B completed the reviewed nullable model evolution without a schema migration. A REAL adapter must still supply every normalized key, use null only for unavailable values and pass the same validation; do not loosen validation silently.

## 5. PLC integration prerequisites

Use `PLC_DEVICE_MAP.md` as the only active map template. Before implementation, confirm:

- physical model/nameplate and final rack/slot evidence for HW-R02;
- final GX Works2 I/O Assignment and active project/revision;
- verified PLC IP/communication configuration, protocol/library and reconnect behavior;
- final X/Y/M/D Device Map, datatype/signedness/width and byte/word order;
- confirmed `VACUUM_CMD` and `VACUUM_OK` addresses, polarity, interlocks and feedback;
- final FLS/RLS/DOG mapping and servo status/alarm mapping;
- ballscrew leads, axis strokes, conveyor pulley diameter and conveyor scaling;
- engineering units/scaling, limits and rollover;
- final product trigger sensor and edge/debounce behavior;
- final Vision trigger wiring and PLC/Vision handshake;
- Product/Cycle ID, encoder position and retry/reset behavior;
- heartbeat, quality and alarm raise/clear/latch semantics;
- commissioning PASS/FAIL evidence.

There is no approved write allowlist. Any future command design requires a separate safety/interlock review; this phase does not create one.

No PLC write is approved in H0-SW, H0-HW, SW-H1A, SW-H1B or SW-H1C. Hardware H1 read-only access is postponed until the minimum safe PLC-only wiring has documented C0–C4 evidence and the user authorizes H1 separately.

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
- WRONG_MODEL: Bin 3.

`WRONG_MODEL` means a different blister/product model on the single-model line. HW-R02 entries using `MISALIGNED` are **STALE CROSS-TEAM SEMANTIC / REQUIRES HARDWARE CHECKPOINT CORRECTION**. `MISALIGNED` is not the current production taxonomy; pose/alignment/tracking faults are not mapped to `WRONG_MODEL`.

User-confirmed final motion concept:

- conveyor direction is the primary product-travel direction;
- X is parallel to the conveyor and intended as the future velocity-matching/flying-pick axis;
- Y moves across the conveyor toward the fixed bins;
- Z is the vertical vacuum-pick axis;
- OK products continue untouched along the conveyor.

This is a design concept, not mechanical or commissioning evidence. Ballscrew pitch, travel, pulley diameter, gearbox presence/ratio, encoder scaling and all servo parameters remain TBD. Do not calculate encoder-to-mm scaling yet.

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

## 9. H0-SW completion, H0-HW deliverables and next gate

H0-SW is complete at commit `15aca4d` and produced:

- sanitized `PLC_DEVICE_MAP.md` with every device/write permission at `TBD`;
- normalized vision contract and transient handshake concept;
- source-verified software gap list;
- staged H1–H12 roadmap.

H0-HW adds documentation only:

- `ELECTRICAL_ARCHITECTURE.md` — manual-backed logical power, motion and network architecture without terminal wiring;
- `HARDWARE_BOM_STATUS.md` — availability/verification gaps without guessed parts;
- `WIRING_CHECKLIST.md` — all physical items initially NOT VERIFIED/TBD;
- `COMMISSIONING_CHECKLIST.md` — controlled C0–C15 gates with no full-speed authorization.

The next software stage remains **H1 — READ-ONLY PLC CONNECTION**, but it is postponed until the minimum safe PLC-only installation passes C0–C4, the read-only network/device scope is reviewed and the user authorizes H1 separately. H0-HW does not authorize PLC writes, servo ON, motion or wiring/energization.
