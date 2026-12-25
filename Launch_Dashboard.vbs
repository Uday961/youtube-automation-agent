' ============================================================
' YouTube Agent Launcher - Opens dashboard instantly
' Double-click this file or the desktop shortcut
' No CMD window appears - runs silently in background
' ============================================================

Dim fso, projectDir, serverUrl, checkUrl
Set fso = CreateObject("Scripting.FileSystemObject")
projectDir = fso.GetParentFolderName(WScript.ScriptFullName)
serverUrl  = "http://127.0.0.1:8000"
checkUrl   = serverUrl & "/api/agent/status"

' --- Check if server is already running ---
Dim http, isRunning
isRunning = False
On Error Resume Next
Set http = CreateObject("MSXML2.XMLHTTP")
http.Open "GET", checkUrl, False
http.Send
If http.Status = 200 Then
    isRunning = True
End If
Set http = Nothing
On Error GoTo 0

' --- Start server if not running ---
If Not isRunning Then
    Dim shell
    Set shell = CreateObject("WScript.Shell")
    
    ' Launch server silently (no window)
    shell.Run "cmd /c start /min """" """ & projectDir & "\venv\Scripts\python.exe"" -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 >> """ & projectDir & "\data\server.log"" 2>&1", 0, False
    
    Set shell = Nothing
    
    ' Wait up to 10 seconds for server to start
    Dim waited, ready
    waited = 0
    ready = False
    Do While waited < 10 And Not ready
        WScript.Sleep 1000
        waited = waited + 1
        On Error Resume Next
        Set http = CreateObject("MSXML2.XMLHTTP")
        http.Open "GET", checkUrl, False
        http.Send
        If http.Status = 200 Then
            ready = True
        End If
        Set http = Nothing
        On Error GoTo 0
    Loop
End If

' --- Open dashboard in default browser ---
Dim ws
Set ws = CreateObject("WScript.Shell")
ws.Run "explorer.exe """ & serverUrl & """", 1, False
Set ws = Nothing
