"""Elasticidade-preço da demanda por categoria (log-log, efeitos fixos de produto e de mês).

Dado observacional: a estimativa descreve a associação entre variações de preço de um mesmo
produto e a quantidade vendida, controlando tendência e sazonalidade comuns (mês). Não prova causa.
"""
import numpy as np
import pandas as pd

def _mqo_cluster(X: np.ndarray, y: np.ndarray, grupos: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Mínimos quadrados com erro-padrão robusto por grupo (cluster), com correção de amostra pequena."""
    n, k = X.shape
    bread = np.linalg.pinv(X.T @ X)
    beta = bread @ X.T @ y
    u = y - X @ beta
    meat = np.zeros((k, k))
    for g in np.unique(grupos):
        s_g = X[grupos == g].T @ u[grupos == g]
        meat += np.outer(s_g, s_g)
    n_g = len(np.unique(grupos))
    corr = (n_g / (n_g - 1)) * ((n - 1) / (n - k)) if n_g > 1 and n > k else 1.0
    var = np.diag(bread @ meat @ bread) * corr
    # as colunas de mês podem ser quase colineares e dar variância -1e-20; o que importa é a do preço
    return beta, np.sqrt(np.maximum(var, 0.0))


MIN_MESES = 3
MIN_PRODUTOS = 30
MIN_OBS = 150


def painel_produto_mes(base: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por produto e mês: quantidade vendida e preço médio."""
    return (base.groupby(["categoria", "product_id", "mes"], as_index=False)
                .agg(qtd=("order_id", "size"), preco=("receita", "mean")))


def elasticidade_categoria(p: pd.DataFrame, min_meses: int = MIN_MESES) -> dict | None:
    """p: colunas product_id, mes, qtd, preco. Devolve None se faltar dado para estimar."""
    p = p[p["qtd"] > 0].copy()
    n_meses = p.groupby("product_id")["mes"].transform("nunique")
    p = p[n_meses >= min_meses]
    if p.empty:
        return None
    p["y"] = np.log(p["qtd"])
    p["x"] = np.log(p["preco"])
    X = pd.concat([p[["x"]], pd.get_dummies(p["mes"], prefix="m", drop_first=True, dtype=float)], axis=1)
    cols = X.columns
    # efeito fixo de produto: tira a média de cada produto de y e de todos os regressores
    g = p["product_id"]
    Xd = X - X.groupby(g).transform("mean")
    yd = p["y"] - p["y"].groupby(g).transform("mean")
    if Xd["x"].abs().sum() == 0:
        return None
    keep = [c for c in cols if c == "x" or Xd[c].abs().sum() > 0]
    beta, se_all = _mqo_cluster(Xd[keep].to_numpy(), yd.to_numpy(), pd.factorize(g)[0])
    i = keep.index("x")
    b, se = float(beta[i]), float(se_all[i])
    return {"elasticidade": b, "erro_padrao": se, "ic_inf": b - 1.96 * se, "ic_sup": b + 1.96 * se,
            "produtos": int(g.nunique()), "observacoes": int(len(p))}


def elasticidades(painel: pd.DataFrame, min_produtos: int = MIN_PRODUTOS,
                  min_obs: int = MIN_OBS) -> pd.DataFrame:
    """Elasticidade por categoria, só onde há produtos e observações suficientes."""
    linhas = []
    for cat, p in painel.groupby("categoria"):
        r = elasticidade_categoria(p)
        if r and r["produtos"] >= min_produtos and r["observacoes"] >= min_obs:
            linhas.append({"categoria": cat, **r})
    cols = ["categoria", "elasticidade", "erro_padrao", "ic_inf", "ic_sup", "produtos", "observacoes"]
    out = pd.DataFrame(linhas, columns=cols)
    out["significativa"] = (out["ic_inf"] > 0) | (out["ic_sup"] < 0)
    return out.sort_values("elasticidade").reset_index(drop=True)
