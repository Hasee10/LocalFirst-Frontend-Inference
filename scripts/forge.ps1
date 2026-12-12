# =============================================================================================
# forge.ps1 - the single, standalone entry point for the LocalForge engine.
# Works in a plain PowerShell with NO active Claude session and no Claude-specific env vars.
# It ensures the isolated local runtime (127.0.0.1:11435) is up, then runs one generation mode.
#
#   .\scripts\forge.ps1 compose BRIEF.md                 # PRIMARY  : brief -> design spec -> UI
#   .\scripts\forge.ps1 patch   src/File.tsx TASK.md     # SECONDARY: targeted exact-match edits
#   .\scripts\forge.ps1 create  src/File.tsx TASK.md     # FALLBACK : a novel small component
#   .\scripts\forge.ps1 start | status | stop            # runtime control
#   .\scripts\forge.ps1 verify                           # browser-verify the current app
#
# Options: -NoBrowser  -MaxRepairs 0|1  -MaxOutputTokens N  -AllowSvg (create/patch)
# =============================================================================================
[CmdletBinding()]
param(
  [Parameter(Position = 0)][string]$Cmd = "help",
  [Parameter(Position = 1)][string]$A1,
  [Parameter(Position = 2)][string]$A2,
  [switch]$NoBrowser,
  [switch]$AllowSvg,
  [int]$MaxRepairs = 1,
  [int]$MaxOutputTokens = 0
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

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

function Get-Extra {
  $e = @("--max-repairs", "$MaxRepairs")
  if ($NoBrowser) { $e += "--no-browser" }
  if ($AllowSvg) { $e += "--allow-svg" }
  if ($MaxOutputTokens -gt 0) { $e += @("--max-output-tokens", "$MaxOutputTokens") }
  return $e
}

$fp = Join-Path $root "agent\forge.py"
switch ($Cmd.ToLower()) {
  "start"  { & "$PSScriptRoot\start-runtime.ps1";   exit $LASTEXITCODE }
  "status" { & "$PSScriptRoot\status-runtime.ps1";  exit $LASTEXITCODE }
  "stop"   { & "$PSScriptRoot\stop-runtime.ps1";    exit $LASTEXITCODE }
  "verify" { & "$PSScriptRoot\verify-frontend.ps1"; exit $LASTEXITCODE }
  "compose" {
    if (-not $A1) { Write-Host "usage: forge.ps1 compose BRIEF.md"; exit 2 }
    Ensure-Runtime; $ex = Get-Extra; & python $fp compose --brief $A1 @ex; exit $LASTEXITCODE
  }
  "patch" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 patch src/File.tsx TASK.md"; exit 2 }
    Ensure-Runtime; $ex = Get-Extra; & python $fp patch --target $A1 --task $A2 @ex; exit $LASTEXITCODE
  }
  "create" {
    if (-not $A1 -or -not $A2) { Write-Host "usage: forge.ps1 create src/File.tsx TASK.md"; exit 2 }
    Ensure-Runtime; $ex = Get-Extra; & python $fp create --target $A1 --task $A2 @ex; exit $LASTEXITCODE
  }
  default {
    Write-Host "forge.ps1 - LocalForge engine (standalone; no Claude session needed)"
    Write-Host "  compose BRIEF.md                PRIMARY  : brief -> validated design spec -> UI"
    Write-Host "  patch   src/File.tsx TASK.md    SECONDARY: targeted exact-match edits"
    Write-Host "  create  src/File.tsx TASK.md    FALLBACK : a novel small component"
    Write-Host "  start | status | stop | verify"
    Write-Host "  options: -NoBrowser  -MaxRepairs 0|1  -MaxOutputTokens N  -AllowSvg"
  }
}
