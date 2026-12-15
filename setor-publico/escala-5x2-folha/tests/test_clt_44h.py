"""Empregados com carteira e jornada de 44h ou mais: lógica (com mini-dados) e coerência
com os agregados reais da PNAD (pulado se data/ não existir)."""
import csv

import pytest

from src.clt_44h import arquivos_pnadc, calcular
from tests.conftest import RAIZ, exigir

CAB = ["ano", "tri", "setor_vd4010", "posicao_vd4009", "faixa_horas", "pessoas", "n_amostra"]


def _csv(caminho, linhas):
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CAB)
        w.writerows(linhas)
    return caminho


def test_media_dos_trimestres_e_filtro_de_posicao(tmp_path):
    a = _csv(tmp_path / "a.csv", [
        ("2025", "1", "04", "01", "44", 100, 5), ("2025", "1", "04", "01", "40", 300, 9),
        ("2025", "1", "04", "09", "44", 999, 5),  # conta própria: fora
    ])
    b = _csv(tmp_path / "b.csv", [
        ("2025", "2", "04", "01", "49+", 200, 5), ("2025", "2", "04", "01", "1-39", 200, 5),
    ])
    r = calcular([a, b])
    assert list(r) == [("04", "01")]
    assert r[("04", "01")] == {"total": 400.0, "longa": 150.0, "trimestres": 2}


def test_setor_ausente_num_trimestre_conta_como_zero(tmp_path):
    a = _csv(tmp_path / "a.csv", [("2025", "1", "12", "03", "44", 100, 1), ("2025", "1", "04", "01", "40", 50, 1)])
    b = _csv(tmp_path / "b.csv", [("2025", "2", "04", "01", "40", 50, 1)])  # setor 12 não aparece
    assert calcular([a, b])[("12", "03")] == {"total": 50.0, "longa": 50.0, "trimestres": 2}


def test_faixa_45_48_conta_como_44_ou_mais(tmp_path):
    a = _csv(tmp_path / "a.csv", [("2025", "1", "02", "01", "45-48", 10, 1), ("2025", "1", "02", "01", "41-43", 10, 1)])
    assert calcular([a])[("02", "01")]["longa"] == 10.0


def test_dados_reais_sao_coerentes():
    arqs = arquivos_pnadc(RAIZ)
    if len(arqs) != 7:
        pytest.skip("rode scripts/rodar_trimestres.py para ter os 7 trimestres")
    r = calcular(arqs)
    assert all(v["trimestres"] == 7 for v in r.values())
    assert all(0 <= v["longa"] <= v["total"] for v in r.values())
    assert sum(v["total"] for v in r.values()) > 30e6  # ordem de grandeza dos empregados CLT
