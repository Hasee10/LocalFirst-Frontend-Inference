# Start the isolated LocalForge Ollama runtime on 127.0.0.1:11435.
. "$PSScriptRoot\env.ps1"

try { $v = Invoke-RestMethod "$LF_BASEURL/api/version" -TimeoutSec 2 } catch { $v = $null }
if ($v) { Write-Host "Already running: Ollama $($v.version) on $LF_HOST"; return }

if (-not (Test-Path $LF_BIN)) { Write-Host "No Ollama binary at $LF_BIN. Run: python scripts\setup.py --help"; exit 3 }
# Launch through a cmd wrapper with Start-Process and NO -Redirect* switches: that path uses ShellExecute,
# so the long-lived server does not inherit the caller's console/pipe handles. (With -Redirect*, a
# command piped through e.g. Tee-Object would hang until the runtime exits.) cmd writes the log files.
$cmdline = "`"$LF_BIN`" serve 1>>`"$LF_LOG.out`" 2>>`"$LF_LOG`""
$wrapper = Start-Process -FilePath $env:ComSpec -ArgumentList "/d /c `"$cmdline`"" -WindowStyle Hidden -PassThru
$proc = $null
for ($i = 0; $i -lt 40 -and -not $proc; $i++) {
  Start-Sleep -Milliseconds 250
  $proc = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($wrapper.Id)" | Where-Object { $_.Name -like 'ollama*' } | Select-Object -First 1
}
if (-not $proc) { Write-Host "FAILED to start $LF_BIN (see $LF_LOG)"; exit 3 }
$proc.ProcessId | Out-File -FilePath $LF_PIDFILE -Encoding ascii
$proc = [pscustomobject]@{ Id = $proc.ProcessId }

$ready = $false
for ($i = 0; $i -lt 40; $i++) {
  Start-Sleep -Milliseconds 700
  try { $v = Invoke-RestMethod "$LF_BASEURL/api/version" -TimeoutSec 2; if ($v) { $ready = $true; break } } catch {}
}
if ($ready) {
  Write-Host "LocalForge Ollama started. pid=$($proc.Id) version=$($v.version) host=$LF_HOST models=$LF_MODELS"
} else {
  Write-Host "FAILED to become ready within ~28s. See $LF_LOG"
}
