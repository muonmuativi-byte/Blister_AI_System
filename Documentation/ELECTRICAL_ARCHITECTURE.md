# Electrical Architecture — H0-HW Design Freeze

**Updated:** 2026-09-28 (Asia/Saigon)
**Status:** DESIGN / PRE-COMMISSIONING ONLY
**Safety state:** NOT WIRED / NOT VERIFIED / NOT ENERGIZED / NOT SAFE TO RUN

This document freezes the current logical electrical and motion architecture. It is not a terminal-level schematic, wiring release, protection schedule or permission to energize hardware. A qualified electrical/automation engineer must verify the physical equipment, nameplates, manuals, local electrical rules, risk assessment and final drawings before any wiring or power-on activity.

## 1. Verified source register

“Verified” means the official source was located and reviewed for the stated fact. It does not mean the physical unit, wiring or software revision has been inspected.

| Equipment | Official source | Manual-backed fact used in this phase |
| --- | --- | --- |
| Q61P | Mitsubishi QCPU User's Manual (Hardware Design, Maintenance and Inspection), SH-080483ENG | Q61P is specified for 100–240 VAC input and supplies 5 VDC to the PLC rack, rated 6 A in the reviewed manual. |
| Q04UDEHCPU | Mitsubishi QnUCPU User's Manual (Built-in Ethernet Port Communication), SH-080811ENG | Q04UDEHCPU belongs to the QnUCPU group with a built-in Ethernet port. Network settings remain TBD. |
| QX42 / QY42P | Mitsubishi I/O Module Type Building Block User's Manual, SH-080042ENG | The module families are covered. Common, polarity, connector and field wiring remain TBD until the physical units and applicable edition are checked. |
| QD77MS4 | Mitsubishi MELSEC-Q Simple Motion Module User's Manual, IB-0300185 | QD77MS4 is a four-axis Simple Motion module using an SSCNET III/H system. |
| QD77MS4 amplifier support | Mitsubishi Servo System Controllers catalog, L(NA)03062ENG | The reviewed compatibility information lists MR-J4-B, MR-J4W2-B, MR-J4W3-B and MR-J4-B-RJ families for QD77MS4. |
| MR-J4W3-444B | Mitsubishi MR-J4W2-_B/MR-J4W3-_B Servo Amplifier Instruction Manual, SH-030105 | The reviewed rating information permits 200–240 VAC single-phase or three-phase main-circuit supply and 200–240 VAC single-phase control supply for this model. Final branch design remains TBD. |
| MR-J4-10B | Mitsubishi MR-J4-_B(-RJ) Servo Amplifier Instruction Manual, SH-030106 | The reviewed rating information permits 200–240 VAC single-phase or three-phase main-circuit supply and 200–240 VAC single-phase control supply for this model. Final branch design remains TBD. |
| HF-KP23 with MR-J4W3-444B | Mitsubishi Transition from MELSERVO-J3 Series to J4 Series Handbook, L(NA)03127ENG | The combination table lists HF-KP23 with MR-J4W3-444B and requires servo-amplifier software version D0 or later. The installed amplifier revision is still TBD/not physically verified. |
| HG-KR13(B) motor combinations | Mitsubishi MELSERVO-J4 catalog, L(NA)03058ENG, and MR-J4 instruction/safety manuals | HG-KR13 and HG-KR13B appear in reviewed MR-J4 combination information. Physical assignment, cables and parameters remain unverified. |
| EKI-2728 | Advantech EKI-2728 official product page and EKI-2728 User Manual | Eight-port unmanaged Gigabit Ethernet switch; 12–48 VDC input; reviewed product page identifies no PoE support. Exact suffix/revision/nameplate remains to be physically verified. |
| Z3D-100N | OPTEX FA FASTUS Z3 Series official product/download pages | Z3D-100N is the NPN diffuse-reflective model. User-confirmed supply is 10–30 VDC and response time is at most 500 microseconds; exact connection type must be checked on the actual unit/cable before wiring. |

Official references:

