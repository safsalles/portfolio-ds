"""A tabela divisão CNAE -> grupamento da PNAD é única e cobre tudo o que aparece na RAIS e no CAGED."""
import csv

import pytest

from conftest import RAIZ, exigir
from src.rotulos import SETORES


def ler(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


TABELA = ler(RAIZ / "config" / "setores_cnae.csv")


def test_cada_divisao_tem_um_so_setor():
    divisoes = [l["cnae_divisao"] for l in TABELA]
    assert len(divisoes) == len(set(divisoes))


def test_todos_os_setores_da_pnad_aparecem():
    assert {l["setor_vd4010"] for l in TABELA} == set(SETORES)


@pytest.mark.parametrize("nome,como", [
    ("rais_2025.csv", "py scripts/rodar_rais.py 2025"),
    ("caged_202509-202608.csv", "py scripts/rodar_caged.py"),
])
def test_cobre_as_divisoes_da_base(nome, como):
    arq = exigir(RAIZ / "data" / "processado" / nome, como)
    faltam = {l["cnae_divisao"] for l in ler(arq)} - {l["cnae_divisao"] for l in TABELA}
    assert not faltam
