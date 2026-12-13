# Stop ONLY the LocalForge Ollama process.
# Primary: the PID this install recorded when it started the server (runtime\server.pid), and only if
# that process is an Ollama server listening on the LocalForge port 11435. This stays safe when the
# binary is shared with another install (e.g. the ERP runtime on 11434): that process is never matched.
# Fallback: processes whose executable lives under THIS repo's runtime\ folder.
$root = if ($env:LF_ROOT) { $env:LF_ROOT } else { Split-Path $PSScriptRoot -Parent }
$ourBin = Join-Path $root "runtime\ollama"
$pidfile = Join-Path $root "runtime\server.pid"
$stopped = @()
$listeners = @(Get-NetTCPConnection -LocalPort 11435 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { $_.OwningProcess })
if (Test-Path $pidfile) {
  $p = [int]((Get-Content $pidfile -Raw).Trim())
  $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$p" -ErrorAction SilentlyContinue
  if ($proc -and $proc.Name -like 'ollama*' -and ($listeners -contains $p)) {
    # also stop runner children (llama-server) spawned by our server
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$p" | ForEach-Object { try { Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop } catch {} }
    try { Stop-Process -Id $p -Force -ErrorAction Stop; $stopped += $p } catch {}
  }
}
Get-CimInstance Win32_Process -Filter "Name='ollama.exe'" | ForEach-Object {
  if ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($ourBin, [System.StringComparison]::OrdinalIgnoreCase) -and ($stopped -notcontains $_.ProcessId)) {
    try { Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop; $stopped += $_.ProcessId } catch {}
  }
}
if (Test-Path $pidfile) { Remove-Item $pidfile -ErrorAction SilentlyContinue }
if ($stopped.Count) { Write-Host "Stopped LocalForge Ollama PID(s): $($stopped -join ', ')" }
else { Write-Host "No LocalForge Ollama process running (ERP/other installs untouched)." }
