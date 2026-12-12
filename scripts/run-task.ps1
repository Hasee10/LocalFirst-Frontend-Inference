# Run a frontend task with the local LocalForge agent.
param(
  [Parameter(Mandatory = $true)][string]$Task,       # path to a task .md file
  [string]$Workspace = "D:\Local_Frontend_Inference\frontend",
  [int]$Ctx = 4096
)
. "$PSScriptRoot\env.ps1"   # process-scoped runtime env (ensures LF_MODELS/host match)
Set-Location "D:\Local_Frontend_Inference"
# Make sure the runtime is up.
powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\start-runtime.ps1" | Out-Null
python agent\run_task.py --workspace $Workspace --task $Task `
  --validate "npm.cmd run typecheck" --validate "npm.cmd run build"
exit $LASTEXITCODE
