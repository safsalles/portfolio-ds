"""Pesos do público a partir do CSV de respostas do Google Forms.

Uso: py resultados.py respostas.csv

Cada pessoa compara gols com assistências e gols com defesa. Com gols valendo 1, o outro item vale 1/razão,
em que razão é quantas vezes gols pesa mais que ele. Como as duas comparações partem de gols, não há como
se contradizer. As respostas são agregadas pela média geométrica (Aczél e Saaty, 1983).
"""
import sys

import numpy as np
import pandas as pd

POSICOES = ["Atacante", "Ponta", "Meia atacante", "Volante", "Lateral", "Zagueiro"]
ITENS = ["Assistências", "Defesa"]
RAZAO = {"1º muito mais (7x)": 7, "1º bem mais (5x)": 5, "1º um pouco mais (3x)": 3, "Iguais": 1,
         "2º um pouco mais (3x)": 1 / 3, "2º bem mais (5x)": 1 / 5, "2º muito mais (7x)": 1 / 7}


def pesos(respostas):
    linhas = []
    for pos in POSICOES:
        r = respostas[[f"{pos} [Gols x {i}]" for i in ITENS]].dropna()
        razoes = r.apply(lambda col: col.map(RAZAO))
        assert not razoes.isna().any().any(), f"resposta fora da escala em {pos}"
        if razoes.empty:
            continue
        media = np.exp(np.log(razoes.to_numpy(float)).mean(axis=0))
        w = np.array([1.0, *(1 / media)])
        w /= w.sum()
        linhas.append({"posição": pos, "respostas": len(razoes), "Gols": w[0], "Assistências": w[1], "Defesa": w[2]})
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    t = pesos(pd.read_csv(sys.argv[1], encoding="utf-8-sig"))
    print(t.to_string(index=False, formatters={k: "{:.0%}".format for k in ["Gols", "Assistências", "Defesa"]}))
    t.to_csv("pesos_publico.csv", index=False, encoding="utf-8-sig")
