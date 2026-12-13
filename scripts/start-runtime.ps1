# Start the isolated LocalForge Ollama runtime on 127.0.0.1:11435.
. "$PSScriptRoot\env.ps1"

try { $v = Invoke-RestMethod "$LF_BASEURL/api/version" -TimeoutSec 2 } catch { $v = $null }
if ($v) { Write-Host "Already running: Ollama $($v.version) on $LF_HOST"; return }

if (-not (Test-Path $LF_BIN)) { Write-Host "No Ollama binary at $LF_BIN. Run: python scripts\setup.py --help"; exit 3 }
$proc = Start-Process -FilePath $LF_BIN -ArgumentList "serve" -PassThru -WindowStyle Hidden `
          -RedirectStandardError $LF_LOG -RedirectStandardOutput "$LF_LOG.out"
$proc.Id | Out-File -FilePath $LF_PIDFILE -Encoding ascii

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
