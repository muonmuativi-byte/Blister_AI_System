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


Hardware:


PLC:

Mitsubishi Q03UDV


Motion:


QD75D2N

QD75MH4


Servo:

Mitsubishi HC-MFS13



Software:

GX Works2



PLC Responsibilities:


- Conveyor control

- Servo positioning

- Sorting mechanism

- Sensor processing

- Machine sequence control

- Alarm handling



Important rule:


PLC remains responsible for:

REAL-TIME CONTROL



AI Agent must NOT directly control safety critical PLC operations.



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

- Detect wrong position

- Detect blister defects

- Classify OK / NG products

- Calculate confidence



Output example:


{
 
product_id:"BL001",

result:"NG",

defect_type:"Missing tablet",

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


Completed:


[x] Database architecture

[x] Backend API

[x] Gateway simulation



Developing:


Vision Analytics



Future:


[ ] Real PLC communication

[ ] VisionPro integration

[ ] Dashboard

[ ] AI Agent

[ ] Deployment