- https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080483eng/sh080483engbb.pdf
- https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080811eng/sh080811engy.pdf
- https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080042/sh080042ag.pdf
- https://dl.mitsubishielectric.com/dl/fa/document/manual/ssc/ib0300185/ib0300185k.pdf
- https://dl.mitsubishielectric.com/dl/fa/document/catalog/ssc/l03062/l03062e.pdf
- https://dl.mitsubishielectric.com/dl/fa/document/manual/servo/sh030105/sh030105n.pdf
- https://dl.mitsubishielectric.com/dl/fa/document/manual/servo/sh030106/sh030106t.pdf
- https://dl.mitsubishielectric.com/dl/fa/document/catalog/servo/l03127/l03127enge.pdf
- https://dl.mitsubishielectric.com/dl/fa/document/catalog/servo/l03058/l03058engj.pdf
- https://www.advantech.com/en-us/products/05b4ad62-1b78-4622-94ef-5acfea07cd5c/eki-2728/mod_c052e9ea-a427-4380-9fe0-9ceeed3126cb
- https://advdownload.advantech.com/productfile/Downloadfile1/1-2GLV5O/EKI-2728_Manual_Ed1.pdf
- https://www.optex-fa.com/global/products/photoelectric-sensors/built-in-amplifier-photoelectric-sensors/z3/
- https://www.optex-fa.com/download/products/z3/

## 2. Logical power architecture

```text
Laboratory single-phase 220 VAC supply
  |
  +-- Upstream isolation and protection (exact devices/ratings TBD)
  |
  +-- Protective bonding / PE system (detailed design TBD)
  |
  +-- Separately protected branch: PLC rack / Q61P
  |
  +-- Separately protected branch: available 24 VDC / 5 A control PSU (exact model TBD)
  |
  +-- Separately protected branch: MR-J4W3-444B
  |
  +-- Separately protected branch: MR-J4-10B
  |
  +-- Future auxiliary branches (camera/light/vacuum/other loads TBD)
```

The laboratory 220 VAC supply is within the nominal single-phase input range described by the reviewed Q61P and servo-amplifier manuals. This does not establish source capacity, selectivity, breaker/fuse/contactor ratings, conductor size, inrush allowance, cabinet thermal design or permission to energize multiple branches. These require a load schedule, physical nameplate check and reviewed electrical design.

### 2.1 Protective earth and bonding

- Provide one reviewed protective bonding system for the enclosure, exposed conductive parts and equipment that requires PE.
- Keep protective bonding distinct from signal reference and shield-drain decisions.
- Exact conductor size, terminal arrangement, bonding topology, shield termination and verification limits are TBD.
- The main isolator, main contactor and PE terminal arrangement remain TBD/not verified.
- No equipment may be energized before protective continuity and the approved test method are documented and accepted.

### 2.2 AC power

- Route incoming AC through reviewed isolation and protection before distributing separate equipment branches.
- Keep AC power wiring segregated from low-voltage control, encoder, SSCNET, Ethernet and camera signals according to applicable manuals and cabinet standards.
- Exact terminals, branch ratings, conductor sizes, contactors, filters, surge devices and disconnect architecture are TBD.

### 2.3 24 VDC control power

- One 24 VDC, rated 5 A PSU is **AVAILABLE / USER CONFIRMED**. Manufacturer and exact model remain TBD.
- Rated 5 A availability does not prove adequacy. A complete load list, derating/inrush allowance, reserve and branch-protection design are still required.
- Expected verified loads may include control I/O and potentially the EKI-2728, Z3D-100N sensor, camera trigger interface, valves or other auxiliaries.
- The EKI-2728 manual permits 12–48 VDC, but connection to this branch still requires physical suffix/nameplate verification and load allocation.
- The EKI-2728 is not a PoE switch in the reviewed product information. Camera power must be designed separately after the exact camera model is confirmed.

### 2.4 Available external 5 VDC PSU

