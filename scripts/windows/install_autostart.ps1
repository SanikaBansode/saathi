# Put a shortcut to the Saathi starter in the Windows Startup folder.
# The server then starts by itself every time you log in.
# Run:  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\install_autostart.ps1

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$vbs = Join-Path $root "scripts\windows\start_saathi.vbs"
$startup = [Environment]::GetFolderPath("Startup")
$shortcutPath = Join-Path $startup "Saathi Server.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = Join-Path $env:SystemRoot "System32\wscript.exe"
$shortcut.Arguments = "`"$vbs`""
$shortcut.WorkingDirectory = $root
$shortcut.Description = "Start the Saathi server on port 8000"
$shortcut.Save()

Write-Output "Shortcut saved: $shortcutPath"

# Also add a Desktop shortcut, so you can start the server by hand.
$desktop = [Environment]::GetFolderPath("DesktopDirectory")
$desktopShortcut = $shell.CreateShortcut((Join-Path $desktop "Start Saathi Server.lnk"))
$desktopShortcut.TargetPath = Join-Path $env:SystemRoot "System32\wscript.exe"
$desktopShortcut.Arguments = "`"$vbs`""
$desktopShortcut.WorkingDirectory = $root
$desktopShortcut.Description = "Start the Saathi server on port 8000"
$desktopShortcut.Save()
Write-Output "Desktop shortcut saved: $desktop\Start Saathi Server.lnk"

# Remove the old shortcut name if it exists.
$old = Join-Path $startup "MindCare Server.lnk"
if (Test-Path $old) { Remove-Item $old }

# Start the server now, if it is not already running.
& (Join-Path $PSScriptRoot "start_saathi.ps1")
Write-Output "Server started, or was already running."
