"""Leitura do M5 em arrays numpy."""
import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class DadosM5:
    item_id: np.ndarray
    dept_id: np.ndarray
    cat_id: np.ndarray
    loja_id: np.ndarray
    estado_id: np.ndarray
    vendas: np.ndarray   # int16 (S, D)
    preco: np.ndarray    # float32 (S, D), NaN sem preço
    datas: np.ndarray    # datetime64[D] (D,)


def carregar(raw_dir: Path) -> DadosM5:
    raw_dir = Path(raw_dir)
    ids, itens, depts, cats, lojas, estados, linhas = [], [], [], [], [], [], []
    with open(raw_dir / "sales_train_evaluation.csv", newline="") as f:
        leitor = csv.reader(f)
        cab = next(leitor)
        n_dias = len(cab) - 6
        for r in leitor:
            itens.append(r[1]); depts.append(r[2]); cats.append(r[3])
            lojas.append(r[4]); estados.append(r[5])
            linhas.append(np.array(r[6:], dtype=np.int16))
    vendas = np.vstack(linhas)

    datas, semanas = [], []
    with open(raw_dir / "calendar.csv", newline="") as f:
        for r in csv.DictReader(f):
            if len(datas) < n_dias:
                datas.append(r["date"])
                semanas.append(int(r["wm_yr_wk"]))
    datas = np.array(datas, dtype="datetime64[D]")
    semanas = np.array(semanas)
    semana_idx = {w: i for i, w in enumerate(sorted(set(semanas)))}
    dia_semana = np.array([semana_idx[w] for w in semanas])

    chave = {(l, i): k for k, (l, i) in enumerate(zip(lojas, itens))}
    preco_sem = np.full((len(itens), len(semana_idx)), np.nan, dtype=np.float32)
    with open(raw_dir / "sell_prices.csv", newline="") as f:
        leitor = csv.reader(f)
        next(leitor)
        for loja, item, wk, p in leitor:
            k = chave.get((loja, item))
            j = semana_idx.get(int(wk))
            if k is not None and j is not None:
                preco_sem[k, j] = float(p)
    preco = preco_sem[:, dia_semana]

    return DadosM5(np.array(itens), np.array(depts), np.array(cats), np.array(lojas),
                   np.array(estados), vendas, preco, datas)
