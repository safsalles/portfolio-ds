"""Roda a análise inteira a partir dos CSVs brutos da Olist e grava os resultados.

Uso, na pasta do projeto:  py src/rodar_tudo.py            (grava em data/)
                           py src/rodar_tudo.py <pasta>    (grava em outra pasta, para conferir)

Gera elasticidades.csv, classificacao_produtos.csv, previsao_avaliacao.csv e resultados.json.
Todo número do README sai de resultados.json (um teste confere).
"""
import json
import sys
from pathlib import Path

import pandas as pd

import acao_categorias
import analise
import carga
import classificacao
import elasticidade
import previsao

PROJ = Path(__file__).resolve().parent.parent


def rodar(saida: Path) -> dict:
    saida.mkdir(parents=True, exist_ok=True)
    dfs = carga.carregar_tudo()
    base = analise.base_itens(dfs)
    base_reg = classificacao.adicionar_regiao(base, dfs)
    receita = float(base["receita"].sum())
    pedidos = int(base["order_id"].nunique())

    # curva ABC
    abc_cat = analise.curva_abc(base, "categoria")
    abc_prod = analise.curva_abc(base, "product_id")
    cats_a = abc_cat.loc[abc_cat["classe"] == "A", "categoria"].tolist()

    # elasticidade
    el = elasticidade.elasticidades(elasticidade.painel_produto_mes(base))
    el.to_csv(saida / "elasticidades.csv", index=False)

    # classificação de prioridade (geral e por macro-região), cruzada com a elasticidade
    cl = classificacao.cruzar_elasticidade(classificacao.classificar_recortes(base_reg), el)
    cl.drop(columns="participacao").to_csv(saida / "classificacao_produtos.csv", index=False)

    # previsão de demanda nas categorias classe A
    av = previsao.comparar(base, cats_a)
    av.to_csv(saida / "previsao_avaliacao.csv", index=False)
    wape, ganho = previsao.resumo(av)

    # grupo de ação das categorias com 3% ou mais da receita
    rec_cat = base.groupby("categoria")["receita"].sum()
    grupos = acao_categorias.grupo_de_acao(rec_cat, el)
    grandes = grupos[grupos["grupo"] != "Receita menor"]

    geral = cl[cl["recorte"] == "Geral"]
    a_alta = geral[geral["classe_6"] == "A-alta"]
    pedidos_prod = base.groupby("product_id")["order_id"].nunique()
    reg = base_reg.groupby("regiao")["receita"].sum() / receita

    r = {
        "base": {
            "itens": int(len(base)), "pedidos": pedidos, "receita": round(receita, 2),
            "ticket_medio": round(receita / pedidos, 2),
            "frete_pct_preco": round(float(base["frete"].sum()) / receita, 6),
            "categorias": int(base["categoria"].nunique()), "produtos": int(base["product_id"].nunique()),
            "meses": int(base["mes"].nunique()),
            "participacao_regiao": {k: round(float(v), 6) for k, v in reg.items()},
            "top10_categorias": round(float(rec_cat.nlargest(10).sum() / receita), 6),
        },
        "abc": {
            "categorias_a": len(cats_a),
            "receita_categorias_a": round(float(abc_cat.loc[abc_cat["classe"] == "A", "participacao"].sum()), 6),
            "produtos_a": int((abc_prod["classe"] == "A").sum()),
            "produtos_um_pedido": round(float((pedidos_prod == 1).mean()), 6),
        },
        "elasticidade": {
            "estimadas": int(len(el)), "significativas": int(el["significativa"].sum()),
            "mediana": round(float(el["elasticidade"].median()), 2),
            "por_categoria": {c: round(float(e), 2) for c, e in zip(el["categoria"], el["elasticidade"])},
        },
        "classificacao_geral": {
            "contagem": {k: int(v) for k, v in geral["classe_6"].value_counts().items()},
            "receita_a_alta": round(float(a_alta["receita"].sum() / geral["receita"].sum()), 6),
            "corte_meses": float(geral["corte_meses"].iloc[0]),
            "a_alta_por_sensibilidade": {k: int(v) for k, v in
                                         a_alta["sensibilidade_categoria"].value_counts().items()},
        },
        "grupo_de_acao": {
            "categorias_relevantes": int(len(grandes)),
            "receita_relevantes": round(float(grandes["receita"].sum() / receita), 6),
            "grupos": {g: {"categorias": d.index.tolist(),
                           "receita": round(float(d["receita"].sum() / receita), 6)}
                       for g, d in grandes.groupby("grupo")},
        },
        "previsao": {
            "categorias": len(cats_a), "previsoes": int(len(av)),
            "wape": {m: [round(float(x), 6) for x in wape[m]] for m in wape.columns},
            "ganho_sobre_ingenuo": {m: [round(float(x), 6) for x in ganho[m]] for m in ganho.columns},
        },
    }
    (saida / "resultados.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    return r


if __name__ == "__main__":
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else PROJ / "data"
    res = rodar(destino)
    print(json.dumps(res["base"], ensure_ascii=False, indent=2))
    print("gravado em", destino)
