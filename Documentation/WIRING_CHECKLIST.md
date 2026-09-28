# Wiring Checklist — H0-HW

**Updated:** 2026-09-28 (Asia/Saigon)
**Status:** PRE-COMMISSIONING TEMPLATE / NO WIRING RELEASED

Every item starts as `NOT VERIFIED` or `TBD`. Checking an item requires dated physical evidence, the responsible person and the applicable drawing/manual revision. This checklist does not provide terminal numbers, conductor sizes, protection ratings, STO jumpers or permission to energize.

## Gate W0 — documents and safety ownership

- [ ] Exact equipment nameplates photographed and matched to BOM. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Current official manual revision recorded for every powered device. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Qualified person approves electrical drawings and applicable standards. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Risk assessment, LOTO method and emergency response are approved. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Safety/E-stop/STO design is reviewed separately and has no temporary bypass. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] MR-J4W3-444B actual software revision is read and confirmed D0 or later before connecting/commissioning HF-KP23. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] User-confirmed Y assignment HG-KR13 is matched to the physical nameplate and correct cable set. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Main incoming power

- [ ] Laboratory supply voltage/frequency, source capacity and protective-earth availability are measured by an authorized person. **Status: NOT VERIFIED | Value/Evidence: TBD**
## Protection and isolation

- [ ] Main isolation device and lockable safe-disconnect method are selected from the approved design. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Upstream and branch protection are selected from a documented load/protection study. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Branches for Q61P, 24 VDC PSU, MR-J4W3, MR-J4-10B and auxiliaries are identified separately. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Incoming/branch conductors, terminations and enclosure ratings match the approved drawing. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] No exposed energized part is accessible. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Protective earth and bonding

- [ ] Enclosure and all required equipment frames are connected to the approved PE/bonding system. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Ground bar, terminations and conductor identification match the approved drawing. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Protective continuity test method and acceptance criteria are approved. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Protective continuity measurements are recorded before power-on. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Signal reference and shield-drain treatment are not confused with protective earth. **Status: NOT VERIFIED | Value/Evidence: TBD**

## PLC rack and Q61P

- [ ] Q33B, Q61P, Q04UDEHCPU, QD77MS4, QX42 and QY42P physical models and slot order match the frozen drawing. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Q61P nameplate and manual supply range are matched to the approved branch. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Q61P AC/PE wiring is completed only from the reviewed manual and drawing. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Module seating, retaining hardware and connector condition are inspected. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] External loads do not use Q61P rack 5 VDC as a general auxiliary supply. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Available external 5 VDC PSU exact model/rating and final need are decided; it may remain unused if no verified load exists. **Status: NOT VERIFIED | Value/Evidence: TBD**

## 24 VDC control power

- [ ] Complete 24 V load list includes switch, sensors, I/O interfaces, camera/trigger, light/control and vacuum devices as applicable. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Available PSU nameplate confirms 24 VDC/5 A; exact model, load adequacy, derating, inrush and reserve are approved. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] DC branch protection/distribution and return/reference policy are documented. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] EKI-2728 suffix/nameplate and permitted DC input are physically verified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Camera does not rely on PoE from the non-PoE EKI-2728. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Output voltage/polarity is measured before connecting loads. **Status: NOT VERIFIED | Value/Evidence: TBD**

## QX42 digital inputs

- [ ] Exact QX42 suffix, connector and compatible terminal/breakout are identified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Input common, polarity and field supply are confirmed from exact manual/nameplate evidence. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Every input point has signal name, source device, normal state and wire label. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Field-device electrical type and voltage are compatible with the selected input circuit. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Unused points are documented and safely terminated/left unused per design. **Status: NOT VERIFIED | Value/Evidence: TBD**

## QY42P digital outputs

- [ ] Exact QY42P suffix, connector and compatible terminal/breakout are identified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Output common, polarity, load type and current/inrush are confirmed from exact evidence. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Each output has a safe-state definition and PLC interlock owner. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Required interface relay/suppression/protection is selected for each load. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Physical loads remain disconnected for initial logic/voltage checkout. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] No output write/force is authorized by H0-HW. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Emergency stop and safety

- [ ] Risk assessment defines required safety functions and performance targets. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] E-stop devices, safety logic/controller/relay, reset and feedback are selected and reviewed. **Status: NOT VERIFIED | Value/Evidence: TBD**
## STO

- [ ] Exact MR-J4W3/MR-J4 STO circuits are taken from applicable manuals and approved drawings. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] No temporary jumper or software bypass defeats STO/E-stop. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Safety feedback/permissives to standard PLC are monitoring only unless the safety design says otherwise. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Functional safety validation plan and responsible person are assigned. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Servo amplifiers

