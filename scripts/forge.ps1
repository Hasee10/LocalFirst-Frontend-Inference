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
# Options: -NoBrowser  -MaxRepairs 0|1  -MaxOutputTokens N  -AllowSvg  -Force  -Profile lite|standard|pro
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
  [int]$MaxOutputTokens = 0,
  [Alias("Profile")][string]$ModelProfile,
  [string]$Model,
  [int]$NumCtx = 0,
  [int]$Candidates = 0,
  [switch]$Probe,
  [switch]$NoShots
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
  if ($ModelProfile) { $e += @("--profile", $ModelProfile) }
  Write-Host ("[forge] inference budget: max-repairs=$MaxRepairs corrective=" + [bool]$Corrective)
  return $e
}

switch ($Cmd.ToLower()) {
  "start"  { & "$PSScriptRoot\start-runtime.ps1";   exit $LASTEXITCODE }
  "stop"   { & "$PSScriptRoot\stop-runtime.ps1";    exit $LASTEXITCODE }
  "verify" { & "$PSScriptRoot\verify-frontend.ps1"; exit $LASTEXITCODE }
  "doctor" {
    # Python diagnostic: CPU/RAM/GPU/disk, installed models, profile recommendation; -Probe = real checks.
    . "$PSScriptRoot\env.ps1"
    $missing = @()
    try { $null = (python --version) } catch { Write-Host "  python  : MISSING"; exit 1 }
    $a = @("doctor"); if ($Probe) { $a += "--probe" }; if ($Model) { $a += @("--model", $Model) }
    if ($NumCtx -gt 0) { $a += @("--num-ctx", "$NumCtx") }
    & python $fp @a; $code = $LASTEXITCODE
    try { Write-Host ("  node    : " + (node --version)) } catch { Write-Host "  node    : MISSING"; $missing += "node" }
    try { Write-Host ("  npm     : " + (& npm.cmd --version)) } catch { Write-Host "  npm     : MISSING"; $missing += "npm" }
    if (-not (Test-Path (Join-Path $LF_ROOT 'frontend\node_modules'))) {
      Write-Host "  deps    : frontend\node_modules MISSING (run: cd frontend; npm ci)"; $missing += "frontend-deps" }
    else { Write-Host "  deps    : frontend\node_modules present" }
    if (-not (Test-Path (Join-Path $LF_ROOT 'runtime\ollama\ollama.exe'))) {
      Write-Host "  runtime : runtime\ollama\ollama.exe MISSING (see docs/QUICKSTART.md)"; $missing += "runtime" }
    if ($missing.Count) { Write-Host ("[doctor] FAIL - missing prerequisites: " + ($missing -join ', ')); exit 1 }
    if ($code -ne 0) { Write-Host "[doctor] capability probe FAILED for the selected model (see above)"; exit $code }
    Write-Host "[doctor] OK"; exit 0
  }
  "profile" {
    $a = @("profile"); if ($A1) { $a += $A1 }; if ($Model) { $a += @("--model", $Model) }
    if ($NumCtx -gt 0) { $a += @("--num-ctx", "$NumCtx") }
    & python $fp @a; exit $LASTEXITCODE
  }
  "status" {
    $a = @("status"); if ($A1) { $a += @("--project", $A1) }
    & python $fp @a
    & "$PSScriptRoot\status-runtime.ps1"; exit 0
  }
  "explore" {
    if (-not $A1) { Write-Host "usage: forge.ps1 explore PROJECT [-Candidates N] [-NoShots]"; exit 2 }
    $a = @("explore", "--project", $A1); if ($Candidates -gt 0) { $a += @("--n", "$Candidates") }
    if ($NoShots) { $a += "--no-shots" }
    & python $fp @a; exit $LASTEXITCODE
  }
  "select" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 select PROJECT N [REASON]"; exit 2 }
    $a = @("select", "--project", $A1, "--candidate", $A2); if ($A3) { $a += @("--reason", $A3) }
    & python $fp @a; exit $LASTEXITCODE
  }
  "reject" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 reject PROJECT N [REASON]"; exit 2 }
    $a = @("reject", "--project", $A1, "--candidate", $A2); if ($A3) { $a += @("--reason", $A3) }
    & python $fp @a; exit $LASTEXITCODE
  }
  "adopt" {
    if (-not $A1) { Write-Host "usage: forge.ps1 adopt PROJECT"; exit 2 }
    & python $fp adopt --project $A1; exit $LASTEXITCODE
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
    $a = @("compose-page", "--brief", $A1); if ($A2) { $a += @("--project", $A2) }; if ($Force) { $a += "--force" }
    & python $fp @a @(Gen-Extra); exit $LASTEXITCODE
  }
  "preview" {
    if (-not $A1) { Write-Host "usage: forge.ps1 preview PROJECT"; exit 2 }
    $pa = @("preview", "--project", $A1); if ($Force) { $pa += "--force" }
    & python $fp @pa
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if (-not $NoBrowser) { & "$PSScriptRoot\verify-frontend.ps1" }
    exit $LASTEXITCODE
  }
  "refine" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 refine PROJECT REQUEST.md [SECTION_ID]"; exit 2 }
    Ensure-Runtime
    $a = @("refine", "--project", $A1, "--request", $A2); if ($A3) { $a += @("--section", $A3) }; if ($Force) { $a += "--force" }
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
    Write-Host "  explore PROJECT [-Candidates N]     zero-token design candidates + screenshots"
    Write-Host "  select|reject PROJECT N [REASON]    decide on a candidate (preference logged locally)"
    Write-Host "  export PROJECT OUTDIR               self-contained buildable copy"
    Write-Host "  profile [lite|standard|pro] [-Model tag] [-NumCtx N]   workstation model profile"
    Write-Host "  doctor [-Probe]                     hardware, models, real capability probes"
    Write-Host "  adopt PROJECT                       import hand edits from src/generated/pageSpec.ts"
    Write-Host "  list | status [PROJECT] | start | stop | verify"
    Write-Host "  compose BRIEF.md | patch FILE TASK.md | create FILE TASK.md   (advanced single-file)"
    Write-Host "  options: -NoBrowser  -MaxRepairs 0|1  -MaxOutputTokens N  -AllowSvg  -Force  -Profile NAME"
  }
}
