Option Explicit
Dim sh, fso, root, ready, pythonExe, launcher, wrapper
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(WScript.ScriptFullName)
ready = root & "\.launcher\setup-uv.json"
pythonExe = root & "\.venv\Scripts\pythonw.exe"
launcher = root & "\Launch-Translate.cmd"
wrapper = root & "\tools\launcher\run_app.pyw"
sh.CurrentDirectory = root
If fso.FileExists(ready) And fso.FileExists(pythonExe) And fso.FileExists(wrapper) Then
    sh.Run """" & pythonExe & """ """ & wrapper & """", 0, False
Else
    sh.Run """" & launcher & """", 1, False
End If
