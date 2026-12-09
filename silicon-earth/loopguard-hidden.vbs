' SiliconEarth-LoopGuard launcher: hidden, waits for cmd (so the task instance is "running" while the guard runs).
Set fso = CreateObject("Scripting.FileSystemObject")
Set s = CreateObject("WScript.Shell")
s.Run "cmd /c """ & fso.GetParentFolderName(WScript.ScriptFullName) & "\loopguard.cmd""", 0, True
