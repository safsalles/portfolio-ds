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

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "auxiliar"))
import estilo_graficos as eg  # noqa: E402


def figura(ck, caminho, en=False):
    fig, ax = eg.figura("Two groups is where the votes split best" if en else "Dois grupos é onde os votos se dividem melhor",
                        "Each point is one way of splitting the 498 deputies, from 1 to 25 groups" if en
                        else "Cada ponto é uma divisão dos 498 deputados, de 1 a 25 grupos",
                        colunas=2, base=0.15, topo=0.68)
    paineis = [(ck, "soma_variancia", "Difference inside the groups (lower is better)" if en
                else "Diferença dentro dos grupos (menor é melhor)", 0),
               (ck[ck.k > 1], "silhueta", "Separation between groups, silhouette (higher is better)" if en
                else "Separação entre os grupos, silhueta (maior é melhor)", 2)]
    for a, (d, col, nome, casas) in zip(ax, paineis):
        a.plot(d.k, d[col], "o-", color=eg.NEUTRO, linewidth=2, markersize=5)
        dois = d.loc[d.k == 2, col].iloc[0]
        a.plot([2], [dois], "o", color=eg.DESTAQUE, markersize=11, markeredgecolor="white", markeredgewidth=1.5)
        a.annotate(eg.br(dois, casas, en), (2, dois), xytext=(11, 2), textcoords="offset points",
                   weight="bold", color=eg.DESTAQUE)
        a.set_title(nome, loc="left", fontsize=10.5, color=eg.FRACO, pad=10)
        a.set_ylim(0, d[col].max() * 1.12)
        a.set_xticks([2, 5, 10, 15, 20, 25])
        a.set_xlabel("number of groups" if en else "número de grupos")
        a.yaxis.set_major_formatter(lambda v, _, c=casas: eg.br(v, c, en))
        eg.grade(a)
    eg.salvar(fig, caminho)


def figura_partidos(comp, caminho, en=False):
    c = comp.assign(p2=comp.G2 / comp.total * 100).sort_values(["p2", "total"])
    fig, ax = eg.figura("Most parties sit almost whole in one bloc" if en
                        else "A maioria dos partidos fica quase inteira em um bloco",
                        "Share of each party's deputies in each bloc, 2016 (number of deputies in brackets)" if en
                        else "Parte dos deputados de cada partido em cada bloco, 2016 (número de deputados entre parênteses)",
                        tamanho=(10, 8.6), esquerda=0.17, base=0.05, topo=0.865)
    y = range(len(c))
    ax.barh(y, 100 - c.p2, color=eg.LINHA, height=0.72)
    ax.barh(y, c.p2, left=100 - c.p2, color=eg.DESTAQUE, height=0.72)
    ax.set_yticks(y, [f"{n} ({t})" for n, t in zip(c.index, c.total)])
    ax.tick_params(axis="y", labelcolor=eg.TEXTO)
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.6, len(c) - 0.4)
    ax.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
    fig.text(0.17, 0.875, f"G1, {comp.G1.sum()} " + ("deputies" if en else "deputados"), color=eg.FRACO, weight="bold")
    fig.text(0.96, 0.875, f"G2, {comp.G2.sum()} " + ("deputies" if en else "deputados"), color=eg.DESTAQUE,
             weight="bold", ha="right")
    eg.salvar(fig, caminho)


# As três votações que a árvore mais usa, com nome curto (descrição completa em arvore_votacoes_principais.csv)
NOMES = {
    "V85": ("PEC 241/2016\nteto de gastos, 2º turno", "PEC 241/2016\nspending cap, second round"),
    "V100": ("PEC 4/2015\nprorrogação da DRU, 2º turno", "PEC 4/2015\nDRU extension, second round"),
    "V105": ("PL 4567/2016\nemenda aglutinativa", "PL 4567/2016\naggregating amendment"),
}


def figura_votos(tab, n1, n2, caminho, en=False):
    c = tab.sort_values("importancia_arvore", ascending=False).head(len(NOMES))
    fig, ax = eg.figura("One vote almost separates the two blocs" if en else "Uma votação quase separa os dois blocos",
                        'Share of each bloc that voted "yes" on the three votes that matter most in the tree' if en
                        else 'Parte de cada bloco que votou "sim" nas três votações que mais pesam na árvore',
                        esquerda=0.27, base=0.04, topo=0.76)
    for i, r in enumerate(c.itertuples()):
        for desloc, v, cor in ((-0.19, r.pct_sim_G1, eg.NEUTRO), (0.19, r.pct_sim_G2, eg.DESTAQUE)):
            ax.barh(i + desloc, v * 100, height=0.34, color=cor)
            ax.text(v * 100 + 1.2, i + desloc, eg.br(v * 100, 1, en) + "%", va="center",
                    fontsize=14 if i == 0 else 11, weight="bold" if i == 0 else "normal")
    ax.set_yticks(range(len(c)), [NOMES[v][en] for v in c.votacao])
    ax.tick_params(axis="y", labelcolor=eg.TEXTO)
    ax.set_xlim(0, 100)
    ax.set_ylim(len(c) - 0.5, -0.5)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(True)
    dep = "deputies" if en else "deputados"
    for x, nome, cor in ((0.27, f"G1, {n1} {dep}", eg.NEUTRO), (0.47, f"G2, {n2} {dep}", eg.DESTAQUE)):
        fig.text(x, 0.785, "■", color=cor, fontsize=13)
        fig.text(x + 0.022, 0.789, nome, color=eg.FRACO, weight="bold")
    eg.salvar(fig, caminho)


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
    figura_votos(tab, res["g1"], res["g2"], saida / "votos_que_separam.png")
    figura_votos(tab, res["g1"], res["g2"], saida / "votos_que_separam_en.png", en=True)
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
