# LocalForge process-scoped environment.
# Dot-source this (". .\env.ps1") — it sets $env:* for THIS PowerShell process only.
# It never calls [Environment]::SetEnvironmentVariable, so machine/user env vars are untouched.

# Portable root: env override, else the parent of scripts/ (this file's directory).
if ($env:LF_ROOT) { $LF_ROOT = $env:LF_ROOT } else { $LF_ROOT = Split-Path $PSScriptRoot -Parent }
$LF_BIN     = Join-Path $LF_ROOT "runtime\ollama\ollama.exe"
# Per-workstation override (written by scripts/setup.py --ollama-bin): reuse an existing Ollama binary
# instead of a copied runtime. Only the binary is shared; models, host/port and all OLLAMA_* settings
# below stay process-scoped and LocalForge-specific. Global Ollama settings are never changed.
$LF_LOCAL_CFG = Join-Path $LF_ROOT "config\local.json"
if (Test-Path $LF_LOCAL_CFG) {
  try { $lc = Get-Content $LF_LOCAL_CFG -Raw | ConvertFrom-Json; if ($lc.ollama_bin) { $LF_BIN = $lc.ollama_bin } } catch {}
}
if ($env:LF_OLLAMA_BIN) { $LF_BIN = $env:LF_OLLAMA_BIN }
$LF_MODELS  = Join-Path $LF_ROOT "models"
$LF_TMP     = Join-Path $LF_ROOT "runtime\tmp"
$LF_LOG     = Join-Path $LF_ROOT "runtime\server.log"
$LF_PIDFILE = Join-Path $LF_ROOT "runtime\server.pid"
$LF_HOST    = "127.0.0.1:11435"
$LF_BASEURL = "http://127.0.0.1:11435"

New-Item -ItemType Directory -Force -Path $LF_MODELS, $LF_TMP | Out-Null

$env:OLLAMA_MODELS            = $LF_MODELS
$env:OLLAMA_HOST              = $LF_HOST
$env:OLLAMA_NO_CLOUD          = "1"
$env:OLLAMA_NUM_PARALLEL      = "1"
$env:OLLAMA_MAX_LOADED_MODELS = "1"
$env:OLLAMA_KEEP_ALIVE        = "5m"
# Keep all temp/scratch off the critically-low C: drive.
$env:TMP  = $LF_TMP
$env:TEMP = $LF_TMP
