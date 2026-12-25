@echo off
echo Stopping YouTube Automation Agent server...

:: Try PID file first
if exist server.pid (
    set /p SERVER_PID=<server.pid
    taskkill /f /pid %SERVER_PID% >nul 2>&1
    del server.pid >nul 2>&1
)

:: Also kill anything on port 8000 as fallback
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000') do (
    taskkill /f /pid %%a >nul 2>&1
)

echo Server stopped.
timeout /t 2 >nul 2>&1
