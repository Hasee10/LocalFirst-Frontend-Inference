# Build the frontend, serve a loopback preview, run the 3D verification (M10.5).
param(
  [string]$Workspace = "D:\Local_Frontend_Inference\frontend",
  [int]$Port = 4173
)
$ErrorActionPreference = "Stop"
$env:NPM_CONFIG_CACHE = "D:\Local_Frontend_Inference\runtime\npm-cache"
$env:PLAYWRIGHT_BROWSERS_PATH = "D:\Local_Frontend_Inference\runtime\pw-browsers"
Set-Location $Workspace

Write-Host "[verify3d] building..."
& npm.cmd run build
if ($LASTEXITCODE -ne 0) { Write-Host "[verify3d] BUILD FAILED"; exit 2 }

Write-Host "[verify3d] starting loopback preview on 127.0.0.1:$Port ..."
$preview = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "preview" -PassThru -WindowStyle Hidden `
  -RedirectStandardOutput "$Workspace\preview.out.log" -RedirectStandardError "$Workspace\preview.err.log"
$base = "http://127.0.0.1:$Port"
$ready = $false
for ($i = 0; $i -lt 40; $i++) {
  Start-Sleep -Milliseconds 500
  try { Invoke-WebRequest $base -TimeoutSec 2 -UseBasicParsing | Out-Null; $ready = $true; break } catch {}
}
try {
  if (-not $ready) { Write-Host "[verify3d] preview did not become ready"; exit 3 }
  if ($env:EVIDENCE_DIR) { $ev = $env:EVIDENCE_DIR }
  else { $ev = Join-Path "D:\Local_Frontend_Inference\evidence\verify3d" (Get-Date -Format "yyyyMMdd_HHmmss") }
  New-Item -ItemType Directory -Force -Path $ev | Out-Null
  $env:BASE_URL = $base; $env:EVIDENCE_DIR = $ev
  & node tests\verify3d.mjs
  $code = $LASTEXITCODE
  Write-Host "[verify3d] result exit=$code  evidence=$ev"
} finally {
  $owners = (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue).OwningProcess
  foreach ($id in @($owners)) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
  if ($preview -and -not $preview.HasExited) { Stop-Process -Id $preview.Id -Force -ErrorAction SilentlyContinue }
}
exit $code
