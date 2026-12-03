"""Prepara data/votacoes_2016.csv a partir da planilha original do artigo.

Uso: py src/preparar_dados.py "<pasta com Resultados.xlsx>"
Remove os nomes dos deputados (fica so um id d1..d498, partido e o rotulo do artigo).
"""
import sys
from pathlib import Path

import pandas as pd

V = [f"V{i}" for i in range(1, 196)]


def preparar(pasta, saida):
    pasta, saida = Path(pasta), Path(saida)
    r = pd.read_excel(pasta / "Resultados.xlsx", sheet_name="DADOS")
    r.columns = ["nome", "id", "nome2", "partido"] + V
    k2 = pd.read_csv(pasta / "K2.csv")
    df = pd.DataFrame({"id": [f"d{i}" for i in range(1, len(r) + 1)], "partido": r["partido"].values})
    df = pd.concat([df, r[V].astype(int).reset_index(drop=True)], axis=1)
    df = df.assign(grupo_artigo=k2["K"].values)  # rotulo do K2.csv (mesma ordem)
    saida.mkdir(parents=True, exist_ok=True)
    df.to_csv(saida / "votacoes_2016.csv", index=False)
    v = pd.read_excel(pasta / "Resultados.xlsx", sheet_name="V", header=None).iloc[:, :2]
    v.columns = ["votacao", "descricao"]
    v.to_csv(saida / "votacoes_descricao.csv", index=False)
    print(df.shape, v.shape)


if __name__ == "__main__":
    preparar(sys.argv[1], Path(__file__).resolve().parents[1] / "data")

