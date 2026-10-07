# Blister AI System
# System Architecture Documentation


# 1. System Overview


Project:

Design and control of a high-speed blister pack sorting system using machine vision.


The system combines:


- Industrial Automation
- PLC Motion Control
- Machine Vision
- Industrial Database
- Web Dashboard
- AI Agent


The objective is to create an intelligent blister sorting system capable of:

- Inspecting blister products
- Sorting OK/NG products
- Monitoring machine status
- Recording production data
- Supporting operator decision making using AI



---

# 2. High Level Architecture


Final system architecture:


                 Operator

                    |
                    |

              Web Dashboard

                    |

                    |

              AI Assistant

                    |

                    |

              Backend API

                    |

        ----------------------------

        |            |             |

        PLC       Vision       Database

        |            |             |

        |            |             |

 Mitsubishi     VisionPro     PostgreSQL

 PLC            Camera



                    |

                    |

              Industrial Machine


                    |

                    |

          Conveyor + Servo System



---

# 3. Automation Layer

## PLC System

Current hardware authority is checkpoint **HW-R02 (2026-10-05)**:

- Base: Mitsubishi Q33B.
- Rack order: Q61P → Q04UDEHCPU → QY42P → QX42 → QD75MH4.
- Motion module: **QD75MH4 FINAL for HW-R02**.
- XYZ amplifier: MR-J4W3-444B; conveyor amplifier: MR-J4-10B.
- Axes: X=HF-KP23, Y=HG-KRO53B, Z=HG-KR13B, conveyor=HG-KR13.

The exact Y model string comes from HW-R02 and must not be silently renamed. QD77MS4, Q03UDV, QD75D2N, HC-MFS13 and prior sample mappings are **LEGACY / SUPERSEDED / DO NOT USE FOR CURRENT COMMISSIONING**.

GX Works2 final I/O Assignment, PLC IP/communication settings and every physical X/Y/M/D address remain TBD/UNVERIFIED. Default module ranges are reference-only. The active semantic template is `PLC_DEVICE_MAP.md`.

PLC responsibilities:

- conveyor and servo motion control;
- machine sequence, sensor processing, interlocks and alarm handling;
- realtime safety-related permissives and reviewed actuator commands.

PLC remains the realtime authority. Web SCADA is supervisory, and the AI Agent must not directly control safety-critical PLC operations. No real PLC driver, write allowlist or hardware commissioning is complete.

---

# 4. Machine Vision Layer


Vision system:


Camera

        |

        |

VisionPro / YOLO

        |

        |

Inspection Result



Responsibilities:


- Detect missing tablets

- Detect broken blister/tablet conditions

- Detect a different blister/product model on a single-model line

- Classify canonical OK / MISSING / BROKEN / WRONG_MODEL outcomes

- Report confidence and defect location only when available and verified



Output example:


{
 
product_id:"BL001",

result:"NG",

defect_type:"MISSING",

confidence:0.95

}



---

# 5. Gateway Layer


Purpose:


Bridge between industrial equipment and software system.



Current:


Fake PLC Data

        |

        |

Python Gateway

        |

        |

PostgreSQL



Future:


Mitsubishi PLC

        |

        |

Ethernet MC Protocol

        |

        |

Python Gateway



Gateway responsibilities:


- Read PLC data

- Read Vision data

- Convert industrial data format

- Send data to database



---

# 6. Database Layer


Database:

PostgreSQL



Database stores:


## machine_data


Machine parameters:


- Servo position

- Speed

- Counter

- Alarm



## vision_result


Inspection results:


- Product ID

- OK/NG

- Defect type

- Confidence



## production_data


Production tracking:


- Product history

- Production status



## alarm_history


Machine events:


- Alarm code

- Description

- Severity



---

# 7. Backend Layer


Framework:

FastAPI



Purpose:


Provide communication interface between:

Database

and

User Applications



Current APIs:


GET /

System status



GET /machine-data

Machine monitoring



GET /vision-result

Vision inspection data



GET /alarm-history

Machine alarms



GET /production-summary

Production statistics



---

# 8. Dashboard Layer


Future module.


Purpose:


Provide visual monitoring.


Functions:


- Machine status

- Production count

- OK/NG rate

- Defect statistics

- Alarm display

- Historical charts



---

# 9. AI Agent Layer


Purpose:


Provide intelligent assistance.


AI Agent DOES NOT replace:

- PLC

- Vision system



AI Agent responsibilities:


- Data analysis

- Report generation

- Operator assistant

- Fault diagnosis support



Architecture:


User

 |

 |

LLM

 |

 |

Tool Calling

 |

 |

Backend API

 |

 |

Database



Example:


User:

"Why NG rate increased today?"



AI Agent:


1. Understand question


2. Call tools:


get_production_summary()

get_defect_statistics()

get_recent_alarm()



3. Analyze data


4. Provide explanation



---

# 10. Data Flow


Production process:


Product

 |

 |

Camera

 |

 |

Vision Inspection

 |

 |

OK/NG Result

 |

 |

PLC Sorting

 |

 |

Production Data

 |

 |

Database

 |

 |

AI Analysis



---

# 11. Communication Flow


PLC Communication:


Mitsubishi PLC

        |

        |

Ethernet

        |

        |

Python Gateway

        |

        |

Database



Vision Communication:


VisionPro

        |

        |

Python Interface

        |

        |

Database



AI Communication:


AI Agent

        |

        |

FastAPI

        |

        |

Database



---

# 12. Design Principles


## Principle 1


Real-time control belongs to PLC.


## Principle 2


AI provides intelligence, not direct machine control.


## Principle 3


Data is the foundation of AI.


## Principle 4


Simulation modules can be replaced by real hardware modules.



---

# 13. Current Development Status

Completed software foundation:

- PostgreSQL/domain/backend/Web SCADA/Auth/Event/Alarm/History/reporting/email foundation.
- PLCInterface and VisionInterface simulation boundaries.
- unavailable/UNKNOWN telemetry semantics and PLC adapter health.
- independent PLC/Vision SIMULATION/REAL source selection with unsupported REAL fail-fast.
- canonical Inspection semantics, Product ID ownership, ProductTracking and RoutingIntent.
- simulation tracking MVP at commit `b90d9c4`.

Current physical integration status:

- HW-R02 documentation reconciled; QD75MH4 is current motion authority.
- Mitsubishi PLC, QD75MH4, servo system, VisionPro/camera and vacuum hardware are **NOT INTEGRATED / NOT COMMISSIONED**.
- Physical addresses, PLC network/protocol, per-axis telemetry, vacuum/safety feedback, Vision handshake, encoder correlation and real sort acknowledgement remain future verified work.

No simulation parameter is evidence of real machine performance or safety.
