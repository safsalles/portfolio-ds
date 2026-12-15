"""Totais mensais (R$ bilhões) dos arquivos de custo: os números que vão para o README."""
import pytest

from conftest import RAIZ, exigir
from src import custo

ESPERADO = {  # arquivo: {jornada: (contratar, hora_extra)}
    "custo_por_setor.csv": {42: (6.33, 11.08), 40: (13.30, 23.28)},
    "custo_por_setor_pnad.csv": {42: (4.33, 7.59), 40: (9.10, 15.93)},
    "custo_por_setor_vinculos.csv": {42: (7.04, 12.33), 40: (14.79, 25.88)},
    "custo_setor_publico.csv": {42: (0.46, 0.81), 40: (0.97, 1.69)},
}


@pytest.mark.parametrize("nome", ESPERADO)
def test_totais(nome):
    linhas = custo.ler_csv(exigir(RAIZ / "data" / "processado" / nome, "py scripts/calcular_custo.py"))
    for h, (contratar, hora_extra) in ESPERADO[nome].items():
        fase = [l for l in linhas if int(l["jornada_h"]) == h]
        assert sum(float(l["extra_contratar"]) for l in fase) / 1e9 == pytest.approx(contratar, abs=0.005)
        assert sum(float(l["extra_hora_extra"]) for l in fase) / 1e9 == pytest.approx(hora_extra, abs=0.005)
