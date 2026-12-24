"""Os números da abertura dos READMEs saem do mesmo 4-4-2 que o gráfico mostra."""
from pathlib import Path

import pytest

from comum.jogadores import build_scorer, load_dataset
from escalacao.cli import strongest_team
from escalacao.formacoes import PRESETS
from memga.busca import run_ga

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def times():
    dataset = load_dataset()
    scorer = build_scorer(dataset)
    vagas = PRESETS["4-4-2"]
    mem = run_ga(scorer, dataset.positions, vagas, 10, seed=0)
    tradicional = strongest_team(dataset, vagas, 10)
    return mem.score, scorer.rate(tradicional)[0], len(set(mem.team) & set(tradicional))


@pytest.mark.parametrize("arquivo, marca, virgula, comum", [
    ("README.md", "**Resposta:**", ",", "só têm {} jogadores em comum"),
    ("README.en.md", "**Answer:**", ".", "share only {} players"),
])
def test_abertura_bate_com_o_metodo(times, arquivo, marca, virgula, comum):
    nota, nota_tradicional, em_comum = times
    linhas = (RAIZ / arquivo).read_text(encoding="utf-8").splitlines()
    abertura = next(linha for linha in linhas if linha.startswith(marca))
    for valor in (nota, nota_tradicional):
        assert f"{valor:.2f}".replace(".", virgula) in abertura
    assert comum.format(em_comum) in abertura
