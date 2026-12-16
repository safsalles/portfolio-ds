"""O total de vínculos ativos em 31/12/2025 tem de ser o divulgado pelo MTE (Agência Gov, 13/05/2026)."""
import csv

from conftest import RAIZ, exigir

TOTAL_OFICIAL_2025 = 59_970_945


def test_ativos_3112_batem_com_total_oficial():
    arq = RAIZ / "data" / "processado" / "rais_2025.csv"
    exigir(arq, "py scripts/rodar_rais.py 2025")
    with open(arq, encoding="utf-8", newline="") as f:
        total = sum(int(l["vinculos"]) for l in csv.DictReader(f) if l["ativo_3112"] == "1")
    assert total == TOTAL_OFICIAL_2025
