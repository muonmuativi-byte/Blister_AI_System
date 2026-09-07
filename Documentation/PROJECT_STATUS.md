# Blister AI System
# Project Development Status


## 1. Project Information

Project name:

Blister AI System


Purpose:

Develop an AI-based industrial monitoring system for blister packaging machine.

Main targets:

- Real-time machine monitoring
- Vision inspection
- Production analytics
- Alarm analysis
- AI assistant for maintenance


---

# 2. Current Architecture


Current system:


PLC Simulation
        |
        |
Python Gateway
        |
        |
PostgreSQL Database
        |
        |
FastAPI Backend
        |
        |
API Service



Future system:


Mitsubishi PLC
        |
        |
Industrial Communication
        |
        |
Python Gateway
        |
        |
PostgreSQL
        |
        |
FastAPI
        |
        |
Dashboard
        |
        |
AI Agent


---

# 3. Completed Modules


## Database

Status:

COMPLETED


Technology:

PostgreSQL running with Docker


Current tables:


machine_data

Purpose:

Store machine parameters.


Fields:

- timestamp
- position_x
- speed
- counter
- alarm



vision_result

Purpose:

Store inspection results.


Fields:

- product_id
- result
- defect_type
- confidence



production_data

Purpose:

Store production information.


Fields:

- product_id
- status



alarm_history

Purpose:

Store machine alarms.



---

## Gateway


Status:

COMPLETED


Current function:


Generate PLC simulation data.

Send data into PostgreSQL.


Future replacement:


Fake PLC

will be replaced by:

Mitsubishi PLC communication.


---

## Backend API


Status:

COMPLETED


Framework:

FastAPI


Current API:


GET /

System status


GET /machine-data

Machine data API


GET /production-summary

Production statistics


---

# 4. Current Development Stage


Completed:

[x] Docker environment

[x] PostgreSQL

[x] Database design

[x] Gateway

[x] Backend API

[x] Production analysis API



Current:

Vision Analytics preparation



---

# 5. Next Development Steps


Phase 1:

Documentation

- Complete system documentation
- PLC mapping
- Backup system



Phase 2:

Vision System

- VisionPro connection
- YOLO model
- Defect detection
- Vision analytics API



Phase 3:

Real PLC Integration

- Mitsubishi communication
- Servo data reading
- Alarm reading



Phase 4:

Dashboard

- Real-time monitoring
- Production charts
- Alarm dashboard



Phase 5:

AI Agent

- Ollama
- Qdrant
- RAG
- Maintenance assistant


---

# 6. Important Notes


This project currently uses simulation data.

The architecture is designed so simulation modules can later be replaced by real industrial devices without rebuilding the whole system.

