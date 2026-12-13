# Report LocalForge runtime status on 127.0.0.1:11435 (does not start anything).
$base = "http://127.0.0.1:11435"
try { $v = Invoke-RestMethod "$base/api/version" -TimeoutSec 3 }
catch { Write-Host "LocalForge runtime: NOT running on 127.0.0.1:11435"; return }
Write-Host "LocalForge runtime: RUNNING  version=$($v.version)  host=127.0.0.1:11435"
try {
  $tags = Invoke-RestMethod "$base/api/tags" -TimeoutSec 3
  $names = @($tags.models | ForEach-Object { $_.name })
  Write-Host ("Models in store: " + $(if ($names.Count) { $names -join ', ' } else { "(none)" }))
} catch {}
Get-CimInstance Win32_Process -Filter "Name='ollama.exe'" |
  Where-Object { $_.ExecutablePath -like ((Join-Path (Split-Path $PSScriptRoot -Parent) 'runtime') + '\*') } |
  ForEach-Object { Write-Host "Process: PID $($_.ProcessId)  $($_.ExecutablePath)" }
