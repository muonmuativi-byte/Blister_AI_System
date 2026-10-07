# Vision Hardware Contract

**Phase:** SW-HW-SYNC-01 — HW-R02 contract reconciliation
**Status:** NORMALIZED RESULT/METADATA CONTRACT + SOURCE GUARD / REAL ADAPTER NOT IMPLEMENTED / NOT COMMISSIONED
**Updated:** 2026-10-05 (Asia/Saigon)

This document defines the normalized boundary for the current simulator and a future VisionPro/Basler adapter. SW-V1A established the inspection taxonomy, SW-V1B added strict runtime source selection, and SW-V1C finalizes nullable metadata and failure semantics. These phases do not change the database schema, PLC program or vision job.

SW-P1A confirms that Product ID is assigned outside Vision and remains the durable software identity of one physical blister. A future Trigger/Cycle ID is a separate machine correlation identity; neither value may be inferred from “the latest product,” and they must not be assumed identical.

SW-P1B keeps process stage separate from Vision semantics: `NO_ACTION_REQUIRED` corresponds only to OK and does not prove physical conveyor exit, `ACTION_PENDING` corresponds to NG without proving any route or sort, and `EXCEPTION` carries ERROR/TIMEOUT through its Inspection. Defect codes remain Inspection data and never become tracking-state names.

SW-P1C enforces this contract in the active simulation Gateway: ProductTracking enters INSPECTION_PENDING before `VisionInterface.inspect(product_id)`, completes from the raw Inspection while `sorted_to=UNKNOWN`, and only then permits `simulate_sorting()` to create the legacy synthetic acknowledgement for persistence. The tracking state is runtime-only, kept solely across a same-frame database retry, and is not durable or physical machine feedback.

SW-SIM-MVP adds a separate runtime-only routing intent after tracking completion and before synthetic sorting. The intent is a desired future action, not physical feedback: OK→PASS_THROUGH, MISSING→BIN_1, BROKEN→BIN_2, WRONG_MODEL→BIN_3 and ERROR/TIMEOUT→UNRESOLVED. It is not persisted and does not survive restart.

## 1. Current source contract

Current source provides:

- `VisionInterface.inspect(product_id: str) -> Inspection`;
- preservation of the supplied product ID;
- normalized results `OK`, `NG`, `ERROR`, `TIMEOUT`;
- canonical defect codes `MISSING`, `BROKEN`, `WRONG_MODEL` for NG; optional `confidence`, `camera_id`, `model_version` and `image_path` in `Inspection`;
- source values `SIMULATION`, `REAL`, `UNKNOWN`;
- independent `BLISTER_VISION_SOURCE=SIMULATION|REAL` selection through `vision/factory.py`: missing defaults SIMULATION, malformed input errors, REAL currently fails fast;
- a simulator that has no real image and whose time/result/sort acknowledgement are synthetic.

Current gaps relevant to real hardware:

- no trigger sequence/cycle context is passed into `VisionInterface.inspect()`;
- no adapter health/ready/busy contract;
- no defect cavity/location field;
- no encoder/product position at trigger;
- `camera_id` and `model_version` default to null so a REAL adapter cannot inherit simulation metadata; the simulator supplies its own explicit simulation identity;
- no VisionPro/Basler adapter or REAL runner exists.

The Gateway resolves PLC and Vision source configuration independently, creates both adapters and only then creates a collection run. Vision REAL/invalid configuration therefore cannot create a run, frame, inspection or fake REAL record. The legacy `vision/vision_simulator.py` generator is not the runtime adapter.

## 2. Canonical business classification

| Business class | Normalized `result` | Normalized `defect_type` | Routing concept |
| --- | --- | --- | --- |
| OK | `OK` | `null` | `PASS_THROUGH` |
| MISSING | `NG` | `MISSING` | `BIN_1` |
| BROKEN | `NG` | `BROKEN` | `BIN_2` |
| WRONG_MODEL | `NG` | `WRONG_MODEL` | `BIN_3` |

`ERROR` and `TIMEOUT` are terminal inspection outcomes but are not defect classes and must not be converted to OK/NG. Both keep `defect_type=null` and `sorted_to=UNKNOWN`. The actual error disposition, stop/retry/manual-review policy remains TBD and must be owned by reviewed PLC/machine logic.

Both map to routing intent `UNRESOLVED`; this does not choose a bin, reject action, stop command or other machine policy. PASS_THROUGH does not prove conveyor exit, and BIN intents do not prove arrival or successful sorting.

`WRONG_MODEL` means a different blister/product model is mixed into a line intended for one target model. It does not mean misalignment, bad pose, rotation or conveyor tracking error. The former `MISALIGNED` class is superseded and is not part of the current production taxonomy. Any HW-R02 entry that still uses `MISALIGNED` is **STALE CROSS-TEAM SEMANTIC / REQUIRES HARDWARE CHECKPOINT CORRECTION**; software and Web SCADA remain on OK/MISSING/BROKEN/WRONG_MODEL.

