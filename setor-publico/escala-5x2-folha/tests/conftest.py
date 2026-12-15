"""Caminhos e atalhos dos testes. Testes que dependem de dados baixados (pasta data/,
ignorada pelo git) são pulados com a instrução de como obtê-los, em vez de falhar."""
import pathlib

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
# Períodos do SIDRA (AAAATT, TT = trimestre) de 1º/2025 a 3º/2026 (7 trimestres)
PERIODOS = ["202501", "202502", "202503", "202504", "202601", "202602", "202603"]


def csv_agregado(periodo):
    return RAIZ / "data" / "processado" / f"horas_por_setor_{periodo[:4]}T{int(periodo[4:])}.csv"


def sidra_json(periodo):
    return RAIZ / "tests" / "fixtures" / f"sidra_5434_{periodo}.json"


DICIONARIO_XLS = (RAIZ / "data" / "pnadc" / "doc" / "extraido"
                  / "dicionario_PNADC_microdados_trimestral.xls")
LAYOUT_INPUT = (RAIZ / "data" / "pnadc" / "doc" / "extraido"
                / "input_PNADC_trimestral.txt")


def exigir(caminho, como_obter):
    if not caminho.exists():
        pytest.skip(f"falta {caminho.name}: {como_obter}")
    return caminho