- A 5 VDC PSU is **AVAILABLE / USER CONFIRMED**; exact model/rating is TBD.
- Its requirement in the final architecture is **TBD / POSSIBLY NOT REQUIRED**.
- Q61P supplies 5 VDC internally to the PLC rack. That rack supply must not be treated as a general-purpose auxiliary source.
- Do not include, procure or wire the external 5 V PSU in the final design until a specific verified external 5 V load is identified.

## 3. Signal and cable domains

The final cabinet/wiring design must keep these domains identifiable and separated. Exact separation distances, shielding and termination rules must come from the applicable manuals and cabinet standard.

1. Protective earth and equipment bonding.
2. Incoming and branch AC power.
3. 24 VDC control power and returns.
4. QX42 digital inputs and their verified field commons.
5. QY42P digital outputs and their verified field commons.
6. Servo-amplifier power and motor power cables.
7. Motor encoder and Z-axis brake cables/control.
8. SSCNET III/H optical network.
9. Ethernet for PC, PLC CPU, camera and optional HMI.
10. Camera/product trigger, result and lighting control interfaces.
11. Safety/E-stop/STO circuits.

Do not infer QX42/QY42P polarity, common arrangement, connector pinout or load compatibility from module names. These remain TBD until the exact module labels, connectors/breakout hardware and manual edition are checked.

## 4. Motion topology and compatibility freeze

```text
Q04UDEHCPU + QD77MS4
          |
          +-- SSCNET III/H (cable available; exact part/order TBD)
                 |
                 +-- MR-J4W3-444B
                 |      +-- X: HF-KP23 — manual supported with amplifier software D0 or later
                 |      +-- Y: HG-KR13 — user-confirmed assignment
                 |      +-- Z: HG-KR13B — user-confirmed available motor; brake cable available
                 |
                 +-- MR-J4-10B
                        +-- Conveyor: HG-KR13 — user-confirmed assignment
```

- HF-KP23/MR-J4W3-444B manual compatibility is **SUPPORTED**, conditional on amplifier software revision **D0 OR LATER**.
- The actual physical MR-J4W3-444B software revision is **TBD / NOT VERIFIED**. The X axis is not released for commissioning until this is checked.
- Axis Y is now recorded as HG-KR13 based on user confirmation. Physical nameplate/cable/commissioning evidence remains unverified.
- Z motor HG-KR13B and one brake cable are available. Exact brake cable part number, brake supply/control, ballscrew pitch and travel remain TBD.
- The SSCNET III/H cable is available; exact part number, length, condition, station order and termination remain TBD until physical verification.
- Motor power/encoder cable part numbers and connector condition remain TBD unless individually recorded in the BOM.
- Amplifier parameters, firmware/configuration, regenerative requirements, electronic gearing, direction and scaling remain TBD.
- Conveyor pulley diameter and gear ratio remain TBD. A gearbox is likely present but is not verified; do not calculate encoder-to-mm scaling yet.

## 5. User-confirmed machine motion concept

```text
Primary product travel: conveyor direction
X axis: parallel to conveyor; future velocity-matching/flying-pick axis
Y axis: cross-conveyor movement toward fixed bins
Z axis: vertical vacuum pickup axis

OK          -> continues on conveyor untouched
MISSING     -> BIN 1
BROKEN      -> BIN 2
WRONG_MODEL -> BIN 3
```

This is a design concept. Mechanical geometry, travel, ballscrew pitch, gearing, speed, acceleration, tracking accuracy, reach and safe motion have not been physically or commissioning verified. Do not derive servo parameters or encoder scaling from this concept.

## 6. Ethernet architecture freeze

```text
Engineering / SCADA PC ─┐
Q04UDEHCPU ──────────────┼── Advantech EKI-2728 unmanaged Ethernet switch
Basler camera (model TBD)┤
Optional HMI (TBD) ──────┘
```

- All IP addresses, subnet, engineering-port policy, camera model, bandwidth and connector/cable details are TBD.
- The EKI-2728 Ethernet network is separate from SSCNET III/H. SSCNET is not Ethernet and must not be connected to the EKI-2728.
- Web SCADA remains connected to normalized backend APIs. It must not read/write Mitsubishi device addresses directly.
- Camera trigger/result timing and any discrete/industrial interface remain governed by `VISION_HARDWARE_CONTRACT.md`; Ethernet connectivity alone does not prove deterministic trigger behavior.