The business meaning remains subject to VisionPro job labels, samples and acceptance criteria before real commissioning. New normalized writes enforce this vocabulary. Historical JSONB payloads or legacy records may still contain old free-text values; SW-V1A does not rewrite them.

## 3. Desired normalized durable Inspection

Field naming in current Python is lower snake case. The business labels below describe the same intended information; runtime/schema changes are deferred.

| Desired information | Current source coverage | Future hardware requirement |
| --- | --- | --- |
| Product_ID | `product_id`, required | Preserve durable ID from trigger; never generate a replacement inside vision adapter |
| Timestamp | `timestamp`, optional and timezone-aware when present | Capture acquisition/result timestamp semantics and clock source |
| Source | `source` | `REAL` only from validated adapter; otherwise UNKNOWN/NOT_AVAILABLE at boundary |
| Result | `result` = OK/NG/ERROR/TIMEOUT | Keep terminal result separate from handshake flags |
| Defect_Type | `defect_type` | Controlled vocabulary; required for NG, null for OK/ERROR/TIMEOUT |
| Confidence | `confidence`, optional 0..1 | Record only if calibrated/meaningful; otherwise null |
| Defect location / cavity | Not present | Optional normalized cavity/index/coordinates with coordinate system and units defined |
| Inspection time | `inspection_time`, optional nonnegative | Null means unavailable; measured `0.0` remains valid. Define start/end and unit before REAL integration |
| Camera ID | `camera_id`, optional and null by default | Explicit configured real camera identity; no inherited simulation default |
| Model/job version | `model_version`, optional and null by default | Explicit VisionPro job/model/version and controlled deployment revision |
| Encoder/product position at trigger | Not present | Optional verified position/counter with unit, scaling and rollover metadata |
| Image reference | `image_path`, optional | Storage/retention/access policy required; no arbitrary local path exposure |
| Sort acknowledgement | `sorted_to`, currently separate in `Inspection` | Must originate from verified sorter/PLC feedback, never from vision classification alone |

A future contract may split inspection and sort acknowledgement into separate domain records. SW-V1A does not change that schema.

The current `simulate_sorting()` helper produces an explicit simulation-only acknowledgement for test/runtime simulation. The `Inspection` returned directly by `SimulatedVision.inspect()` keeps `sorted_to=UNKNOWN`; classification alone is not evidence of physical sorting.

The SW-P1B state contract accepts only raw `sorted_to=UNKNOWN` Inspection objects. Synthetic acknowledgement from `simulate_sorting()` is deliberately outside the process-state transition and remains incompatible with future REAL acknowledgement until a reviewed sorter-feedback contract exists.

Unknown optional metadata uses null: `confidence`, `inspection_time`, `camera_id`, `model_version` and `image_path`. Numeric zero is not a missing-value sentinel: measured `confidence=0.0` or `inspection_time=0.0` is preserved. Empty or whitespace-only identity/path strings are invalid because they falsely look like supplied metadata. The simulator may expose explicit simulator identity, but it does not fabricate a measured inspection duration.

The current contract has no structured Vision error code/detail field. A future REAL adapter needs a reviewed diagnostic contract for `ERROR` and `TIMEOUT`; until then, do not overload `defect_type`, `camera_id`, or another business field with diagnostic prose.

The old standalone `vision/vision_simulator.py` → `vision/vision_trigger.py` → `vision/vision_logger.py` utility is not imported by the Gateway and is not the normalized runtime adapter. It remains an OK/NG-only legacy/manual path, but its generator and batch helper now require existing caller-supplied Product IDs and cannot create replacements. It must not be reused as the REAL adapter or treated as evidence for ERROR/TIMEOUT handling.

## 4. Transient handshake contract

Handshake state is transient control/coordination data, not durable inspection history by itself.

| Handshake item | Purpose | Current mapping | Verification required |
| --- | --- | --- | --- |
| Vision Ready | Adapter/system can accept a new correlated trigger | None | Direction, startup behavior, health prerequisites |
| Vision Busy | Acquisition/processing active | None | Correlation, overlapping trigger policy |
| Vision Done | Terminal response is available | None | Edge/level, hold/ack/reset; does not imply sorting success |
| Vision Error | Handshake/acquisition/processing failure | Partial through terminal `ERROR` only | Transient vs terminal distinction and reset behavior |
| Vision Error Code | Diagnostic detail | None | Code list, unknown code and severity policy |
| Current Product ID | Associates handshake with durable product | Method argument only | Encoding, lifetime and mismatch behavior |
| Trigger Sequence / Cycle ID | Prevents duplicate/mis-associated results | None | Width, rollover, persistence, restart and retry semantics |
| Defect Location | Optional cavity/coordinate for the correlated product | None | Coordinate system, unit, null behavior and VisionPro output mapping |

