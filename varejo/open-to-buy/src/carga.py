"""Leitura do M5 (Walmart) e agregação em departamento x dia e departamento x mês.

O M5 traz vendas diárias por loja x item e o preço semanal. Aqui a receita de cada dia é
unidades x preço da semana (sem preço na semana = o item ainda não estava à venda, receita 0).
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

PROJ = Path(__file__).resolve().parent.parent
LOJA_ESTOQUE = PROJ.parent / "gestao-estoque-varejo" / "data" / "raw"
ARQUIVOS = ("sales_train_evaluation.csv", "calendar.csv", "sell_prices.csv")


def localizar_raw() -> Path:
    """Pasta com os CSVs do M5: variável M5_RAW, data/raw deste projeto ou a do projeto de ruptura."""
    candidatas = []
    if os.environ.get("M5_RAW"):
        candidatas.append(Path(os.environ["M5_RAW"]))
    candidatas += [PROJ / "data" / "raw", LOJA_ESTOQUE]
    for c in candidatas:
        if all((c / a).exists() for a in ARQUIVOS):
            return c
    raise FileNotFoundError(
        "M5 não encontrado. Rode `py src/baixar_m5.py` ou aponte M5_RAW para a pasta com "
        + ", ".join(ARQUIVOS)
    )


def _ler(raw: Path):
    """Vendas diárias, calendário e matriz de preço série x semana (NaN = sem preço na semana)."""
    raw = Path(raw)
    cab = pd.read_csv(raw / "sales_train_evaluation.csv", nrows=0).columns
    dcols = [c for c in cab if c.startswith("d_")]
    tipos = {c: "int16" for c in dcols}
    vendas = pd.read_csv(raw / "sales_train_evaluation.csv", dtype=tipos)

    cal = pd.read_csv(raw / "calendar.csv", usecols=["d", "date", "wm_yr_wk"])
    cal = cal[cal["d"].isin(dcols)].copy()
    cal["d"] = pd.Categorical(cal["d"], categories=dcols, ordered=True)
    cal = cal.sort_values("d").reset_index(drop=True)
    cal["date"] = pd.to_datetime(cal["date"])
    semanas = np.sort(cal["wm_yr_wk"].unique())
    col_semana = {w: i for i, w in enumerate(semanas)}
    dia_semana = cal["wm_yr_wk"].map(col_semana).to_numpy()

    # matriz de preço série x semana
    pr = pd.read_csv(raw / "sell_prices.csv", dtype={"wm_yr_wk": "int32", "sell_price": "float32"})
    chave_vendas = pd.MultiIndex.from_arrays([vendas["store_id"], vendas["item_id"]])
    chave_preco = pd.MultiIndex.from_arrays([pr["store_id"], pr["item_id"]])
    linhas = chave_vendas.get_indexer(chave_preco)
    col = pr["wm_yr_wk"].map(col_semana)  # semanas fora das vendas (período de avaliação) viram NaN
    ok = (linhas >= 0) & col.notna().to_numpy()
    preco = np.full((len(vendas), len(semanas)), np.nan, dtype=np.float32)
    preco[linhas[ok], col[ok].to_numpy().astype(int)] = pr.loc[ok, "sell_price"].to_numpy()

    return vendas, dcols, cal, semanas, dia_semana, preco


def diario_por_departamento(raw: Path, passo: int = 250) -> pd.DataFrame:
    """Unidades e receita por departamento e dia (todas as lojas somadas)."""
    vendas, dcols, cal, semanas, dia_semana, preco = _ler(Path(raw))

    depts = np.array(sorted(vendas["dept_id"].unique()))
    onehot = (vendas["dept_id"].to_numpy()[None, :] == depts[:, None]).astype(np.float64)
    u = vendas[dcols].to_numpy()

    n_dias = len(dcols)
    unid = np.zeros((len(depts), n_dias))
    rec = np.zeros((len(depts), n_dias))
    for ini in range(0, n_dias, passo):
        fim = min(ini + passo, n_dias)
        q = u[:, ini:fim].astype(np.float64)
        p = preco[:, dia_semana[ini:fim]]
        r = np.nan_to_num(q * p, nan=0.0)
        unid[:, ini:fim] = onehot @ q
        rec[:, ini:fim] = onehot @ r

    longo = pd.DataFrame({
        "dept_id": np.repeat(depts, n_dias),
        "data": np.tile(cal["date"].to_numpy(), len(depts)),
        "unidades": unid.ravel(),
        "receita": rec.ravel(),
    })
    longo["cat_id"] = longo["dept_id"].str.rsplit("_", n=1).str[0]
    return longo


def mensal(diario: pd.DataFrame) -> pd.DataFrame:
    """Soma por departamento e mês, mantendo só meses completos (todos os dias do mês na base)."""
    d = diario.copy()
    d["mes"] = pd.to_datetime(d["data"]).dt.to_period("M")
    g = d.groupby(["cat_id", "dept_id", "mes"], as_index=False).agg(
        unidades=("unidades", "sum"), receita=("receita", "sum"), dias=("data", "nunique")
    )
    g = g[g["dias"] == g["mes"].dt.days_in_month].drop(columns="dias").reset_index(drop=True)
    g["preco_medio"] = g["receita"] / g["unidades"]
    return g


def semanal(raw: Path) -> dict:
    """Painel semanal série (loja x item) x semana: unidades e preço, só semanas completas (7 dias na base).

    Devolve arrays alinhados: q (S, W) int32, p (S, W) float32 (NaN sem preço) e os rótulos das séries.
    """
    vendas, dcols, cal, semanas, dia_semana, preco = _ler(Path(raw))
    dias = np.bincount(dia_semana, minlength=len(semanas))
    inicios = np.r_[0, np.flatnonzero(np.diff(dia_semana)) + 1]
    q = np.add.reduceat(vendas[dcols].to_numpy(), inicios, axis=1, dtype=np.int32)
    completas = dias == 7
    return {
        "q": q[:, completas],
        "p": preco[:, completas],
        "semanas": semanas[completas],
        "dept_id": vendas["dept_id"].to_numpy(),
        "cat_id": vendas["cat_id"].to_numpy(),
        "item_id": vendas["item_id"].to_numpy(),
        "loja_id": vendas["store_id"].to_numpy(),
        "estado_id": vendas["state_id"].to_numpy(),
    }
