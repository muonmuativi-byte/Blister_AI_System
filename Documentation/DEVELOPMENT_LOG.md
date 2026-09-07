# Blister AI System
# Development Log


## Project

Design and control of a high-speed blister pack sorting system using machine vision.



---

# Development History



# Stage 1 - Project Initialization


Date:

2026-08


Objective:


Create software foundation for intelligent blister sorting system.



Completed:


- Defined system architecture

- Defined hardware/software relationship

- Planned AI Agent integration



Technology selected:


Programming:

Python


Backend:

FastAPI


Database:

PostgreSQL


Container:

Docker


AI:

Ollama



---

# Stage 2 - Development Environment Setup


Completed:


Python environment:


Python 3.14


Development tools:


- VS Code

- PyCharm



Created virtual environment:


venv



Installed packages:


- pymcprotocol

- fastapi

- uvicorn

- pandas



Problems solved:


PowerShell execution policy blocked virtual environment activation.


Solution:


Enable script execution and activate venv.



---

# Stage 3 - Docker Infrastructure


Completed:


Installed:


Docker


Created containers:


PostgreSQL

Qdrant

n8n



Purpose:


PostgreSQL:

Industrial data storage



Qdrant:

Future AI memory/vector database



n8n:

Future automation workflow



---

# Stage 4 - Database Design


Created database:


blister_ai



Created tables:


## machine_data


Purpose:


Store machine parameters.


Data:


- timestamp

- position_x

- speed

- counter

- alarm



---


## vision_result


Purpose:


Store machine vision inspection results.



Data:


- timestamp

- product_id

- result

- defect_type

- confidence



---


## production_data


Purpose:


Store production history.



Data:


- timestamp

- product_id

- status



---


## alarm_history


Purpose:


Store machine events.



Data:


- timestamp

- alarm_code

- description

- severity



---

# Stage 5 - Gateway Development


Objective:


Create communication layer between industrial equipment and software.



Current:


Fake PLC data generator



Generated data:


- Servo position

- Speed

- Counter

- Alarm



Stored into:


PostgreSQL machine_data



Future:


Replace fake data with Mitsubishi PLC communication.



---

# Stage 6 - Backend Development


Framework:


FastAPI



Created APIs:


## GET /


System status



## GET /machine-data


Machine monitoring



## GET /vision-result


Vision inspection result



## GET /alarm-history


Machine alarm history



## GET /production-summary


Production statistics



---

# Stage 7 - Production Analytics


Created production dataset:


Total products:

101


OK:

90


NG:

11



Created calculation:


NG rate percentage



Example:


NG rate = 10.89%



---

# Current Project Status


Completed:


[x] Development environment

[x] Docker

[x] PostgreSQL

[x] Database architecture

[x] Gateway simulation

[x] FastAPI backend

[x] Production API



Current task:


Preparing Vision Analytics



---

# Future Development Log


## Vision System


Plan:


- Connect VisionPro

- Receive inspection result

- Analyze defect distribution



---

## PLC Integration


Plan:


Replace simulation:


Fake PLC


with:


Mitsubishi Q03UDV Ethernet communication



---

## Dashboard


Plan:


Create web interface:


- Machine status

- Production chart

- Alarm monitoring

- Vision result



---

## AI Agent


Plan:


Create intelligent assistant:


Capabilities:


- Query production

- Analyze defects

- Explain alarms

- Generate reports



---

# Important Development Rule


The project follows modular architecture.


Hardware modules can be replaced without rebuilding the entire system.


Example:


Fake PLC

↓

Real Mitsubishi PLC



Fake Vision

↓

VisionPro



Database and Backend remain unchanged.

