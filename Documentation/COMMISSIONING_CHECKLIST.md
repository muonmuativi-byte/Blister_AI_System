# Commissioning Checklist — H0-HW

**Updated:** 2026-09-28 (Asia/Saigon)
**Status:** PLAN ONLY / COMMISSIONING NOT AUTHORIZED

This staged plan prevents software development from being mistaken for permission to energize or move hardware. Every stage starts `NOT VERIFIED`. A qualified person must define the measurement method and acceptance limits from the exact manuals, approved drawings and risk assessment.

## Global entry gate

Commissioning must not begin until all applicable items below are complete:

- [ ] Approved electrical, mechanical, pneumatic and safety drawings. **Status: NOT VERIFIED | Evidence: TBD**
- [ ] Exact hardware/cable BOM and nameplates verified. **Status: NOT VERIFIED | Evidence: TBD**
- [ ] HF-KP23/MR-J4W3-444B manual support is recorded, actual amplifier software is verified D0 or later, and Y HG-KR13 physical identity is confirmed. **Status: NOT VERIFIED | Evidence: TBD**
- [ ] LOTO, risk assessment, exclusion zone and responsible people approved. **Status: NOT VERIFIED | Evidence: TBD**
- [ ] Test instruments, methods and acceptance criteria approved. **Status: NOT VERIFIED | Evidence: TBD**
- [ ] Backups for PLC/motion/amplifier/camera configurations secured when available. **Status: NOT VERIFIED | Evidence: TBD**
- [ ] No temporary safety bypass or unreviewed terminal connection. **Status: NOT VERIFIED | Evidence: TBD**

## Stage plan

