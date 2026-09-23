$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = (& py -c "import sys; print(sys.executable)").Trim()
$pythonw = Join-Path (Split-Path $python) "pythonw.exe"
$oldTask = Get-ScheduledTask -TaskName "Jarvis Global Hotkey" -ErrorAction SilentlyContinue
if ($oldTask) {
	Unregister-ScheduledTask -TaskName "Jarvis Global Hotkey" -Confirm:$false
}
$script = Join-Path $project "jarvis_hotkey.py"
$startup = [Environment]::GetFolderPath("Startup")
$launcher = Join-Path $startup "Jarvis Global Hotkey.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($launcher)
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = "`"$script`""
$shortcut.WorkingDirectory = $project
$shortcut.WindowStyle = 7
$shortcut.Save()
Start-Process -FilePath $pythonw -ArgumentList "`"$script`"" -WorkingDirectory $project
Write-Host "Jarvis hotkey automation is installed. Press Ctrl+Shift+F7 to launch Jarvis."