# Stop ONLY the LocalForge Ollama process(es).
# Matching is by executable path under our runtime dir, so ERP/other Ollama installs are never touched.
$root = if ($env:LF_ROOT) { $env:LF_ROOT } else { Split-Path $PSScriptRoot -Parent }
$ourBin = Join-Path $root "runtime\ollama"
$stopped = @()
Get-CimInstance Win32_Process -Filter "Name='ollama.exe' OR Name='ollama app.exe'" | ForEach-Object {
  if ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($ourBin, [System.StringComparison]::OrdinalIgnoreCase)) {
    try { Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop; $stopped += $_.ProcessId } catch {}
  }
}
$pidfile = Join-Path $root "runtime\server.pid"
if (Test-Path $pidfile) { Remove-Item $pidfile -ErrorAction SilentlyContinue }
if ($stopped.Count) { Write-Host "Stopped LocalForge Ollama PID(s): $($stopped -join ', ')" }
else { Write-Host "No LocalForge Ollama process running (ERP/other installs untouched)." }
