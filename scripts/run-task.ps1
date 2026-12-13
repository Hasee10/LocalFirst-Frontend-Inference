# Run a frontend task with the local LocalForge agent — the DEFAULT workflow:
# generation -> production build (tsc+vite) -> browser verification (reusing that build) -> bounded repair.
param(
  [Parameter(Mandatory = $true)][string]$Task,       # path to a task .md file
  [string]$Workspace,
  [int]$Ctx = 4096,
  [int]$MaxRepairs = 1,                               # routine default: 1 generation + 1 repair
  [int]$MaxOutputTokens = 1600,
  [switch]$NoSkills,
  [switch]$NoBrowser                                  # skip browser gates (CLI-only)
)
. "$PSScriptRoot\env.ps1"
if (-not $Workspace) { $Workspace = Join-Path $LF_ROOT 'frontend' }
Set-Location $LF_ROOT
powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\start-runtime.ps1" | Out-Null

# `npm run build` already runs `tsc --noEmit && vite build`, so a separate typecheck is redundant.
# Browser verification reuses that validated build (-SkipBuild) instead of rebuilding.
$common = @('agent\run_task.py','--workspace',$Workspace,'--task',$Task,'--ctx',"$Ctx",
            '--max-repairs',"$MaxRepairs",'--max-output-tokens',"$MaxOutputTokens",
            '--validate','npm.cmd run build')
if ($NoSkills) { $common += '--no-skills' }
if (-not $NoBrowser) {
  $common += @('--browser-verify',
               "powershell -NoProfile -ExecutionPolicy Bypass -File $PSScriptRoot\verify-frontend.ps1 -SkipBuild")
}
python @common
exit $LASTEXITCODE