- [ ] MR-J4W3-444B and MR-J4-10B exact nameplates/options are verified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Main/control power branches, PE and isolation follow approved drawings and exact manuals. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Supply capacity, branch protection, inrush, regenerative/thermal requirements are approved. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Amplifier mounting, clearance, ventilation and contamination controls are verified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Initial parameters and backups are prepared but not downloaded without authorization. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Servo enable remains inhibited through initial power/diagnostic stages. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Motors

- [ ] HF-KP23/MR-J4W3-444B handbook support is recorded and actual amplifier software is verified D0 or later before any X cable/commissioning. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Y motor is recorded as HG-KR13 and matched to physical nameplate/channel before commissioning. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Z HG-KR13B and conveyor HG-KR13 nameplates match the selected amplifier channels. **Status: NOT VERIFIED | Value/Evidence: TBD**
## Encoder cables

- [ ] Exact motor power and encoder cable part numbers/lengths match each motor/amplifier. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Cable connectors, pins, shields and mechanical condition are inspected without improvised adapters. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Motor frames/mechanics are bonded as required by the approved design. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Z ballscrew pitch and travel are measured/recorded; no value is inferred. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Conveyor pulley diameter, gearbox presence and gear ratio are measured/recorded; no encoder-to-mm scaling is inferred. **Status: NOT VERIFIED | Value/Evidence: TBD**
## Z brake

- [ ] Available Z brake cable exact part/condition, brake voltage, control device, suppression, release sequence and safe state are reviewed. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Brake does not rely on unverified PLC/software behavior for personnel safety. **Status: NOT VERIFIED | Value/Evidence: TBD**

## SSCNET III/H

- [ ] Available SSCNET III/H cable exact part number, length and condition are physically verified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] QD77MS4-to-amplifier station order matches the reviewed motion drawing. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Protective caps/connector cleanliness and bend-radius handling follow the manual. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] SSCNET is physically separated from and never connected to Ethernet hardware. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Motion-module and amplifier station/configuration records are backed up. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Ethernet network

- [ ] EKI-2728 exact hardware revision and power connector are verified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] PC, Q04UDEHCPU, Basler camera and optional HMI ports are documented. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] IP/subnet plan is approved; every address remains TBD until then. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Cable type, route, shielding/grounding and strain relief are approved. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Engineering access and configuration-backup ownership are defined. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Product sensor

- [ ] OPTEX FA FASTUS Z3D-100N is verified on the actual unit: diffuse-reflective, NPN, 10–30 VDC and response ≤500 µs. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Inspection-station trigger point, actual cable/connection type, QX42 electrical interface and safe diagnostic method are documented without assigning a guessed X address. **Status: NOT VERIFIED | Value/Evidence: TBD**
## Camera and light

- [ ] Basler camera exact model, power, Ethernet and trigger interface are verified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Lens, working distance, field of view and mechanical mount are approved. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Light/controller exact model, electrical load and trigger method are verified. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Camera/light grounds and signal references follow vendor guidance. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Vision wiring aligns with the cycle-ID/Ready/Busy/Done/Error contract without inventing PLC addresses. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Vacuum system

- [ ] Valve, pump/generator and feedback sensor exact models are recorded. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Electrical load, interface driver and suppression are compatible with the selected output circuit. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Pneumatic safe state on loss of power/air is documented. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Vacuum feedback signal and acceptance/failure thresholds are defined. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Tubing, fittings, pressure rating and mechanical routing are inspected. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Cable separation and routing

- [ ] AC/servo power, 24 V control, motor, encoder/brake, SSCNET, Ethernet and camera signals have separate planned routes. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Required spacing/crossing/shielding rules come from exact manuals and cabinet standard. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Cables have strain relief, bend-radius control and protection from moving/sharp/hot parts. **Status: NOT VERIFIED | Value/Evidence: TBD**
## Labeling

- [ ] Both cable ends and every terminal/connector are uniquely labeled against the drawing. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] Spare and unused conductors are identified and safely terminated. **Status: NOT VERIFIED | Value/Evidence: TBD**
- [ ] As-built changes require drawing/BOM/checklist update before power-on. **Status: NOT VERIFIED | Value/Evidence: TBD**

## Wiring release gate

Wiring and energization remain prohibited until the amplifier software condition, physical motor/cable identity, approved terminal-level schematics, safety design, BOM/cables and applicable checklist stages are verified. H0-HW itself does not satisfy that gate.