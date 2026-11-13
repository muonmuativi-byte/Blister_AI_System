@echo off
title BLISTER AI — DAEMON TU DONG HOA (NUT NHAN TU DIEN & HMI)
chcp 65001 >nul
cd /d "D:\Blister_AI_System"
echo ========================================================================
echo BLISTER AI SYSTEM — KHOI DONG DAEMON TU DONG HOA CONG NGHIEP
echo ========================================================================
echo [1] He thong tu dong lang nghe nut nhan ON (X00) va OFF (X01) tu dien.
echo [2] Tu dong cap nhat toc do bang tai tu man hinh HMI (thanh ghi D58).
echo [3] Web SCADA Dashboard tu dong bat RUN / STOP dong bo.
echo ========================================================================
echo.
.\venv\Scripts\python.exe scripts\run_flypick_auto_daemon.py
pause
