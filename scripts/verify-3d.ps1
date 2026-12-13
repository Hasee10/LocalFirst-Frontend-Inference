# Build (or reuse) the frontend, serve a loopback preview, run the 3D verification (decoded-pixel).
# Port-ownership safe: refuses to start if the port is held by another process; only stops OUR tree.
param(
  [string]$Workspace,
  [int]$Port = 4173,
  [switch]$SkipBuild
)
$ErrorActionPreference = "Stop"
$root = if ($env:LF_ROOT) { $env:LF_ROOT } else { Split-Path $PSScriptRoot -Parent }
if (-not $Workspace) { $Workspace = Join-Path $root 'frontend' }
$env:NPM_CONFIG_CACHE = Join-Path $root 'runtime\npm-cache'
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $root 'runtime\pw-browsers'
Set-Location $Workspace

function Get-Descendants([int]$ppid) {
  $all = Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId
  $out = New-Object System.Collections.Generic.List[int]
  $q = New-Object System.Collections.Generic.Queue[int]; $q.Enqueue($ppid)
  while ($q.Count -gt 0) {
    $cur = $q.Dequeue()
    foreach ($p in $all) { if ($p.ParentProcessId -eq $cur) { $out.Add([int]$p.ProcessId); $q.Enqueue([int]$p.ProcessId) } }
  }
  return $out
}

$pre = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($pre) { Write-Host "[verify3d] port $Port already in use by PID $($pre.OwningProcess -join ','); refusing to touch it."; exit 4 }

if ($SkipBuild) {
  if (-not (Test-Path (Join-Path $Workspace 'dist\index.html'))) { Write-Host "[verify3d] -SkipBuild but no dist/"; exit 2 }
  Write-Host "[verify3d] reusing existing validated dist/ (skip build)"
} else {
  Write-Host "[verify3d] building..."; & npm.cmd run build
  if ($LASTEXITCODE -ne 0) { Write-Host "[verify3d] BUILD FAILED"; exit 2 }
}

Write-Host "[verify3d] starting loopback preview on 127.0.0.1:$Port ..."
$preview = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "preview" -PassThru -WindowStyle Hidden `
  -RedirectStandardOutput "$Workspace\preview.out.log" -RedirectStandardError "$Workspace\preview.err.log"
$base = "http://127.0.0.1:$Port"
$ready = $false
for ($i = 0; $i -lt 40; $i++) { Start-Sleep -Milliseconds 500; try { Invoke-WebRequest $base -TimeoutSec 2 -UseBasicParsing | Out-Null; $ready = $true; break } catch {} }
$code = 1
try {
  if (-not $ready) { Write-Host "[verify3d] preview did not become ready"; $code = 3; return }
  $owner = @((Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue).OwningProcess)[0]
  $ours = Get-Descendants $preview.Id
  if ($owner -and $owner -ne $preview.Id -and ($ours -notcontains $owner)) {
    Write-Host "[verify3d] port $Port owned by PID $owner outside our tree; aborting without killing it."; $code = 5; return
  }
  if ($env:EVIDENCE_DIR) { $ev = $env:EVIDENCE_DIR }
  else { $ev = Join-Path (Join-Path $root 'evidence\verify3d') (Get-Date -Format "yyyyMMdd_HHmmss") }
  New-Item -ItemType Directory -Force -Path $ev | Out-Null
  $env:BASE_URL = $base; $env:EVIDENCE_DIR = $ev
  & node tests\verify3d.mjs
  $code = $LASTEXITCODE
  Write-Host "[verify3d] result exit=$code  evidence=$ev"
} finally {
  $kill = @($preview.Id) + (Get-Descendants $preview.Id)
  foreach ($id in $kill) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}
exit $code
