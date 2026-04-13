$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Виртуальное окружение не найдено. Создаю .venv..."
    python -m venv ".venv"
}

$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

Write-Host "Устанавливаю/проверяю зависимости..."
& $venvPython -m pip install -r "requirements.txt"

Write-Host "Запускаю бота..."
& $venvPython "main.py"
