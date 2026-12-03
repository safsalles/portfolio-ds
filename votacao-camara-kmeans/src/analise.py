"""Funcoes da analise: k-means (cotovelo e silhueta) e arvore de decisao."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier

DATA = Path(__file__).resolve().parents[1] / "data"
V = [f"V{i}" for i in range(1, 196)]
SEMENTE = 0
N_INIT = 25


def carregar(data=DATA):
    df = pd.read_csv(Path(data) / "votacoes_2016.csv")
    return df.copy(), df[V].to_numpy(dtype=float)


def cotovelo_silhueta(X, kmax=25):
    linhas = []
    for k in range(1, kmax + 1):
        km = KMeans(k, n_init=N_INIT, random_state=SEMENTE).fit(X)
        sil = silhouette_score(X, km.labels_) if k > 1 else np.nan
        linhas.append({"k": k, "soma_variancia": km.inertia_, "silhueta": sil})
    return pd.DataFrame(linhas)


def agrupar(X, k):
    km = KMeans(k, n_init=N_INIT, random_state=SEMENTE).fit(X)
    # G1 = grupo maior, como no artigo
    ordem = np.argsort(-np.bincount(km.labels_))
    mapa = {antigo: novo for novo, antigo in enumerate(ordem)}
    return np.array([mapa[l] for l in km.labels_])


def composicao_partidos(partido, grupo):
    t = pd.crosstab(partido, grupo)
    t.columns = [f"G{c + 1}" for c in t.columns]
    t["total"] = t.sum(axis=1)
    return t


def arvore(X, y, min_folha=2):
    t = DecisionTreeClassifier(criterion="entropy", min_samples_leaf=min_folha, random_state=SEMENTE).fit(X, y)
    return t
