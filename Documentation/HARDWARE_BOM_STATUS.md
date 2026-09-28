# Hardware BOM Status — H0-HW

**Updated:** 2026-09-28 (Asia/Saigon)
**Status:** PRE-COMMISSIONING INVENTORY / PHYSICAL WIRING NOT VERIFIED

Vocabulary:

- Availability: `AVAILABLE`, `MISSING`, `TBD`.
- Verification: `VERIFIED`, `UNVERIFIED`.
- Commissioning status in this phase: `NOT VERIFIED`.

`AVAILABLE` records user-confirmed possession/availability. It does not prove nameplate, condition, compatibility conditions, completeness or safe installation. Quantity is `TBD` unless the supplied topology identifies one specific unit.

| Subsystem | Device | Exact Model | Available | Quantity | Required Cable/Connector | Cable Available | Manual Verified | Physical Verified | Commissioning Status | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PLC rack | Main base | Mitsubishi Q33B | AVAILABLE | 1 | Rack/module connectors inherent to base; external requirements TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Slot order and physical condition TBD. |
| PLC power | Rack power supply | Mitsubishi Q61P | AVAILABLE | 1 | AC branch/PE wiring and approved terminations TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | Manual gives 100–240 VAC input and rack 5 VDC/6 A; final protection/wiring TBD. |
| PLC control | CPU with built-in Ethernet | Mitsubishi Q04UDEHCPU | AVAILABLE | 1 | Ethernet cable and engineering connection TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | Firmware, project backup and network settings TBD. |
| Motion control | Simple Motion module | Mitsubishi QD77MS4 | AVAILABLE | 1 | SSCNET III/H cable set; exact part/order TBD | AVAILABLE | VERIFIED | UNVERIFIED | NOT VERIFIED | Four axes; station order and parameters TBD. |
| Digital input | Input module | Mitsubishi QX42 | AVAILABLE | 1 | Exact module connector/terminal breakout TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | Common, polarity and point map TBD. |
| Digital output | Output module | Mitsubishi QY42P | AVAILABLE | 1 | Exact module connector/terminal breakout TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | Common, polarity, load/interface and protection TBD; no output write approved. |
| XYZ servo | Three-axis servo amplifier | Mitsubishi MR-J4W3-444B | AVAILABLE | 1 | AC/PE, motor power, encoder and SSCNET cables TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | Installed software revision TBD; X requires D0 or later. Parameters and channel assignments TBD. |
| Conveyor servo | Single-axis servo amplifier | Mitsubishi MR-J4-10B | AVAILABLE | 1 | AC/PE, motor power, encoder and SSCNET cables TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | Exact supply branch and parameters TBD. |
| X axis | Servo motor | Mitsubishi HF-KP23 | AVAILABLE | 1 | Exact motor power/encoder cable set TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | Official transition handbook supports MR-J4W3-444B with amplifier software D0 or later; actual revision not verified. |
| Y axis | Servo motor | Mitsubishi HG-KR13 | AVAILABLE | 1 | Exact motor power/encoder cable set TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | User-confirmed assignment; physical nameplate/cable/parameters not verified. |
| Z axis | Servo motor with brake | Mitsubishi HG-KR13B | AVAILABLE | 1 | Motor power, encoder and brake cable/control; exact parts TBD | AVAILABLE | VERIFIED | UNVERIFIED | NOT VERIFIED | Motor and brake cable available; brake cable identity/control, ballscrew pitch and travel TBD. |
| Conveyor | Servo motor | Mitsubishi HG-KR13 | AVAILABLE | 1 | Motor power/encoder cable set TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | User-confirmed. Pulley diameter and gear ratio TBD; gearbox likely present but unverified. No encoder-to-mm scaling. |
| Industrial Ethernet | Unmanaged switch | Advantech EKI-2728; suffix/revision TBD | AVAILABLE | 1 | DC power connector and Ethernet cables TBD | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | 12–48 VDC; no PoE in reviewed product information. |
| Control power | 24 VDC PSU | Exact manufacturer/model TBD | AVAILABLE | 1 | AC input, PE if required, DC distribution and branch protection TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | User-confirmed 24 VDC, rated 5 A. Adequacy/load/derating not verified. |
| Auxiliary power | External 5 VDC PSU | Exact manufacturer/model/rating TBD | AVAILABLE | 1 | Final connection TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Final requirement TBD/possibly not required. Q61P rack 5 V is not a general auxiliary source. |
| Incoming power | Isolation/protection assembly | Main isolator, contactor and protection exact devices/ratings TBD | TBD | TBD | Enclosure/rail/terminals/conductors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Requires load schedule and qualified electrical design. |
| Safety | E-stop/safety/STO system | Architecture and exact devices TBD | TBD | TBD | Safety-rated wiring/connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Safety relay/controller, STO components and PE terminal arrangement unknown. |
| Vision | Camera | Basler exact model TBD | TBD | TBD | Ethernet, power and trigger cable/connector TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | EKI-2728 has no PoE; camera power path TBD. |
| Vision | Lens | Exact model TBD | TBD | TBD | Mount/accessories TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | FOV/working distance/resolution not frozen. |
| Vision | Light/controller | Exact models TBD | TBD | TBD | Power/control/trigger cables TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Electrical load and trigger behavior TBD. |
| Product sensing | Inspection trigger photoelectric sensor | OPTEX FA FASTUS Z3D-100N | AVAILABLE | 1 | Actual cable/connector and mount to be physically verified | TBD | VERIFIED | UNVERIFIED | NOT VERIFIED | Diffuse-reflective, NPN, 10–30 VDC, response ≤500 µs. No QX42 address/terminal assigned. |
| Vacuum | Valve | Exact model TBD | TBD | TBD | Electrical connector, tubing and fittings TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Voltage, safe state and driver/interface TBD. |
| Vacuum | Vacuum/pressure feedback sensor | Exact model TBD | TBD | TBD | Cable/connector and pneumatic fittings TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Signal type and acceptance threshold TBD. |
| Motion cabling | X motor power cable | Exact Mitsubishi part number TBD | TBD | 1 | Amplifier/motor connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Select only after actual amplifier revision and motor interfaces are verified. |
| Motion cabling | X encoder cable | Exact Mitsubishi part number TBD | TBD | 1 | Amplifier/motor connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Select only after actual amplifier revision and motor interfaces are verified. |
| Motion cabling | Y motor power cable | Exact Mitsubishi part number TBD | TBD | 1 | Amplifier/motor connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | HG-KR13 assignment confirmed; cable identity not verified. |
| Motion cabling | Y encoder cable | Exact Mitsubishi part number TBD | TBD | 1 | Amplifier/motor connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | HG-KR13 assignment confirmed; cable identity not verified. |
| Motion cabling | Z motor power cable | Exact Mitsubishi part number TBD | TBD | 1 | Amplifier/motor connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Length/routing TBD. |
| Motion cabling | Z encoder cable | Exact Mitsubishi part number TBD | TBD | 1 | Amplifier/motor connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Length/routing TBD. |
| Motion cabling | Z brake cable | Exact part number/interface TBD | AVAILABLE | 1 | Motor/brake/control connectors TBD | AVAILABLE | UNVERIFIED | UNVERIFIED | NOT VERIFIED | User confirms cable available; exact identity, supply/control and safe behavior require verification. |
| Motion cabling | Conveyor motor power cable | Exact Mitsubishi part number TBD | TBD | 1 | Amplifier/motor connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Length/routing TBD. |
| Motion cabling | Conveyor encoder cable | Exact Mitsubishi part number TBD | TBD | 1 | Amplifier/motor connectors TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Length/routing and scaling TBD. |
| Motion network | SSCNET III/H optical cable set | Exact part number/length TBD | AVAILABLE | TBD | QD77MS4/amplifier optical interfaces | AVAILABLE | UNVERIFIED | UNVERIFIED | NOT VERIFIED | User confirms cable available; verify exact part, condition, station order and termination. |
| Ethernet cabling | Industrial Ethernet patch cables | Category/connectors/lengths TBD | TBD | TBD | RJ45 or device-specific industrial connector TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | PC/PLC/camera/HMI routes and shielding TBD. |
| PLC I/O cabling | QX42 connector/breakout | Exact part number TBD | TBD | TBD | Module connector and terminal assembly TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Must match exact module and Z3D-100N wiring; no X address assigned. |
| PLC I/O cabling | QY42P connector/breakout | Exact part number TBD | TBD | TBD | Module connector and terminal assembly TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Must match exact module/field wiring/load. |
| Cabinet | Enclosure, DIN rail, wireway, ground bar and terminals | Exact models/sizes TBD | TBD | TBD | Mounting/termination accessories TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Cabinet thermal, segregation, main PE terminal and service clearances TBD. |
| Optional interface | HMI | Exact model/need TBD | TBD | TBD | Ethernet and power TBD | TBD | UNVERIFIED | UNVERIFIED | NOT VERIFIED | Optional network node only; not selected. |

## Release blockers

1. Read and record the actual MR-J4W3-444B software revision; X requires D0 or later.
2. Physically verify X/Y/Z/conveyor motor nameplates and amplifier channel assignment.
3. Complete the AC and 24 V load schedule before selecting protection, conductors or confirming the 5 A PSU is adequate.
4. Decide whether the available external 5 V PSU is required; do not add it without a verified load.
5. Select and verify every motor/encoder/brake/SSCNET cable using exact model and length requirements.
6. Freeze safety/E-stop/STO, main isolator/contactor and PE architecture through qualified review.
7. Verify QX42/QY42P module suffixes, polarity/common, connectors and each field load. Do not assign a PLC address to Z3D-100N yet.
8. Identify camera, light and vacuum hardware and their power/interface requirements.
9. Measure/verify ballscrew pitch, travel, pulley diameter, gearbox presence and ratio before any scaling calculation.

No BOM line is released for installation solely because it is marked `AVAILABLE` or `VERIFIED`.