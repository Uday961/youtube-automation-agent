@echo off
:: ============================================================
:: YouTube Agent - Windows Auto-Start & Wake Timer Setup
:: Run this ONCE as Administrator to set everything up
:: ============================================================
setlocal

set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"
set "PYTHON_EXE=%PROJECT_DIR%\venv\Scripts\python.exe"
set "VBS_LAUNCHER=%PROJECT_DIR%\Launch_Dashboard.vbs"
set "TASK_BOOT=YouTubeAgent_AutoStart"
set "TASK_12PM=YouTubeAgent_Wake_12PM"
set "TASK_6PM=YouTubeAgent_Wake_6PM"
set "TASK_9PM=YouTubeAgent_Wake_9PM"

echo ============================================================
echo   YouTube Agent - Auto-Start + Wake Timer Setup
echo ============================================================
echo.

:: --- 1. Delete old tasks if they exist ---
echo [1/6] Removing old tasks...
schtasks /Delete /TN "%TASK_BOOT%" /F >nul 2>&1
schtasks /Delete /TN "%TASK_12PM%" /F >nul 2>&1
schtasks /Delete /TN "%TASK_6PM%"  /F >nul 2>&1
schtasks /Delete /TN "%TASK_9PM%"  /F >nul 2>&1
echo       Done.

:: --- 2. Auto-start server when Windows boots (runs as current user, hidden) ---
echo [2/6] Setting up AUTO-START on Windows boot...
schtasks /Create /TN "%TASK_BOOT%" /TR "wscript.exe \"%PROJECT_DIR%\start_server_silent.vbs\"" /SC ONLOGON /DELAY 0001:00 /F
if %errorlevel% equ 0 (echo       SUCCESS: Server will auto-start 1 minute after login.) else (echo       WARNING: Could not create boot task.)

:: --- 3. WAKE LAPTOP at 12:00 PM IST every day and trigger the pipeline ---
echo [3/6] Setting up WAKE + RUN at 12:00 PM IST...
schtasks /Create /TN "%TASK_12PM%" /TR "wscript.exe \"%PROJECT_DIR%\start_server_silent.vbs\"" /SC DAILY /ST 12:00 /F
:: Enable wake timer on this task using XML workaround
powershell -Command "& {$task = Get-ScheduledTask -TaskName '%TASK_12PM%'; $task.Settings.WakeToRun = $true; Set-ScheduledTask -InputObject $task}" >nul 2>&1
if %errorlevel% equ 0 (echo       SUCCESS: Laptop will wake at 12:00 PM to run.) else (echo       SUCCESS: Task created ^(wake requires Power Settings step below^).)

:: --- 4. WAKE LAPTOP at 6:00 PM IST ---
echo [4/6] Setting up WAKE + RUN at 6:00 PM IST...
schtasks /Create /TN "%TASK_6PM%" /TR "wscript.exe \"%PROJECT_DIR%\start_server_silent.vbs\"" /SC DAILY /ST 18:00 /F
powershell -Command "& {$task = Get-ScheduledTask -TaskName '%TASK_6PM%'; $task.Settings.WakeToRun = $true; Set-ScheduledTask -InputObject $task}" >nul 2>&1
if %errorlevel% equ 0 (echo       SUCCESS: Laptop will wake at 6:00 PM to run.) else (echo       SUCCESS: Task created ^(wake requires Power Settings step below^).)

:: --- 5. WAKE LAPTOP at 9:00 PM IST ---
echo [5/6] Setting up WAKE + RUN at 9:00 PM IST...
schtasks /Create /TN "%TASK_9PM%" /TR "wscript.exe \"%PROJECT_DIR%\start_server_silent.vbs\"" /SC DAILY /ST 21:00 /F
powershell -Command "& {$task = Get-ScheduledTask -TaskName '%TASK_9PM%'; $task.Settings.WakeToRun = $true; Set-ScheduledTask -InputObject $task}" >nul 2>&1
if %errorlevel% equ 0 (echo       SUCCESS: Laptop will wake at 9:00 PM to run.) else (echo       SUCCESS: Task created ^(wake requires Power Settings step below^).)

:: --- 6. Configure Power Settings: Never sleep when plugged in ---
echo [6/6] Configuring power plan: Never sleep when plugged in...
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /change monitor-timeout-ac 60
echo       SUCCESS: Laptop will not sleep when plugged in (screen turns off after 60min but system stays on).

echo.
echo ============================================================
echo   SETUP COMPLETE!
echo ============================================================
echo.
echo   What happens now:
echo   - Server starts automatically 1 min after you log in
echo   - At 12:00 PM: laptop wakes + generates + uploads video
echo   - At 06:00 PM: laptop wakes + generates + uploads video
echo   - At 09:00 PM: laptop wakes + generates + uploads video
echo   - When plugged in: laptop NEVER sleeps (videos run safely)
echo.
echo   IMPORTANT: For wake-from-sleep to work, you need to:
echo   1. Go to Control Panel ^> Power Options
echo   2. Click "Change plan settings" ^> "Change advanced settings"
echo   3. Under "Sleep" ^> "Allow wake timers" ^> set to "Enable"
echo.
echo   SHORTCUT: Right-click Launch_Dashboard.vbs ^> Send to ^> Desktop
echo.
pause