| Stage | Goal | Entry criteria | Required evidence / exit criteria | Status |
| --- | --- | --- | --- | --- |
| C0 — Visual and mechanical inspection | Confirm physical identity, mounting, clearances, guards, connectors and obvious damage with power isolated. | Global documents available; equipment isolated. | Photos/nameplates; BOM match; X/Y/Z/conveyor assignments; amplifier revision; available brake/SSCNET cables; ballscrew travel/pitch, pulley/gearbox facts recorded or explicitly TBD; discrepancies closed. | NOT VERIFIED / TBD |
| C1 — Continuity and protective bonding | Verify point-to-point wiring and protective bonding without applying operating power. | C0 passed; approved drawings available. | Signed continuity/PE results using approved limits; no shorts/misroutes; as-built labels match drawing. | NOT VERIFIED / TBD |
| C2 — Power branch verification | Verify incoming/branch isolation, polarity where applicable and unloaded/controlled voltages using an approved method. | C1 passed; protection/load schedule approved; loads isolated as required. | Measurement record for each branch; source/PE/protection matches design; no downstream motion enable. | NOT VERIFIED / TBD |
| C3 — PLC-only power | Energize only the PLC branch under controlled conditions; servo/actuator branches remain isolated. | C2 passed; PLC rack assembly and Q61P wiring verified. | Rack powers without abnormal indication; measured/diagnostic evidence recorded; no PLC output or motion command. | NOT VERIFIED / TBD |
| C4 — PLC diagnostics and project control | Read diagnostics, identify modules/firmware and establish configuration ownership while remaining offline from field action. | C3 passed; engineering workstation and backups controlled. | Module inventory, diagnostics, firmware/project checksum/backup, RUN-mode policy and fault record. No output force. | NOT VERIFIED / TBD |
| C5 — PC↔PLC Ethernet read-only | Establish reviewed network access and prove read-only communication quality. | C0–C4 passed; approved IP plan; H1 separately authorized. | Connection/heartbeat/read evidence; reconnect/stale/disconnect behavior; no write, output, servo or motion. | NOT VERIFIED / TBD |
| C6 — QX42 input checkout | Validate each confirmed input, including Z3D-100N when safely wired, using an approved stimulus. | C5 passed; QX42 common/polarity/point map, actual sensor cable and 10–30 VDC/NPN compatibility verified. | Point-by-point expected/observed states, normal state and disconnect behavior; address assigned only from approved map; no fabricated values. | NOT VERIFIED / TBD |
| C7 — QY42P checkout with safe disconnected loads | Verify logic/interface behavior before connecting hazardous/energy-producing loads. | C6 passed; output electrical design and safe test load/method approved. | Point-by-point voltage/interface evidence with real loads disconnected; safe state/interlocks verified. No force used without a separate controlled procedure. | NOT VERIFIED / TBD |
| C8 — SSCNET topology diagnostics | Verify QD77MS4/amplifier network identity and station order without motion. | Compatibility and cable blockers closed; C4 passed; servo power method approved; mechanical area safe. | Station/topology diagnostics and cable evidence; no servo ON/jog. | NOT VERIFIED / TBD |
| C9 — Individual amplifier diagnostics | Power and inspect one amplifier/axis at a time without commanded motion. | C8 passed; exact motor/cable/parameter combination approved; STO/safety validated for this step. | Nameplate/parameter/diagnostic record; encoder identification; no incompatible motor or unexplained alarm. | NOT VERIFIED / TBD |
| C10 — Axis-by-axis low-risk motion | Prove direction, limits, feedback and stop behavior at controlled low energy for one axis at a time. | C9 passed; guards/exclusion zone; travel limits and mechanical release approved; separate motion authorization. | Low-speed/short-travel results, direction/scaling/limit/stop evidence; anomalies closed before next axis. | NOT VERIFIED / TBD |
| C11 — Conveyor checkout | Prove conveyor direction, feedback, speed command/measurement and safe stop at controlled low speed. | Conveyor C9/C10 evidence, product path clear, guarding/safety ready. | Low-speed run/stop/recovery and encoder/scaling record; no production/full-speed run. | NOT VERIFIED / TBD |
| C12 — Z brake and vacuum checkout | Validate brake sequencing, holding behavior and vacuum actuation/feedback in a controlled setup. | Z compatibility/cables/safety approved; controlled load and recovery plan. | Brake release/apply and vacuum safe-state/feedback evidence; no suspended-risk condition. | NOT VERIFIED / TBD |
| C13 — Integrated motion at controlled low risk | Coordinate axes/conveyor with verified interlocks at low speed and no production load unless approved. | C10–C12 passed; coordinated-motion plan and stop criteria approved. | Sequence, interlock, fault/recovery and tracking evidence; no full-speed operation. | NOT VERIFIED / TBD |
| C14 — Vision integration | Validate camera/light/trigger and normalized inspection contract with cycle correlation. | Vision hardware/wiring verified; safe product handling; C13 stable if motion is used. | Ready/Busy/Done/Error, Product/Cycle ID, result timing, missing/error/timeout and recovery evidence; source `REAL` only after adapter validation. | NOT VERIFIED / TBD |
| C15 — Continuous tracking validation | Validate encoder-based trigger-to-inspection-to-sort tracking over controlled repeated cycles. | C14 passed; all safety and motion gates accepted; test rate approved. | No duplicate/lost association beyond accepted limits, sorting feedback independent of classification, restart/fault recovery evidence. Speed increases only through separate staged authorization. | NOT VERIFIED / TBD |

## Stage execution rules

1. Complete stages in order unless an approved commissioning plan explicitly justifies a safe alternative.
2. A failure or unexplained result returns the system to an isolated state and blocks dependent stages.
3. Record the exact drawing/manual/parameter revision and evidence for every pass.
4. Never infer a pass from an absence of visible alarm.
5. Never treat Web SCADA data as a safety proof.
6. PLC/safety circuitry retains realtime/interlock/safety authority; AI remains advisory.
7. `SIMULATION`, `REAL` and `UNKNOWN` sources must remain explicit throughout tests.
8. Do not perform full-speed operation in H0-HW or automatically after C15. Speed increase requires a separate reviewed plan and authorization.

## H1 software gate

H1 — read-only PLC connection remains postponed. It may be proposed only after:

- C0, C1, C2, C3 and C4 have documented PASS evidence for the minimum safe PLC-only installation;
- the network plan and read-only device list are reviewed;
- `PLC_DEVICE_MAP.md` contains evidence-backed read mappings rather than legacy examples;
- no PLC write, servo enable or motion is needed for the H1 test;
- the user explicitly authorizes H1.

Passing this H1 gate would authorize only read-only adapter work within the reviewed scope. It would not authorize C6–C15, PLC writes, servo ON or motion.

## Sign-off template

| Stage | Result | Date/time | Responsible person | Evidence reference | Open deviations |
| --- | --- | --- | --- | --- | --- |
| C0–C15 | NOT VERIFIED | TBD | TBD | TBD | TBD |