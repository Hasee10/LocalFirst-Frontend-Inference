# LocalForge dispatcher. Usage:
#   .\scripts\localforge.ps1 start|stop|status|benchmark|verify|review
#   .\scripts\localforge.ps1 task -Task frontend\TASK_hero.md
param(
  [Parameter(Position = 0)][string]$Cmd = "status",
  [Parameter(ValueFromRemainingArguments = $true)]$Rest
)
$s = $PSScriptRoot
switch ($Cmd.ToLower()) {
  "start"     { & "$s\start-runtime.ps1" @Rest }
  "stop"      { & "$s\stop-runtime.ps1" @Rest }
  "status"    { & "$s\status-runtime.ps1" @Rest }
  "benchmark" { & "$s\benchmark.ps1" @Rest }
  "task"      { & "$s\run-task.ps1" @Rest }
  "verify"    { & "$s\verify-frontend.ps1" @Rest }
  "review"    { & "$s\review-output.ps1" @Rest }
  default     { Write-Host "Usage: localforge.ps1 start|stop|status|benchmark|verify|review|task -Task <file>" }
}
