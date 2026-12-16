"""Mesmo cálculo da NT 123 do Ipea (fev/2026): média, por vínculo celetista, do aumento do custo da
hora ao ir para 40h. O Ipea acha 7,84% com a RAIS 2023; aqui, RAIS 2025 e jornadas até 44h."""
import pytest

from conftest import RAIZ, exigir
from src import custo


def test_custo_da_hora_perto_do_ipea():
    arq = exigir(RAIZ / "data" / "processado" / "rais_2025.csv", "py scripts/rodar_rais.py 2025")
    soma = n = 0
    for l in custo.ler_csv(arq):
        horas = int(l["horas_contratuais"])
        if l["ativo_3112"] == "1" and l["tipo_vinculo"] in custo.TIPOS_CLT and horas <= 44:
            v = int(l["vinculos"])
            n += v
            soma += v * max(horas / 40 - 1, 0)
    assert soma / n == pytest.approx(0.0776, abs=0.0001)
