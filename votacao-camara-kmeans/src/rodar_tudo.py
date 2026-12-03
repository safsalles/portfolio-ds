"""Refaz toda a analise e grava tabelas + resultados.json.

Uso: py src/rodar_tudo.py [pasta de saida]   (padrao: data/)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score
from sklearn.model_selection import cross_val_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analise as an  # noqa: E402


def figura(ck, caminho):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    ax[0].plot(ck.k, ck.soma_variancia, "o-", color="#2a6f97")
    ax[0].set(title="Cotovelo", xlabel="k (grupos)", ylabel="Soma da variância interna")
    ax[1].plot(ck.k[1:], ck.silhueta[1:], "o-", color="#c9503c")
    ax[1].set(title="Silhueta média", xlabel="k (grupos)", ylabel="Silhueta")
    for a in ax:
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(caminho, dpi=130)
    plt.close(fig)


def rodar(saida=an.DATA):
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    df, X = an.carregar()
    res = {}
    res["n_deputados"], res["n_votacoes"] = X.shape
    res["n_partidos"] = int(df.partido.nunique())

    ck = an.cotovelo_silhueta(X, 25)
    ck.to_csv(saida / "cotovelo_silhueta.csv", index=False)
    res["k_melhor_silhueta"] = int(ck.loc[ck.silhueta.idxmax(), "k"])
    res["silhueta_k2"] = float(ck.loc[ck.k == 2, "silhueta"].iloc[0])
    res["silhueta_k3"] = float(ck.loc[ck.k == 3, "silhueta"].iloc[0])
    res["soma_var_k1"] = float(ck.soma_variancia.iloc[0])
    res["soma_var_k2"] = float(ck.soma_variancia.iloc[1])
    res["soma_var_k3"] = float(ck.soma_variancia.iloc[2])

    g = an.agrupar(X, 2)
    df = df.assign(grupo=[f"G{x + 1}" for x in g])
    df[["id", "partido", "grupo", "grupo_artigo"]].to_csv(saida / "grupos_k2.csv", index=False)
    res["g1"] = int((g == 0).sum())
    res["g2"] = int((g == 1).sum())
    res["pct_g1"] = res["g1"] / len(g)
    res["pct_g2"] = res["g2"] / len(g)
    art = df.grupo_artigo.str[1:].astype(int).to_numpy() - 1
    res["g1_artigo"] = int((art == 0).sum())
    res["g2_artigo"] = int((art == 1).sum())
    res["concordancia_com_artigo"] = float((g == art).mean())
    res["ari_com_artigo"] = float(adjusted_rand_score(art, g))

    comp = an.composicao_partidos(df.partido, g)
    comp.to_csv(saida / "partidos_por_grupo.csv")
    res["partidos_em_um_so_grupo"] = int(((comp.G1 == 0) | (comp.G2 == 0)).sum())
    maj = comp[["G1", "G2"]].max(axis=1) / comp.total
    res["partidos_70_30"] = int((maj >= 0.7).sum())
    res["pct_deputados_no_grupo_majoritario_do_partido"] = float(comp[["G1", "G2"]].max(axis=1).sum() / comp.total.sum())

    t = an.arvore(X, g)
    pred = t.predict(X)
    res["arvore_acuracia"] = float((pred == g).mean())
    res["arvore_erros"] = int((pred != g).sum())
    res["arvore_folhas"] = int(t.get_n_leaves())
    imp = pd.Series(t.feature_importances_, index=an.V).sort_values(ascending=False)
    imp.head(15).rename("importancia").to_csv(saida / "arvore_votacoes_principais.csv")
    res["arvore_votacao_principal"] = imp.index[0]
    res["arvore_votacao_principal_imp"] = float(imp.iloc[0])
    usadas = [an.V[i] for i in sorted(set(t.tree_.feature[t.tree_.feature >= 0]))]
    res["arvore_n_votacoes_usadas"] = len(usadas)
    cv = cross_val_score(an.arvore(X, g), X, g, cv=10)
    res["arvore_acuracia_cv10"] = float(cv.mean())

    g25 = an.agrupar(X, 25)
    t25 = an.arvore(X, g25)
    res["arvore25_acuracia"] = float((t25.predict(X) == g25).mean())
    res["arvore25_erros"] = int((t25.predict(X) != g25).sum())

    figura(ck, saida / "cotovelo_silhueta.png")
    (saida / "resultados.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    out = rodar(sys.argv[1] if len(sys.argv) > 1 else an.DATA)
    print(json.dumps(out, indent=2, ensure_ascii=False))

