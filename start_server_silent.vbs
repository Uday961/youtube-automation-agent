Set fso = CreateObject("Scripting.FileSystemObject")
absPath = fso.GetAbsolutePathName(WScript.ScriptFullName)
scriptDir = fso.GetParentFolderName(absPath)
ps1Path = fso.BuildPath(scriptDir, "start_server.ps1")

Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = scriptDir

cmd = "powershell.exe -WindowStyle Hidden -NonInteractive -ExecutionPolicy Bypass -File """ & ps1Path & """"
WshShell.Run cmd, 0, false
