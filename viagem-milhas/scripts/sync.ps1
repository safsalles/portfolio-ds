# Sincroniza com o repositorio privado dos avisos, se ele existir ao lado deste projeto (..\verificador-privado).
# Recebe o historico que a nuvem gravou e envia a configuracao e as anotacoes feitas aqui.
$root = Split-Path -Parent $PSScriptRoot
$private = Join-Path (Split-Path -Parent $root) "verificador-privado"
if (-not (Test-Path (Join-Path $private ".git"))) { exit 0 }

git -C $private pull --quiet --rebase
if ($LASTEXITCODE -ne 0) {
    Write-Host "Aviso: nao consegui baixar os dados da nuvem. Abrindo com o que ja esta no computador."
    exit 1
}
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }
$env:PYTHONPATH = Join-Path $root "src"
& $python -m verificador.sync $private $root
if ($LASTEXITCODE -ne 0) { exit 1 }

git -C $private add -A
git -C $private diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git -C $private commit --quiet -m "dados enviados pelo computador"
    git -C $private push --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Aviso: nao consegui enviar suas anotacoes para a nuvem. Tento de novo na proxima abertura."
        exit 1
    }
}
exit 0
