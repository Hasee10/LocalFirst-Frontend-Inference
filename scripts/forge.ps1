# =============================================================================================
# forge.ps1 - the single, standalone entry point for the LocalForge engine (V3).
# Works in a plain PowerShell with NO active Claude session and no Claude-specific env vars.
# Ordinary multi-section workflow (no Python / Ollama knowledge needed):
#
#   .\scripts\forge.ps1 doctor                           # environment + runtime health check
#   .\scripts\forge.ps1 new  myproject                   # create an independent project
#   .\scripts\forge.ps1 generate BRIEF.md myproject      # plan + generate a complete website
#   .\scripts\forge.ps1 preview myproject                # make it active + browser-verify
#   .\scripts\forge.ps1 refine myproject REQUEST.md id   # refine ONE section (id optional)
#   .\scripts\forge.ps1 export myproject OUTDIR          # self-contained buildable copy
#   .\scripts\forge.ps1 list | status | start | stop | verify
#
# Single-file modes (advanced): compose BRIEF.md | patch src/File.tsx TASK.md | create src/File.tsx TASK.md
# Options: -NoBrowser  -MaxRepairs 0|1  -MaxOutputTokens N  -AllowSvg  -Force
# =============================================================================================
[CmdletBinding()]
param(
  [Parameter(Position = 0)][string]$Cmd = "help",
  [Parameter(Position = 1)][string]$A1,
  [Parameter(Position = 2)][string]$A2,
  [Parameter(Position = 3)][string]$A3,
  [switch]$NoBrowser,
  [switch]$AllowSvg,
  [switch]$Force,
  [switch]$Corrective,          # explicit opt-in: allow ONE corrective inference retry per call
  [int]$MaxRepairs = 0,
  [int]$MaxOutputTokens = 0
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$fp = Join-Path $root "agent\forge.py"

function Ensure-Runtime {
  . "$PSScriptRoot\env.ps1"
  try { $v = Invoke-RestMethod "$LF_BASEURL/api/version" -TimeoutSec 2 } catch { $v = $null }
  if (-not $v) {
    Write-Host "[forge] runtime not up - starting isolated Ollama on 127.0.0.1:11435 ..."
    & "$PSScriptRoot\start-runtime.ps1"
    try { $v = Invoke-RestMethod "$LF_BASEURL/api/version" -TimeoutSec 3 } catch { $v = $null }
    if (-not $v) { Write-Host "[forge] runtime failed to start; see runtime\server.log"; exit 3 }
  }
  Write-Host ("[forge] runtime ready: Ollama " + $v.version + " on 127.0.0.1:11435")
}

function Gen-Extra {
  # Corrective inference is OFF unless -Corrective is passed (even when MaxRepairs=0). No auto opt-in.
  $e = @("--max-repairs", "$MaxRepairs")
  if ($Corrective) { $e += "--allow-corrective" }
  if ($NoBrowser) { $e += "--no-browser" }
  if ($MaxOutputTokens -gt 0) { $e += @("--max-output-tokens", "$MaxOutputTokens") }
  Write-Host ("[forge] inference budget: max-repairs=$MaxRepairs corrective=" + [bool]$Corrective)
  return $e
}

switch ($Cmd.ToLower()) {
  "start"  { & "$PSScriptRoot\start-runtime.ps1";   exit $LASTEXITCODE }
  "status" { & "$PSScriptRoot\status-runtime.ps1";  exit $LASTEXITCODE }
  "stop"   { & "$PSScriptRoot\stop-runtime.ps1";    exit $LASTEXITCODE }
  "verify" { & "$PSScriptRoot\verify-frontend.ps1"; exit $LASTEXITCODE }
  "doctor" {
    . "$PSScriptRoot\env.ps1"
    Write-Host "LocalForge doctor (root: $LF_ROOT)"
    $missing = @()
    $running = $false
    try { $v = Invoke-RestMethod "$LF_BASEURL/api/version" -TimeoutSec 3; $running = $true
      Write-Host ("  runtime : RUNNING (Ollama " + $v.version + ") on 127.0.0.1:11435") }
    catch {
      $bin = Join-Path $LF_ROOT "runtime\ollama\ollama.exe"
      if (Test-Path $bin) { Write-Host "  runtime : installed, NOT running (start: forge.ps1 start)" }
      else { Write-Host "  runtime : MISSING - no runtime\ollama\ollama.exe (install Ollama or copy the binary there)"; $missing += "runtime" }
    }
    if ($running) {
      try { $t = Invoke-RestMethod "$LF_BASEURL/api/tags" -TimeoutSec 3
        $names = @($t.models | ForEach-Object { $_.name })
        Write-Host ("  model   : " + ($names -join ', '))
        if (-not ($names -match 'qwen3\.5:4b')) { Write-Host "  model   : REQUIRED qwen3.5:4b-q4_K_M NOT found in the store"; $missing += "model" }
      } catch {}
    } else { Write-Host "  model   : (runtime down - cannot check; start it then re-run doctor)" }
    try { Write-Host ("  node    : " + (node --version)) } catch { Write-Host "  node    : MISSING"; $missing += "node" }
    try { Write-Host ("  npm     : " + (& npm.cmd --version)) } catch { Write-Host "  npm     : MISSING"; $missing += "npm" }
    try { Write-Host ("  python  : " + (python --version)) } catch { Write-Host "  python  : MISSING"; $missing += "python" }
    if (-not (Test-Path (Join-Path $LF_ROOT 'frontend\node_modules'))) {
      Write-Host "  deps    : frontend\node_modules MISSING (run: cd frontend; npm install)"; $missing += "frontend-deps" }
    else { Write-Host "  deps    : frontend\node_modules present" }
    $drive = (Get-Item $LF_ROOT).PSDrive
    if ($drive) { Write-Host ("  disk    : {0}: {1:N1} GB free" -f $drive.Name, ($drive.Free / 1GB)) }
    if ($missing.Count) { Write-Host ("[doctor] FAIL - missing prerequisites: " + ($missing -join ', ')); exit 1 }
    Write-Host "[doctor] OK - ready to generate"; exit 0
  }
  "new" {
    if (-not $A1) { Write-Host "usage: forge.ps1 new NAME"; exit 2 }
    $a = @("new", "--name", $A1); if ($Force) { $a += "--force" }
    & python $fp @a; exit $LASTEXITCODE
  }
  "list" { & python $fp list; exit $LASTEXITCODE }
  "generate" {
    if (-not $A1) { Write-Host "usage: forge.ps1 generate BRIEF.md [PROJECT]"; exit 2 }
    Ensure-Runtime
    $a = @("compose-page", "--brief", $A1); if ($A2) { $a += @("--project", $A2) }
    & python $fp @a @(Gen-Extra); exit $LASTEXITCODE
  }
  "preview" {
    if (-not $A1) { Write-Host "usage: forge.ps1 preview PROJECT"; exit 2 }
    & python $fp preview --project $A1
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if (-not $NoBrowser) { & "$PSScriptRoot\verify-frontend.ps1" }
    exit $LASTEXITCODE
  }
  "refine" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 refine PROJECT REQUEST.md [SECTION_ID]"; exit 2 }
    Ensure-Runtime
    $a = @("refine", "--project", $A1, "--request", $A2); if ($A3) { $a += @("--section", $A3) }
    & python $fp @a @(Gen-Extra); exit $LASTEXITCODE
  }
  "export" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 export PROJECT OUTDIR"; exit 2 }
    & python $fp export --project $A1 --dir $A2; exit $LASTEXITCODE
  }
  "compose" {
    if (-not $A1) { Write-Host "usage: forge.ps1 compose BRIEF.md"; exit 2 }
    Ensure-Runtime; $ex = Gen-Extra; & python $fp compose --brief $A1 @ex; exit $LASTEXITCODE
  }
  "patch" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 patch src/File.tsx TASK.md"; exit 2 }
    Ensure-Runtime; $ex = Gen-Extra; if ($AllowSvg) { $ex += "--allow-svg" }
    & python $fp patch --target $A1 --task $A2 @ex; exit $LASTEXITCODE
  }
  "create" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 create src/File.tsx TASK.md"; exit 2 }
    Ensure-Runtime; $ex = Gen-Extra; if ($AllowSvg) { $ex += "--allow-svg" }
    & python $fp create --target $A1 --task $A2 @ex; exit $LASTEXITCODE
  }
  default {
    Write-Host "forge.ps1 - LocalForge engine (standalone; no Claude session needed)"
    Write-Host "  doctor                              environment + runtime health"
    Write-Host "  new NAME                            create an independent project"
    Write-Host "  generate BRIEF.md [PROJECT]         plan + generate a complete website"
    Write-Host "  preview PROJECT                     make active + browser-verify"
    Write-Host "  refine PROJECT REQUEST.md [ID]      refine one section (0 tokens when deterministic)"
    Write-Host "  export PROJECT OUTDIR               self-contained buildable copy"
    Write-Host "  list | status | start | stop | verify"
    Write-Host "  compose BRIEF.md | patch FILE TASK.md | create FILE TASK.md   (advanced single-file)"
    Write-Host "  options: -NoBrowser  -MaxRepairs 0|1  -MaxOutputTokens N  -AllowSvg  -Force"
  }
}
