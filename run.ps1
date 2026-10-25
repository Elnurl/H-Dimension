Set-Location $PSScriptRoot
$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (Test-Path $venvPy) {
    & $venvPy main.py @args
    exit $LASTEXITCODE
}
$py310 = "$env:LOCALAPPDATA\Programs\Python\Python310\python.exe"
if (Test-Path $py310) {
    & $py310 main.py @args
    exit $LASTEXITCODE
}
try {
    & py -3.10 main.py @args
    exit $LASTEXITCODE
} catch {
    Write-Error "SDA needs Python 3.10-3.13. Create .venv or install 3.10."
    Write-Host "  py -3.10 -m venv .venv"
    Write-Host "  .venv\Scripts\pip install -r requirements.txt"
    exit 1
}