Conceptual state flow:

```text
READY
  → trigger accepted (Product ID + Cycle ID)
  → BUSY
  → DONE + terminal inspection
     or ERROR + Error Code
  → acknowledgement/reset
  → READY
```

Timeout, duplicate trigger, out-of-order result, adapter restart and PLC restart behavior remain TBD. Never use an uncorrelated `Done` edge as proof that the current product was inspected.

Product ID is already durable in the current software path: accepted trigger sample → `blister.product_events` → Vision method argument → Inspection → `blister.products`. Vision must preserve it and must never generate a replacement. Trigger/Cycle ID remains optional/TBD until a verified machine contract exists; it is not the Product ID, frame sequence, telemetry counter or an assumed PLC register. SW-P1A adds no encoder position, pick window, target bin or sort acknowledgement fields.

## 5. Transient versus durable data

### Transient handshake

- ready/busy/done/error bits or protocol states;
- current cycle/product identity;
- acknowledgement/reset and timeout coordination;
- connection/heartbeat quality.

Transient state may change rapidly and can be lost during restart. It must not be the sole production/audit record.

### Durable inspection

Persist exactly one non-conflicting terminal inspection per durable Product ID, associated with the originating trigger/sample/machine run. Existing persistence already rejects conflicting retry payloads; the future adapter/runner must preserve that behavior.

Durable inspection includes result, defect, timestamps, source and verified metadata. A terminal inspection does not prove the physical product reached its intended bin.

## 6. Classification is not sorting acknowledgement

Keep these facts separate:

1. Vision classification: what the image analysis concluded.
2. Target bin/request: where the PLC should route a defect after interlock checks.
3. Pick request accepted: PLC/motion accepted a correlated request.
4. Pick complete: motion/sequence reached a terminal state.
5. Physical sorting feedback: verified destination/outcome when the machine can observe it.

`Vision Done` means a vision response is ready. It does not mean pick complete, vacuum OK, release complete or product sorted. Real `sorted_to` must come from the reviewed PLC/sorter acknowledgement path. If the machine cannot confirm the physical outcome, keep it `UNKNOWN` rather than echoing the requested class.

## 7. Encoder-based product tracking concept

```text
Photoelectric trigger
  → Product ID
  → trigger timestamp
  → conveyor encoder position
  → vision classification
  → encoder-based tracking
  → pick window
  → XYZ flying pick
  → fixed defect bin
```

- OK products pass through.
- MISSING defects target Bin 1.
- BROKEN defects target Bin 2.
- WRONG_MODEL defects target Bin 3.
- Tracking must use verified encoder position and product identity, not a delay timer.
- Queue/order, encoder rollover, acceleration/slip, restart recovery, missed pick and multiple products in flight must be designed and tested.
- No pick-station sensor is assumed. Adding one remains a commissioning decision based on measured tracking reliability and failure modes.

## 8. Source, availability and failure rules

- Simulator output is always `SIMULATION`.
- `BLISTER_VISION_SOURCE` is independent from `BLISTER_PLC_SOURCE`; neither setting silently changes the other.
- A real adapter may emit `REAL` only after validated communication and mapping.
- Hardware absent/disconnected must not produce fake `REAL` records.
- Missing confidence/location/image/position remains null or NOT_AVAILABLE according to the future reviewed model.
- Do not turn unavailable values into zero, false, NORMAL or READY.
- `ERROR`/`TIMEOUT` remain visible terminal results; do not synthesize a defect class or successful sort.
- Adapter errors must be bounded and must not bypass PLC safety/interlocks.

## 9. Implementation gates

Before implementing the real adapter:

1. confirm camera model, interface, trigger wiring and VisionPro runtime/license;
2. review the VisionPro job/toolblock and exact output labels;
3. define Product ID/Cycle ID transport and maximum in-flight products;
4. define handshake edge/level, acknowledgement, timeout, retry and reset;
5. define encoder position source, unit, scaling and rollover;
6. define timestamp/clock ownership and inspection-time unit;
7. define camera/job identity and image retention/security;
8. confirm PLC target-bin and sorter feedback semantics;
9. add focused normalized-contract tests before hardware E2E;
10. retain SimulatedVision for comparison and offline regression.

SW-V1B added source selection and an unsupported-REAL guard. SW-V1C makes unavailable Vision metadata explicit, preserves measured zero, and finalizes the separation between OK/NG classification, ERROR/TIMEOUT failure outcomes and sorting acknowledgement. JSONB already supports nullable metadata, so no schema migration is needed. No REAL adapter implementation is authorized by this document.
