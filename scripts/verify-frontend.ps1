# Build (or reuse) the frontend, serve a loopback preview, run the browser verification engine.
# Port-ownership safe: refuses to start if the port is already held by another process, and only
# ever stops the preview process tree THIS script started — never an unrelated port owner.
param(
  [string]$Workspace,
  [int]$Port = 4173,
  [switch]$SkipBuild      # reuse an already-validated dist/ instead of rebuilding
)
$ErrorActionPreference = "Stop"
# Portable: derive the install root from this script's location (env LF_ROOT overrides).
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

# Preflight: never hijack a port another process owns.
$pre = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($pre) { Write-Host "[verify] port $Port already in use by PID $($pre.OwningProcess -join ','); refusing to touch it. Stop it first."; exit 4 }

if ($SkipBuild) {
  if (-not (Test-Path (Join-Path $Workspace 'dist\index.html'))) { Write-Host "[verify] -SkipBuild but no dist/ present"; exit 2 }
  Write-Host "[verify] reusing existing validated dist/ (skip build)"
} else {
  Write-Host "[verify] building..."
  & npm.cmd run build
  if ($LASTEXITCODE -ne 0) { Write-Host "[verify] BUILD FAILED"; exit 2 }
}

Write-Host "[verify] starting loopback preview on 127.0.0.1:$Port ..."
$preview = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "preview" -PassThru -WindowStyle Hidden `
  -RedirectStandardOutput "$Workspace\preview.out.log" -RedirectStandardError "$Workspace\preview.err.log"
$base = "http://127.0.0.1:$Port"
$ready = $false
for ($i = 0; $i -lt 40; $i++) {
  Start-Sleep -Milliseconds 500
  try { Invoke-WebRequest $base -TimeoutSec 2 -UseBasicParsing | Out-Null; $ready = $true; break } catch {}
}
$code = 1
try {
  if (-not $ready) { Write-Host "[verify] preview did not become ready"; $code = 3; return }
  # Verify the port is owned by OUR preview tree (not something that raced onto it).
  $owner = @((Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue).OwningProcess)[0]
  $ours = Get-Descendants $preview.Id
  if ($owner -and $owner -ne $preview.Id -and ($ours -notcontains $owner)) {
    Write-Host "[verify] port $Port owned by PID $owner outside our preview tree; aborting without killing it."; $code = 5; return
  }
  if ($env:EVIDENCE_DIR) { $ev = $env:EVIDENCE_DIR }
  else { $ev = Join-Path (Join-Path $root 'evidence\verify') (Get-Date -Format "yyyyMMdd_HHmmss") }
  New-Item -ItemType Directory -Force -Path $ev | Out-Null
  $env:BASE_URL = $base; $env:EVIDENCE_DIR = $ev
  & npm.cmd run verify
  $code = $LASTEXITCODE
  Write-Host "[verify] result exit=$code  evidence=$ev"
} finally {
  # Stop ONLY the preview process tree we started (collect descendants before killing the parent).
  $kill = @($preview.Id) + (Get-Descendants $preview.Id)
  foreach ($id in $kill) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}
exit $code
