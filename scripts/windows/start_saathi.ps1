# Start the Saathi server hidden on port 8000, all network interfaces.
# If the server is already running, do nothing.

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $root "backend\.venv\Scripts\python.exe"
$server = Join-Path $root "scripts\run_server.py"
$logDir = Join-Path $root "logs"
$logOut = Join-Path $logDir "saathi_server.out.log"
$logErr = Join-Path $logDir "saathi_server.err.log"

$listening = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($listening) {
    exit 0
}

if (-not (Test-Path $python)) {
    exit 1
}

New-Item -ItemType Directory -Force -Path $logDir | Out-Null

Start-Process -FilePath $python `
    -ArgumentList "`"$server`"", "--host", "0.0.0.0", "--port", "8000" `
    -WorkingDirectory $root `
    -WindowStyle Hidden `
    -RedirectStandardOutput $logOut `
    -RedirectStandardError $logErr
