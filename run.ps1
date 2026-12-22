<#
Atlas Phase 1 slice, Windows PowerShell runner.
Usage:  .\run.ps1 setup | demo | eval | test | clean
#>
param([Parameter(Position=0)][ValidateSet("setup","demo","eval","scale","scale-noisy","bge","ablate","matrix","test","clean")][string]$Cmd = "demo")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = (Join-Path $PSScriptRoot "src")
$py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
$cfg = "configs/slice.toml"

function Need-Tesseract {
  if (-not (Get-Command tesseract -ErrorAction SilentlyContinue)) {
    $default = "C:\Program Files\Tesseract-OCR"
    if (Test-Path "$default\tesseract.exe") { $env:PATH = "$default;$env:PATH" }
    else { throw "tesseract not found. Install it (winget install UB-Mannheim.TesseractOCR), then reopen PowerShell." }
  }
}
function Build-Slice {
  Need-Tesseract
  & $py -m atlas --config $cfg gen-corpus | Out-Null
  & $py -m atlas --config $cfg ingest
}

switch ($Cmd) {
  "setup" { & $py -m pip install numpy Pillow fastapi uvicorn httpx pytest }
  "demo"  { Build-Slice; Write-Host "Viewer: http://127.0.0.1:8000"; & $py -m atlas --config $cfg serve }
  "eval"  { Build-Slice; & $py -m atlas --config $cfg eval --out artifacts/final; Write-Host "See artifacts\final\report.md" }
  "scale" { $cfg = "configs/scale.toml"; Build-Slice; & $py -m atlas --config $cfg eval --out artifacts/scale/baseline; Write-Host "See artifacts\scale\baseline\report.md" }
  "bge" { $cfg = "configs/scale_bge.toml"; Build-Slice; & $py -m atlas --config $cfg eval --out artifacts/scale_bge/baseline; Write-Host "See artifacts\scale_bge\baseline\report.md (the header must say encoder: fastembed:...)" }
  "scale-noisy" { $cfg = "configs/scale_noisy.toml"; Build-Slice; & $py -m atlas --config $cfg eval --out artifacts/scale_noisy/baseline; Write-Host "See artifacts\scale_noisy\baseline\report.md" }
  "ablate" { $cfg = "configs/scale.toml"; Build-Slice; & $py -m atlas --config $cfg ablate; Write-Host "See artifacts\scale\ablations\ablations.md" }
  "matrix" { $cfg = "configs/scale_visual.toml"; Need-Tesseract; & $py -m atlas --config $cfg gen-corpus | Out-Null; & $py -m atlas --config $cfg matrix; Write-Host "See artifacts\scale_visual\matrix\matrix.md" }
  "test"  { Need-Tesseract; & $py -m pytest -q }
  "clean" { & $py -m atlas --config $cfg clean }
}