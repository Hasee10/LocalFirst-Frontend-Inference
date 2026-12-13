# Run the model benchmark harness (writes evidence/benchmarks/).
param([int]$Reps = 3)
. "$PSScriptRoot\env.ps1"
Set-Location $LF_ROOT
powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\start-runtime.ps1" | Out-Null
New-Item -ItemType Directory -Force -Path "evidence\benchmarks" | Out-Null
python benchmark\bench.py --reps $Reps
exit $LASTEXITCODE
