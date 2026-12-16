"""Empregados com carteira assinada (alvo direto do 5x2) e quantos fazem 44h ou mais, por setor.

Posições da PNAD (VD4009) consideradas: 01 privado com carteira, 03 doméstico com carteira,
05 público com carteira. Resultado = média simples dos trimestres lidos.
"""
import csv
import glob
from collections import defaultdict

POSICOES_CLT = ("01", "03", "05")
FAIXAS_44_OU_MAIS = ("44", "45-48", "49+")


def calcular(arquivos):
    """Retorna {(setor, posicao): {'total': média, 'longa': média, 'trimestres': n}}."""
    soma = defaultdict(lambda: [0.0, 0.0])
    todos = set()  # trimestres lidos; célula ausente num trimestre conta como zero
    for arq in arquivos:
        for r in csv.DictReader(open(arq, encoding="utf-8")):
            todos.add((r["ano"], r["tri"]))
            if r["posicao_vd4009"] not in POSICOES_CLT:
                continue
            k = (r["setor_vd4010"], r["posicao_vd4009"])
            p = float(r["pessoas"])
            soma[k][0] += p
            if r["faixa_horas"] in FAIXAS_44_OU_MAIS:
                soma[k][1] += p
    n = len(todos)
    return {k: {"total": v[0] / n, "longa": v[1] / n, "trimestres": n} for k, v in soma.items()}


def arquivos_pnadc(raiz):
    return sorted(glob.glob(str(raiz / "data" / "processado" / "horas_por_setor_*.csv")))
