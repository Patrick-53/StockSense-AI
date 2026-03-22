@echo off
echo Starting AutoProcure AI System...
echo =================================

:: Start Backend in a new window
start cmd /k "echo Starting Backend API... && uvicorn backend.main:app --reload"

:: Start Frontend in a new window
start cmd /k "echo Starting Frontend Dashboard... && cd frontend && npm run dev"

echo.
echo Servers are starting...
echo Frontend: http://localhost:3000
echo Backend:  http://localhost:8000
echo.
echo Press any key to exit this launcher (servers will keep running).
pause
