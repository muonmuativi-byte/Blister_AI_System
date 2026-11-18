@echo off
chcp 65001 >nul
title THIẾT LẬP HỆ THỐNG BLISTER AI CHO MÁY MỚI
echo =====================================================================
echo    BLISTER AI SYSTEM - CẤU HÌNH TỰ ĐỘNG CHO MÁY MỚI (SETUP)
echo =====================================================================
echo.

:: 1. Kiểm tra ổ đĩa D
if not exist "D:\" (
    echo [1/3] Máy này chưa có ổ đĩa D:. Đang tự động gán ổ đĩa ảo D: trỏ vào thư mục hiện tại...
    set "CURRENT_DIR=%~dp0.."
    cd /d "%CURRENT_DIR%"
    subst D: "%CD%"
    echo   -> Đã tạo thành công ổ D: ảo (D:\Blister_AI_System) an toàn!
) else (
    echo [1/3] Đã phát hiện ổ đĩa D:\ trên máy. Bỏ qua bước tạo ổ ảo.
)
echo.

:: 2. Khởi tạo Database PostgreSQL Docker (nếu Docker đang chạy)
echo [2/3] Kiểm tra Docker và Cơ sở dữ liệu PostgreSQL...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo   [!] LƯU Ý: Docker Desktop chưa bật. Hãy mở Docker Desktop nếu muốn dùng cơ sở dữ liệu và Cloudflare Tunnel.
) else (
    docker inspect blister-postgres >nul 2>&1
    if %errorlevel% neq 0 (
        echo   -> Đang tạo container blister-postgres...
        docker run -d --name blister-postgres -p 5432:5432 -e POSTGRES_USER=admin -e POSTGRES_PASSWORD=123456 -e POSTGRES_DB=blister_ai --restart always postgres
        timeout /t 3 /nobreak >nul
        if exist "D:\Blister_AI_System\venv\Scripts\python.exe" (
            D:\Blister_AI_System\venv\Scripts\python.exe -m database.manage init
        )
        echo   -> Đã khởi tạo cơ sở dữ liệu và bảng PostgreSQL thành công!
    ) else (
        echo   -> Container blister-postgres đã tồn tại sẵn.
    )
)
echo.

:: 3. Tạo Shortcut ngoài Desktop
echo [3/3] Tạo biểu tượng khởi động ngoài Desktop...
powershell -NoProfile -ExecutionPolicy Bypass -File "D:\Blister_AI_System\scripts\update_desktop_shortcut.ps1"
echo   -> Đã tạo shortcut "BLISTER AI SYSTEM" ngoài Desktop!
echo.

echo =====================================================================
echo    HOÀN TẤT CẤU HÌNH CHO MÁY MỚI!
echo    Bây giờ bạn chỉ cần click đúp vào "BLISTER AI SYSTEM" ngoài Desktop để chạy!
echo =====================================================================
pause
