# Review the most recent LocalForge agent run (report + diffs + evidence location).
$root = if ($env:LF_ROOT) { $env:LF_ROOT } else { Split-Path $PSScriptRoot -Parent }
$runsDir = Join-Path $root "evidence\agent_runs"
$runs = Get-ChildItem $runsDir -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending
if (-not $runs) { Write-Host "No agent runs yet ($runsDir empty)."; return }
$latest = $runs[0]
Write-Host "Latest agent run: $($latest.FullName)"
$rep = Join-Path $latest.FullName "run_report.json"
if (Test-Path $rep) {
  $j = Get-Content $rep -Raw | ConvertFrom-Json
  Write-Host "result   = $($j.result)"
  Write-Host "elapsed  = $($j.elapsed_s) s"
  Write-Host "baseline = $($j.baseline_sha)"
  if ($j.rolled_back_to) { Write-Host "ROLLED BACK TO = $($j.rolled_back_to)" }
  Write-Host "attempts:"
  foreach ($a in $j.attempts) {
    $vp = if ($a.validation) { ($a.validation | ForEach-Object { if ($_.ok) {'OK'} else {'FAIL'} }) -join ',' } else { '' }
    Write-Host ("  - {0}: ops=[{1}] validation=[{2}]" -f $a.kind, ($a.ops -join ', '), $vp)
  }
}
Write-Host "diffs:"
Get-ChildItem $latest.FullName -Filter "diffs_*.txt" -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "  $($_.Name)" }
Write-Host "inference evidence:"
Get-ChildItem $latest.FullName -Filter "infer_*.json" -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "  $($_.Name)" }
