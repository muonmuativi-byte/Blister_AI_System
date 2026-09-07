# Blister AI System

# PLC Device Map Documentation


## 1. PLC Information


Manufacturer:

Mitsubishi


PLC:

Q03UDV


Motion Module:

QD75D2N

QD75MH4


Servo:

HC-MFS13


Programming Software:

GX Works2



---

# 2. Communication


Protocol:

Mitsubishi Ethernet Communication


Connection:

PLC Ethernet

        |

        |

Industrial PC

        |

        |

Python Gateway



PLC IP:

192.168.3.39



---

# 3. Data Exchange Principle


PLC is responsible for:


- Real-time control

- Motion control

- Safety logic

- Machine sequence



Python Gateway is responsible for:


- Reading PLC data

- Sending data to database

- Providing data for AI system



AI Agent DOES NOT directly control PLC.



---

# 4. Device Mapping Table



## Machine Status



| Address | Type | Name | Description |
|---------|------|------|-------------|
| M100 | Bit | Machine_Run | Machine running |
| M101 | Bit | Machine_Stop | Machine stopped |
| M102 | Bit | Emergency | Emergency status |
| M103 | Bit | Servo_Ready | Servo ready |



---

# 5. Servo Information



| Address | Type | Name | Description |
|---------|------|------|-------------|
| D100 | Word | Position_X | Servo current position |
| D110 | Word | Speed | Servo speed |
| D120 | Word | Position_Command | Target position |



---

# 6. Production Counter



| Address | Type | Name | Description |
|---------|------|------|-------------|
| D200 | Word | Total_Count | Total inspected products |
| D202 | Word | OK_Count | Good products |
| D204 | Word | NG_Count | Rejected products |



---

# 7. Alarm Information



| Address | Type | Name | Description |
|---------|------|------|-------------|
| M200 | Bit | Servo_Alarm | Servo fault |
| M201 | Bit | Sensor_Error | Sensor problem |
| M202 | Bit | Vision_Error | Vision system fault |



---

# 8. Vision Communication



Vision System:

VisionPro / YOLO



Communication:


Vision PC

        |

        |

Python Interface

        |

        |

Database



Vision Result:


| Data | Description |
|-|-|
| Product_ID | Product identifier |
| Result | OK / NG |
| Defect_Type | Error category |
| Confidence | Detection confidence |



---

# 9. Python Gateway Mapping Example



PLC:


D100

        |

        |

Python


```python

position = plc.read("D100")
