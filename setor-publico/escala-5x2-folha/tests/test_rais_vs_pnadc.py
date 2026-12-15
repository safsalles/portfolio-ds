"""Validação cruzada da RAIS 2025 contra a PNAD Contínua (média dos 7 trimestres).

Não há total oficial da RAIS à mão, então a conferência é de ordem de grandeza entre duas
fontes independentes. Não devem bater exato, por razões conhecidas:
  - a RAIS conta vínculos em 31/12 (uma pessoa com 2 empregos conta 2x); a PNAD conta pessoas
    pelo trabalho principal, em média de trimestres;
  - a RAIS inclui aprendizes, contratos intermitentes e vínculos de menos de um mês.
Por isso a RAIS deve ficar um pouco ACIMA da PNAD. Faixa aceita: de 0,9x a 1,25x.

Grupos RAIS (layout RAIS 2020, Tipo Vínculo): CLT = 10,15,20,25,60,65,70,75;
estatutário = 30,31,35. PNAD: CLT = posições 01+03+05; estatutário = posição 07.
"""
import csv
from collections import defaultdict

import pytest

from src.clt_44h import arquivos_pnadc
from tests.conftest import RAIZ, exigir

COMO = "rode scripts/rodar_rais.py 2025 e scripts/rodar_trimestres.py (ver specs/2026-12-10-escala-5x2-folha.md)"
RAIS_CLT = {"10", "15", "20", "25", "60", "65", "70", "75"}
RAIS_ESTATUTARIO = {"30", "31", "35"}


def _rais(tipos):
    arq = exigir(RAIZ / "data" / "processado" / "rais_2025.csv", COMO)
    return sum(int(r["vinculos"]) for r in csv.DictReader(arq.open(encoding="utf-8"))
               if r["ativo_3112"] == "1" and r["tipo_vinculo"] in tipos)


def _pnadc(posicoes):
    arqs = arquivos_pnadc(RAIZ)
    if len(arqs) != 7:
        pytest.skip(COMO)
    soma = 0.0
    for a in arqs:
        soma += sum(float(r["pessoas"]) for r in csv.DictReader(open(a, encoding="utf-8"))
                    if r["posicao_vd4009"] in posicoes)
    return soma / len(arqs)


def test_clt_da_rais_fica_proximo_dos_empregados_com_carteira_da_pnad():
    razao = _rais(RAIS_CLT) / _pnadc({"01", "03", "05"})
    assert 0.9 <= razao <= 1.25, razao


def test_estatutarios_da_rais_ficam_proximos_dos_servidores_da_pnad():
    razao = _rais(RAIS_ESTATUTARIO) / _pnadc({"07"})
    assert 0.9 <= razao <= 1.25, razao
