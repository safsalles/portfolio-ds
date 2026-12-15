"""Gera data/processado/clt_44h_por_setor.csv a partir dos agregados da PNAD Contínua.
Uso: py calcular_clt_44h.py"""
import csv
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src.clt_44h import arquivos_pnadc, calcular  # noqa: E402
from src.rotulos import POSICOES, SETORES  # noqa: E402

res = calcular(arquivos_pnadc(RAIZ))
saida = RAIZ / "data" / "processado" / "clt_44h_por_setor.csv"
with open(saida, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["setor", "setor_nome", "posicao", "posicao_nome", "trimestres",
                "empregados_media", "com_44h_ou_mais_media", "parcela_44h_ou_mais"])
    for (s, p), v in sorted(res.items()):
        w.writerow([s, SETORES[s], p, POSICOES[p], v["trimestres"], round(v["total"]),
                    round(v["longa"]), round(v["longa"] / v["total"], 4)])
print("gravado", saida)
