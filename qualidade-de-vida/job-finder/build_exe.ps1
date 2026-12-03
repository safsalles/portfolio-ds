# Gera dist\JobFinder\JobFinder.exe (pasta, não arquivo único: o Chromium é grande
# e a versão em pasta abre muito mais rápido). Rode de dentro de job-finder\.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python -m pip install -r requirements-app.txt
# 0 = guarda o Chromium dentro do pacote do Playwright, para ir junto no .exe.
$env:PLAYWRIGHT_BROWSERS_PATH = "0"
python -m playwright install chromium
python -m PyInstaller --noconfirm job_finder_app.spec

Write-Host "Pronto: dist\JobFinder\JobFinder.exe"
