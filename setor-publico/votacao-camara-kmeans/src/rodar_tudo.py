"""Refaz toda a analise e grava tabelas + resultados.json.

Uso: py src/rodar_tudo.py [pasta de saida]   (padrao: data/)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import cross_val_score
from sklearn.tree import export_text

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analise as an  # noqa: E402


def figura(ck, caminho, en=False):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    ax[0].plot(ck.k, ck.soma_variancia, "o-", color="#2a6f97")
    grupos = "k (groups)" if en else "k (grupos)"
    ax[0].set(title="Elbow" if en else "Cotovelo", xlabel=grupos,
              ylabel="Within-cluster variance" if en else "Soma da variância interna")
    ax[1].plot(ck.k[1:], ck.silhueta[1:], "o-", color="#c9503c")
    ax[1].set(title="Mean silhouette" if en else "Silhueta média", xlabel=grupos,
              ylabel="Silhouette" if en else "Silhueta")
    for a in ax:
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(caminho, dpi=130)
    plt.close(fig)


def figura_partidos(comp, caminho, en=False):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    c = comp.sort_values("total")
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.barh(c.index, c.G1, color="#2a6f97", label="G1")
    ax.barh(c.index, c.G2, left=c.G1, color="#c9503c", label="G2")
    ax.set(xlabel="deputies" if en else "deputados",
           title="Deputies from each party, by group" if en else "Deputados de cada partido por grupo")
    ax.legend()
    fig.tight_layout()
    fig.savefig(caminho, dpi=130)
    plt.close(fig)


def figura_arvore(t, caminho):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.tree import plot_tree

    fig, ax = plt.subplots(figsize=(13, 6))
    plot_tree(t, feature_names=an.V, class_names=["G1", "G2"], filled=True, impurity=False,
              proportion=False, rounded=True, fontsize=8, ax=ax)
    fig.tight_layout()
    fig.savefig(caminho, dpi=130)
    plt.close(fig)


def rodar(saida=an.DATA):
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    df, X = an.carregar()
    desc = pd.read_csv(an.DATA / "votacoes_descricao.csv").set_index("votacao").descricao
    res = {}
    res["n_deputados"], res["n_votacoes"] = X.shape
    res["n_partidos"] = int(df.partido.nunique())
    res["pct_sim_geral"] = float(X.mean())

    # 1. quantos grupos
    ck = an.cotovelo_silhueta(X, 25)
    ck.to_csv(saida / "cotovelo_silhueta.csv", index=False)
    figura(ck, saida / "cotovelo_silhueta.png")
    figura(ck, saida / "cotovelo_silhueta_en.png", en=True)
    res["k_melhor_silhueta"] = int(ck.loc[ck.silhueta.idxmax(), "k"])
    res["silhueta_k2"] = float(ck.loc[ck.k == 2, "silhueta"].iloc[0])
    res["silhueta_k3"] = float(ck.loc[ck.k == 3, "silhueta"].iloc[0])
    res["soma_var_k1"] = float(ck.soma_variancia.iloc[0])
    res["soma_var_k2"] = float(ck.soma_variancia.iloc[1])

    # 2. os dois grupos e os partidos
    g = an.agrupar(X, 2)
    df = df.assign(grupo=[f"G{x + 1}" for x in g])
    df[["id", "partido", "grupo"]].to_csv(saida / "grupos_k2.csv", index=False)
    res["g1"] = int((g == 0).sum())
    res["g2"] = int((g == 1).sum())
    res["pct_g1"] = res["g1"] / len(g)
    res["pct_g2"] = res["g2"] / len(g)
    res["pct_sim_g1"] = float(X[g == 0].mean())
    res["pct_sim_g2"] = float(X[g == 1].mean())

    comp = an.composicao_partidos(df.partido, g)
    comp.to_csv(saida / "partidos_por_grupo.csv")
    figura_partidos(comp, saida / "partidos_por_grupo.png")
    figura_partidos(comp, saida / "partidos_por_grupo_en.png", en=True)
    res["partidos_em_um_so_grupo"] = int(((comp.G1 == 0) | (comp.G2 == 0)).sum())
    res["pct_deputados_no_grupo_majoritario_do_partido"] = float(
        comp[["G1", "G2"]].max(axis=1).sum() / comp.total.sum())
    res["pt_g2"] = int(comp.loc["PT", "G2"])
    res["pt_total"] = int(comp.loc["PT", "total"])
    res["pmdb_g1"] = int(comp.loc["PMDB", "G1"])
    res["pmdb_total"] = int(comp.loc["PMDB", "total"])
    # partidos mais divididos (menor parcela do grupo majoritario, com 5+ deputados)
    grandes = comp[comp.total >= 5].copy()
    grandes["pct_maioria"] = grandes[["G1", "G2"]].max(axis=1) / grandes.total
    div = grandes.sort_values("pct_maioria").iloc[0]
    res["partido_mais_dividido"] = div.name
    res["partido_mais_dividido_pct"] = float(div.pct_maioria)

    # 3. o que separa os grupos: diferenca de adesao por votacao
    sim1, sim2 = X[g == 0].mean(0), X[g == 1].mean(0)
    t = an.arvore(X, g)
    imp = pd.Series(t.feature_importances_, index=an.V)
    tab = pd.DataFrame({"votacao": an.V, "descricao": [desc[v] for v in an.V],
                        "pct_sim_G1": sim1, "pct_sim_G2": sim2,
                        "diferenca": np.abs(sim1 - sim2), "importancia_arvore": imp.values})
    tab.sort_values("diferenca", ascending=False).to_csv(saida / "votacoes_que_separam.csv", index=False)
    tab[tab.importancia_arvore > 0].sort_values("importancia_arvore", ascending=False).to_csv(
        saida / "arvore_votacoes_principais.csv", index=False)
    res["votacoes_diferenca_maior_50pp"] = int((tab.diferenca > 0.5).sum())
    res["votacoes_diferenca_menor_10pp"] = int((tab.diferenca < 0.1).sum())
    res["votacoes_sim_menor_10pct"] = int((X.mean(0) < 0.1).sum())

    # 4. arvore de decisao
    pred = t.predict(X)
    res["arvore_acuracia"] = float((pred == g).mean())
    res["arvore_erros"] = int((pred != g).sum())
    res["arvore_folhas"] = int(t.get_n_leaves())
    res["arvore_n_votacoes_usadas"] = int(len(set(t.tree_.feature[t.tree_.feature >= 0])))
    top = imp.sort_values(ascending=False)
    res["arvore_votacao_principal"] = top.index[0]
    res["arvore_votacao_principal_imp"] = float(top.iloc[0])
    i85 = an.V.index(top.index[0])
    res["v_principal_sim_g1"] = float(sim1[i85])
    res["v_principal_sim_g2"] = float(sim2[i85])
    # quem diverge do que a regra principal preveria
    segue = (X[:, i85] == 1) == (g == 0)
    res["pct_segue_regra_principal"] = float(segue.mean())
    (saida / "arvore_regras.txt").write_text(export_text(t, feature_names=an.V), encoding="utf-8")
    figura_arvore(t, saida / "arvore.png")
    res["arvore_acuracia_cv10"] = float(cross_val_score(an.arvore(X, g), X, g, cv=10).mean())

    g25 = an.agrupar(X, 25)
    t25 = an.arvore(X, g25)
    res["arvore25_acuracia"] = float((t25.predict(X) == g25).mean())
    res["arvore25_erros"] = int((t25.predict(X) != g25).sum())

    (saida / "resultados.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    out = rodar(sys.argv[1] if len(sys.argv) > 1 else an.DATA)
    print(json.dumps(out, indent=2, ensure_ascii=False))
