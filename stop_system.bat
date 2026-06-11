@echo off
echo ============================================================
echo   Face Recognition Attendance System - Stopping...
echo ============================================================
echo.

echo Stopping Backend (Python Flask)...
taskkill /F /FI "WINDOWTITLE eq Attendance System - Backend*" 2>nul
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *app.py*" 2>nul

echo Stopping Frontend (Node.js)...
taskkill /F /FI "WINDOWTITLE eq Attendance System - Frontend*" 2>nul

echo.
echo ============================================================
echo   System Stopped!
echo ============================================================
echo.
pause
