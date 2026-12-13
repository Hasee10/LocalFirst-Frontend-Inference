# LocalForge workstation setup (thin wrapper). All logic lives in scripts/setup.py; see docs/QUICKSTART.md.
# Example: .\scripts\setup.ps1 --ollama-bin "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" --copy-model-from D:\models
$root = Split-Path $PSScriptRoot -Parent
& python (Join-Path $PSScriptRoot "setup.py") --root $root @args
exit $LASTEXITCODE
