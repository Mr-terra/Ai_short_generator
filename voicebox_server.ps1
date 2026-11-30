# Set up (first run) and start the Voicebox backend server for this project.
# Usage: powershell -ExecutionPolicy Bypass -File voicebox_server.ps1
# Needs Python 3.12 (winget install -e --id Python.Python.3.12) and the voicebox/ submodule.
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

if (-not (Test-Path "voicebox\backend\requirements.txt")) {
    git submodule update --init voicebox
}
$venvPy = "voicebox\backend\venv\Scripts\python.exe"

if (-not (Test-Path $venvPy)) {
    & py -3.12 -c "import sys" 2>$null
    if ($LASTEXITCODE -ne 0) { Write-Host "[X] Python 3.12 not found: winget install -e --id Python.Python.3.12" -ForegroundColor Red; exit 1 }
    & py -3.12 -m venv voicebox\backend\venv
    & $venvPy -m pip install --upgrade pip --quiet

    $cuda = [bool](Get-Command nvidia-smi -ErrorAction SilentlyContinue)
    $index = if ($cuda) { "https://download.pytorch.org/whl/cu128" } else { "https://download.pytorch.org/whl/cpu" }
    & $venvPy -m pip install "torch>=2.10.0" "torchaudio>=2.10.0" --index-url $index
    if ($LASTEXITCODE -ne 0) { Write-Host "[X] PyTorch install failed" -ForegroundColor Red; exit 1 }

    # Filtered requirements: no LuxTTS (git deps) and no Japanese G2P (needs a C++ compiler).
    # OmniVoice / TADA (requirements-nodeps.txt) are never installed: their licences may block monetization.
    $req = Join-Path $env:TEMP "voicebox-requirements-filtered.txt"
    Get-Content voicebox\backend\requirements.txt |
        Where-Object { $_ -notmatch '^(linacodec|Zipvoice|--find-links)' } |
        ForEach-Object { $_ -replace '^misaki\[en,ja,zh\]', 'misaki[en,zh]' } |
        Set-Content -Encoding utf8 $req
    & $venvPy -m pip install -r $req
    if ($LASTEXITCODE -ne 0) { Write-Host "[X] Voicebox dependencies failed" -ForegroundColor Red; exit 1 }
    & $venvPy -m pip install git+https://github.com/QwenLM/Qwen3-TTS.git
    if ($LASTEXITCODE -ne 0) { Write-Host "[X] Qwen3-TTS install failed" -ForegroundColor Red; exit 1 }
}

$data = Join-Path $PSScriptRoot "cache\voicebox-data"
New-Item -ItemType Directory -Force $data | Out-Null
Write-Host "Starting Voicebox on http://127.0.0.1:17493 (API docs: /docs). Ctrl+C to stop." -ForegroundColor Green
Set-Location voicebox
& "backend\venv\Scripts\python.exe" -m backend.main --host 127.0.0.1 --port 17493 --data-dir $data
