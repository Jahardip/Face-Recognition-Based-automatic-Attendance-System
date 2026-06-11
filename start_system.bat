@echo off
echo ============================================================
echo   Face Recognition Attendance System - Starting...
echo ============================================================
echo.

:: Set the base directory
set BASE_DIR=%~dp0
set VENV_PYTHON=%BASE_DIR%Attendance_System\.venv\Scripts\python.exe
set BACKEND_DIR=%BASE_DIR%backend
set FRONTEND_DIR=%BASE_DIR%attendance-system-react

:: Check if MySQL is running
echo [1/4] Checking MySQL service...
sc query MySQL80 | find "RUNNING" > nul
if errorlevel 1 (
    echo [WARN] MySQL service may not be running. Trying to start...
    net start MySQL80 2>nul
    if errorlevel 1 (
        echo [WARN] Could not start MySQL automatically.
        echo        Please ensure MySQL is running manually.
    ) else (
        echo [OK] MySQL started successfully
    )
) else (
    echo [OK] MySQL is running
)

echo.
echo [2/4] Starting Backend Server...
echo        (Flask API on port 5000)
start "Attendance System - Backend" cmd /k "cd /d "%BACKEND_DIR%" && "%VENV_PYTHON%" app.py"

:: Wait for backend to start
echo        Waiting for backend to initialize...
timeout /t 5 /nobreak > nul

echo.
echo [3/4] Starting Frontend Server...
echo        (React on port 5173)
start "Attendance System - Frontend" cmd /k "cd /d "%FRONTEND_DIR%" && npm run dev"

:: Wait for frontend to start
echo        Waiting for frontend to initialize...
timeout /t 5 /nobreak > nul

echo.
echo [4/4] Opening browser...
timeout /t 3 /nobreak > nul
start http://localhost:5173

echo.
echo ============================================================
echo   System Started Successfully!
echo ============================================================
echo.
echo   Frontend:  http://localhost:5173
echo   Backend:   http://localhost:5000/api/health
echo.
echo   Two terminal windows have been opened:
echo   - "Attendance System - Backend"  (Keep this open!)
echo   - "Attendance System - Frontend" (Keep this open!)
echo.
echo   DO NOT CLOSE the terminal windows or the system will stop!
echo.
echo   Press any key to close this window...
echo ============================================================
pause > nul
