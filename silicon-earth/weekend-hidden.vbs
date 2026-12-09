' 2026-12-03 fix 1: third arg must be True (wait for cmd to exit). With False, wscript exits at once,
' the task instance counts as finished, and the 10-minute trigger spawns another loop (18 piled up).
' 2026-12-03 fix 2: path derived from this script's own folder - no hardcoded drive/path.
Set fso = CreateObject("Scripting.FileSystemObject")
Set s = CreateObject("WScript.Shell")
s.Run "cmd /c """ & fso.GetParentFolderName(WScript.ScriptFullName) & "\weekend.cmd""", 0, True
