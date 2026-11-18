@echo off
title BLISTER AI SYSTEM LAUNCHER
cd /d "%~dp0"
start "" ".\venv\Scripts\pythonw.exe" -B "RUN_BLISTER_SYSTEM.py"
exit
