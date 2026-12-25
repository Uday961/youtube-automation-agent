# start_server.ps1
# Starts the YouTube Automation Agent server in the background.
# Run this once. After it starts, open http://localhost:8000 in your browser.

$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path $projectDir "venv\Scripts\pythonw.exe"
$python = Join-Path $projectDir "venv\Scripts\python.exe"
$pidFile = Join-Path $projectDir "server.pid"
$logFile = Join-Path $projectDir "data\server.log"
$errLogFile = Join-Path $projectDir "data\server_error.log"

# Ensure data directory exists
if (-not (Test-Path (Join-Path $projectDir "data"))) {
    New-Item -ItemType Directory -Path (Join-Path $projectDir "data") -Force | Out-Null
}

# Kill any existing process on port 8000
$existing = netstat -ano | Select-String ":8000 " | ForEach-Object { ($_ -split '\s+')[-1] } | Select-Object -Unique
foreach ($procId in $existing) {
    if ($procId -match '^\d+$') {
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
}

Start-Sleep -Seconds 3

# Choose pythonw.exe (windowless) if available, otherwise python.exe
$exe = if (Test-Path $pythonw) { $pythonw } else { $python }

# Start server as a detached background process
try {
    $process = Start-Process -FilePath $exe `
        -ArgumentList "-m", "uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", "8000" `
        -WorkingDirectory $projectDir `
        -PassThru `
        -WindowStyle Hidden `
        -RedirectStandardOutput $logFile `
        -RedirectStandardError $errLogFile
} catch {
    Write-Error "Failed to start server process: $_"
    $process = $null
}

Start-Sleep -Seconds 3

if ($null -eq $process -or $process.HasExited) {
    Write-Host "Server failed to start. Check data\server.log and data\server_error.log for errors."
} else {
    Write-Host "Server started! PID: $($process.Id)"
    Write-Host "Open http://localhost:8000 in your browser."
    # Save PID so stop_server can kill it
    $process.Id | Out-File -FilePath $pidFile -Encoding ascii
    # Open default browser to the dashboard
    Start-Process "http://localhost:8000"
}
