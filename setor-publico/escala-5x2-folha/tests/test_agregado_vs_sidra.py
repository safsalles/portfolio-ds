"""O agregado dos microdados (data/processado/horas_por_setor_AAAAT.csv) precisa
reproduzir a tabela 5434 do SIDRA/IBGE em cada um dos 7 trimestres (1º/2025 a 3º/2026): pessoas ocupadas por
grupamento de atividade, em mil pessoas. A referência está em tests/fixtures (offline).

Como refazer: scripts/baixar_sidra_ref.py e scripts/agregar_horas_pnadc.py (README do projeto)."""
import csv
import json
from collections import defaultdict

import pytest

from tests.conftest import PERIODOS, csv_agregado, exigir, sidra_json

COMO = "rode scripts/agregar_horas_pnadc.py sobre PNADC_042025.txt (ver specs/2026-12-10-escala-5x2-folha.md)"

# O SIDRA agrupa 08+09 numa categoria só e traz "Indústria de transformação" como
# subgrupo de "Indústria geral" (02), por isso não é comparada à parte.
SIDRA_PARA_CODIGOS = {
    "Agricultura": ["01"], "Indústria geral": ["02"], "Construção": ["03"], "Comércio": ["04"],
    "Transporte": ["05"], "Alojamento": ["06"], "Informação": ["07"],
    "Administração pública": ["08", "09"], "Outros serviços": ["10"],
    "Serviços domésticos": ["11"], "Atividades mal definidas": ["12"],
}


def _sidra(periodo):
    d = json.loads(sidra_json(periodo).read_text(encoding="utf-8"))["dados"][0]["resultados"]
    return {list(r["classificacoes"][0]["categoria"].values())[0]: int(list(r["series"][0]["serie"].values())[0])
            for r in d}


def _microdados(periodo):
    por_setor = defaultdict(float)
    for r in csv.DictReader(exigir(csv_agregado(periodo), COMO).open(encoding="utf-8")):
        por_setor[r["setor_vd4010"]] += float(r["pessoas"])
    return por_setor


def _valor_sidra(sidra, prefixo):
    achados = [v for k, v in sidra.items() if k.startswith(prefixo)]
    assert len(achados) == 1, prefixo
    return achados[0]


@pytest.mark.parametrize("periodo", PERIODOS)
@pytest.mark.parametrize("prefixo,codigos", list(SIDRA_PARA_CODIGOS.items()))
def test_total_por_setor_bate_com_o_sidra(periodo, prefixo, codigos):
    micro = _microdados(periodo)
    mil = sum(micro[c] for c in codigos) / 1000
    assert round(mil) == _valor_sidra(_sidra(periodo), prefixo)


@pytest.mark.parametrize("periodo", PERIODOS)
def test_total_de_ocupados_bate_com_o_sidra(periodo):
    assert round(sum(_microdados(periodo).values()) / 1000) == _sidra(periodo)["Total"]