## 7. Product trigger sensor

- Selected/available model: **OPTEX FA FASTUS Z3D-100N**.
- Type: diffuse-reflective photoelectric sensor.
- Output: NPN.
- Supply: 10–30 VDC.
- Response time: at most 500 microseconds.
- Intended function: inspection-station product trigger.
- Exact cable/connector type and the actual unit must be checked before wiring.
- Physical wiring is not verified. No QX42 address, terminal, common or polarity assignment is approved in this phase.

## 8. Safety and STO boundary

- Exact E-stop architecture, safety relay/controller, main contactor, STO wiring/components, main isolator and PE terminal arrangement are all TBD/not verified.
- Emergency stop, safety functions, permissives, motion interlocks and STO require a separate reviewed safety design based on risk assessment and the exact amplifier/manual revisions.
- No STO terminal assignment, jumper, bypass or reset circuit is approved by this document.
- PLC/Web SCADA/AI must not replace required hardwired or safety-rated functions.
- These safety gaps block complete machine energization.

## 9. Blocking questions and evidence required

| Topic | Current state | Required evidence before release |
| --- | --- | --- |
| HF-KP23 with MR-J4W3-444B | Manual supported with D0-or-later condition; physical revision not verified | Read and record actual amplifier software revision; confirm D0 or later before commissioning X. |
| Y motor HG-KR13 | User-confirmed assignment; physical evidence unverified | Physical nameplate, cable set, amplifier channel and reviewed parameter plan. |
| Z axis | HG-KR13B and brake cable available | Exact cable identity, brake design, ballscrew pitch, travel, mechanics and commissioning evidence. |
| Conveyor | HG-KR13 user-confirmed; gearbox likely/unverified | Pulley diameter, gearbox presence, gear ratio, encoder/mechanical scaling and load evidence. |
| Incoming supply/protection | TBD | Source capacity, load schedule, isolation, main contactor/protection study and approved design. |
| Safety/E-stop/STO/PE | TBD / NOT VERIFIED | Risk assessment, exact components, safety architecture, PE arrangement and reviewed wiring. |
| Q61P/rack assembly | Logical placement only | Physical slot order, rack/module condition, applicable manuals and wiring drawing. |
| 24 VDC PSU | Available, 24 VDC/5 A; exact model TBD | Nameplate/model, load list, derating/inrush, reserve, branch protection and measured output. |
| External 5 VDC PSU | Available; exact model and final need TBD/possibly not required | Identified external 5 V load and reviewed inclusion decision. |
| Digital I/O | Common/polarity/pinout/load TBD | Exact labels, connector/terminal adapter, field-device datasheets and point-to-point drawing. |
| Z3D-100N sensor | Model/function/specification recorded; wiring unverified | Actual cable/connection type, QX42 electrical compatibility and reviewed input assignment without guessed address. |
| Camera/light | Exact models and power/trigger interfaces TBD | Nameplates, manuals, lens/light/controller selection and power/trigger design. |
| Vacuum | Valve/sensor/power/feedback TBD | Datasheets, pneumatic diagram, safe state and feedback definition. |
| Cables/grounding | Some brake/SSCNET availability known; exact parts/installation mostly TBD | Part numbers/lengths, condition, routing, shielding/termination and PE verification plan. |
| Network | IPs and device settings TBD | Approved address plan, backups, ownership and recovery method. |

## 10. Design-freeze decision

H0-HW freezes only the logical architecture and verification gates. It does not freeze terminal wiring, component ratings, servo parameters or physical construction. No wire, terminal, PLC address, protection device, safety connection or motion configuration is released for implementation by this document.

H1 read-only PLC connection remains postponed until the minimum safe PLC-only wiring and commissioning evidence has passed C0–C4 in `COMMISSIONING_CHECKLIST.md` and the user authorizes H1 separately.
