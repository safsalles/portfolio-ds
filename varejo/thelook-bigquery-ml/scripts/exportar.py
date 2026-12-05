"""Exporta as tabelas finais do BigQuery para CSV em resultados/ (fonte do Tableau).

Uso:  python scripts/exportar.py        (precisa de BQ_PROJECT)
"""
import os
import sys
from pathlib import Path

import pandas as pd
from google.cloud import bigquery

RAIZ = Path(__file__).resolve().parent.parent
TABELAS = [
    "exp_receita_mensal", "exp_status_itens", "exp_categorias", "exp_devolucao_categoria",
    "rfm_perfil", "rfm_selecao_k",
    "recompra_metricas", "recompra_importancia", "recompra_lift", "recompra_scores",
    "previsao_erro", "previsao_tableau",
]


def exportar() -> None:
    proj = os.environ.get("BQ_PROJECT")
    if not proj:
        sys.exit("Defina BQ_PROJECT com o ID do seu projeto do Google Cloud.")
    client = bigquery.Client(project=proj)
    saida = RAIZ / "resultados"
    saida.mkdir(exist_ok=True)
    for t in TABELAS:
        df = client.query(f"SELECT * FROM `{proj}.thelook_ml.{t}`").to_dataframe()
        df.to_csv(saida / f"{t}.csv", index=False, encoding="utf-8")
        print(f"{t}.csv: {len(df)} linhas")
    gravar_planilha(saida)


SEGMENTOS = ["Fiéis de alto valor", "Recentes de 1 compra", "Em risco", "Perdidos"]
NOME_VAR = {"dias_desde_cadastro": "Dias desde o cadastro", "recencia_dias": "Dias desde a última compra",
            "frequencia": "Pedidos anteriores", "pedidos_ult_90d": "Pedidos nos últimos 90 dias",
            "genero": "Gênero", "categorias_distintas": "Categorias compradas", "idade": "Idade",
            "monetario": "Valor gasto", "ticket_medio": "Ticket médio", "pais": "País",
            "origem_trafego": "Origem do tráfego", "itens_por_pedido": "Itens por pedido",
            "taxa_devolucao": "Taxa de devolução"}


def gravar_planilha(saida: Path) -> None:
    """Planilha do Tableau: as tabelas (menos a de pontuação, grande) com os campos prontos para os gráficos."""
    with pd.ExcelWriter(saida / "tableau.xlsx") as xl:
        for t in TABELAS:
            if t == "recompra_scores":
                continue
            df = pd.read_csv(saida / f"{t}.csv")
            for c in ("semana", "mes"):
                if c in df.columns:
                    df[c] = pd.to_datetime(df[c])
            if t == "rfm_perfil":
                df["pct_clientes"] = df["clientes"] / df["clientes"].sum()
                df["pct_receita"] = df["receita_total"] / df["receita_total"].sum()
                df["ordem"] = df["segmento"].map({s: i + 1 for i, s in enumerate(SEGMENTOS)})
                df = df.sort_values("ordem")
            elif t == "rfm_selecao_k":
                df = df.sort_values("k")
                df["escolhido"] = (df["k"] == 4).map({True: "escolhido", False: "outros"})
            elif t == "recompra_lift":
                df["grupo"] = (df["decil"] <= 3).map({True: "3 primeiros decis", False: "demais"})
                df["decil_rotulo"] = df["decil"].astype(str) + "º"
            elif t == "recompra_importancia":
                df = df.sort_values("ganho", ascending=False).head(5)
                df["variavel"] = df["feature"].map(NOME_VAR).fillna(df["feature"])
                df["ordem"] = range(1, len(df) + 1)
            elif t == "previsao_tableau":
                df = df[df["semana"] >= "2025-01-01"]
                df["categoria"] = df["categoria"].replace({"TOTAL": "Total da loja"})
            df.to_excel(xl, sheet_name=t[:31], index=False)
            if t == "rfm_perfil":  # formato longo para as barras lado a lado
                comp = pd.concat([
                    df.assign(medida="% dos clientes", valor=df["pct_clientes"], cor="clientes"),
                    df.assign(medida="% da receita", valor=df["pct_receita"], cor=df["segmento"]),
                ])[["segmento", "ordem", "medida", "valor", "cor"]]
                comp.to_excel(xl, sheet_name="rfm_comparacao", index=False)
            if t == "previsao_tableau":  # uma linha por série: real, previsto e os dois limites da faixa
                longa = df.melt(id_vars=["semana", "categoria", "tipo"],
                                value_vars=["receita", "limite_inf", "limite_sup"], var_name="medida",
                                value_name="valor").dropna(subset=["valor"])
                longa["serie"] = longa["medida"].map({"limite_inf": "Faixa de 90%", "limite_sup": "Faixa de 90%"}) \
                    .fillna(longa["tipo"].map({"real": "Real", "previsto": "Previsto"}))
                longa["linha"] = longa["serie"] + " " + longa["medida"]
                longa[["semana", "categoria", "serie", "linha", "valor"]].to_excel(
                    xl, sheet_name="previsao_longa", index=False)
    print("tableau.xlsx gravado")


if __name__ == "__main__":
    exportar()
