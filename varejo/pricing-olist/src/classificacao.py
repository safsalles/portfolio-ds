"""Classificação de prioridade dos produtos: curva ABC x frequência de venda (6 classes).

Uma classificação geral e uma por macro-região do cliente. Mede importância para a empresa;
a sensibilidade a preço vem da elasticidade da categoria (cruzamento no fim).
"""
import pandas as pd

import analise

QUANTIL_FREQ_ALTA = 0.75  # frequência alta = quartil superior dos meses com venda (entre quem vendeu em 2+ meses)
MIN_PEDIDOS_REGIAO = 2   # numa região, 1 pedido só não informa frequência: fica sem classificação

MACRO_REGIAO = {
    **dict.fromkeys(["SP", "RJ", "MG", "ES"], "Sudeste"),
    **dict.fromkeys(["PR", "SC", "RS", "MT", "MS", "GO", "DF"], "Sul e Centro-Oeste"),
    **dict.fromkeys(["AC", "AP", "AM", "PA", "RO", "RR", "TO", "AL", "BA", "CE", "MA", "PB",
                     "PE", "PI", "RN", "SE"], "Norte e Nordeste"),
}

# prioridade 1 (mais importante) a 6
PRIORIDADE = {("A", "alta"): 1, ("A", "baixa"): 2, ("B", "alta"): 3,
              ("B", "baixa"): 4, ("C", "alta"): 5, ("C", "baixa"): 6}
SEM = "sem classificação"


def adicionar_regiao(base: pd.DataFrame, dfs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Acrescenta a macro-região do cliente de cada item (pelo pedido)."""
    uf = (dfs["orders"][["order_id", "customer_id"]]
          .merge(dfs["customers"][["customer_id", "customer_state"]], on="customer_id"))
    out = base.merge(uf[["order_id", "customer_state"]], on="order_id", how="left")
    out["regiao"] = out["customer_state"].map(MACRO_REGIAO)
    return out.drop(columns="customer_state")


def corte_frequencia(meses_venda: pd.Series, quantil: float = QUANTIL_FREQ_ALTA) -> float:
    """Meses de venda a partir dos quais a frequência é alta: o `quantil` entre quem vendeu em 2+ meses.

    Quem vendeu em um mês só é sempre baixa (59% dos produtos empatam em 1 mês, o que
    quebraria um quartil sobre todos). Sem nenhum produto com 2+ meses, ninguém é alta.
    """
    recorrentes = meses_venda[meses_venda >= 2]
    if recorrentes.empty:
        return float("inf")
    return float(recorrentes.quantile(quantil, interpolation="higher"))


def classificar(base: pd.DataFrame, min_pedidos: int = 1, min_meses: int | None = None,
                quantil: float = QUANTIL_FREQ_ALTA) -> pd.DataFrame:
    """Uma linha por produto: classe ABC, frequência e prioridade (1 a 6) ou 'sem classificação'.

    A curva ABC usa todos os produtos do recorte; depois, produtos com menos de `min_pedidos`
    pedidos ficam sem classificação. Frequência alta: por quartil do recorte (padrão) ou, se
    `min_meses` for dado, por corte fixo de meses.
    """
    abc = analise.curva_abc(base, "product_id")[["product_id", "receita", "participacao", "classe"]]
    abc = abc.rename(columns={"classe": "classe_abc"})
    abc["classe_abc"] = abc["classe_abc"].astype(str)
    cont = base.groupby("product_id").agg(pedidos=("order_id", "nunique"),
                                          meses_venda=("mes", "nunique"),
                                          categoria=("categoria", "first")).reset_index()
    t = abc.merge(cont, on="product_id")
    corte = min_meses if min_meses is not None else corte_frequencia(t["meses_venda"], quantil)
    t["corte_meses"] = corte
    t["frequencia"] = (t["meses_venda"] >= corte).map({True: "alta", False: "baixa"})
    t["prioridade"] = [PRIORIDADE[(c, f)] for c, f in zip(t["classe_abc"], t["frequencia"])]
    t["classe_6"] = t["classe_abc"] + "-" + t["frequencia"]
    sem = t["pedidos"] < min_pedidos
    t.loc[sem, ["classe_6", "prioridade"]] = [SEM, pd.NA]
    return t.sort_values("receita", ascending=False).reset_index(drop=True)


def classificar_recortes(base_regiao: pd.DataFrame,
                         min_pedidos_regiao: int = MIN_PEDIDOS_REGIAO) -> pd.DataFrame:
    """Empilha a classificação geral e a de cada macro-região, na coluna `recorte`."""
    partes = [classificar(base_regiao).assign(recorte="Geral")]
    for reg in sorted(base_regiao["regiao"].dropna().unique()):
        partes.append(classificar(base_regiao[base_regiao["regiao"] == reg],
                                  min_pedidos=min_pedidos_regiao).assign(recorte=reg))
    return pd.concat(partes, ignore_index=True)


def cruzar_elasticidade(cl: pd.DataFrame, elast: pd.DataFrame, corte: float = -1.0) -> pd.DataFrame:
    """Junta a elasticidade da categoria: 'elástica' (<= corte), 'inelástica' (> corte), ambas só se
    significativas; senão 'indefinida' (categoria não estimada ou intervalo que inclui zero)."""
    e = elast[["categoria", "elasticidade", "significativa"]]
    out = cl.merge(e, on="categoria", how="left")
    sens = pd.Series("indefinida", index=out.index)
    sig = out["significativa"].fillna(False).astype(bool)
    sens[sig & (out["elasticidade"] <= corte)] = "elástica"
    sens[sig & (out["elasticidade"] > corte)] = "inelástica"
    out["sensibilidade_categoria"] = sens
    return out.drop(columns="significativa")
