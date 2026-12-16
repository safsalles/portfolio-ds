"""Tabelas que o painel (Power BI e Tableau) lê. O painel só soma e filtra; o cálculo é feito aqui."""
import numpy as np
import pandas as pd

import previsao

PRECO = {-0.10: ("-10%", 1), 0.0: ("Atual", 2), 0.10: ("+10%", 3)}
ESTIMATIVA = {"principal": "Principal", "robustez": "Robustez"}
NOME_METODO = {"nivel_x_sazonal": "Nível x sazonal", "media_3m": "Média de 3 meses", "sazonal_ingenuo": "Igual ao ano anterior",
               "sazonal_com_crescimento": "Ano anterior + crescimento", "regressao_log": "Regressão",
               "gbm_global": "ML: gradient boosting", "floresta_global": "ML: floresta aleatória"}

MESES_PT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
            "novembro", "dezembro"]


def previsoes_ml_para_otb(painel: pd.DataFrame, bt_ml: pd.DataFrame, origem_min: int = previsao.ORIGEM_MIN) -> dict:
    """No formato de otb.previsoes_backtest: F[(dept, modelo)][t - t0] = previsão dos 3 meses depois de t.

    A última linha (t = n - 3) não tem previsão de ML e fica NaN; o OTB de prazo 1 não a usa.
    """
    meses = sorted(painel["mes"].unique())
    n, t0 = len(meses), origem_min - 1
    h_max = int(bt_ml["h"].max())
    pos = {m: i for i, m in enumerate(meses)}
    out = {}
    for (dept, modelo), g in bt_ml.groupby(["dept_id", "modelo"]):
        M = np.full((n - 3 - t0 + 1, h_max), np.nan)
        for r in g.itertuples():
            M[pos[r.origem] - t0, r.h - 1] = r.previsto
        out[(dept, modelo)] = M
    return out


def cenarios(plano: pd.DataFrame) -> pd.DataFrame:
    """Preço -10%, atual e +10%, em cada estimativa de elasticidade. O painel mostra uma estimativa por vez."""
    c = plano.copy()
    c["var_preco"] = c["var_preco"].round(2)
    c = c[c["var_preco"].isin(list(PRECO))].rename(columns={"otb_custo": "orcamento"})
    c["preco"] = [PRECO[v][0] for v in c["var_preco"]]
    c["ordem"] = [PRECO[v][1] for v in c["var_preco"]]
    c["estimativa"] = c["spec_elasticidade"].map(ESTIMATIVA)
    return c[["cat_id", "dept_id", "mes_chegada", "estimativa", "preco", "ordem", "vendas_previstas", "receita",
              "margem", "orcamento"]].reset_index(drop=True)


def serie(replay: pd.DataFrame, proximos: pd.DataFrame, cat_do_dept: dict) -> pd.DataFrame:
    """Real x previsto: meses do replay (com real) e os meses à frente (sem real)."""
    a = replay[["dept_id", "mes", "real", "previsto", "alerta"]]
    b = proximos[["dept_id", "mes", "previsto"]].assign(real=np.nan, alerta=False)
    s = pd.concat([a, b[["dept_id", "mes", "real", "previsto", "alerta"]]], ignore_index=True)
    s.insert(0, "cat_id", s["dept_id"].map(cat_do_dept))
    per = pd.PeriodIndex(s["mes"], freq="M")
    # O Power BI exige um rótulo por mês; o 2º "mai" leva espaços fixos em volta, que não aparecem na tela.
    ini = per.min()
    s["rotulo"] = [("\u00a0" * ((m - ini).n // 12)).join(["", MESES_PT[m.month - 1][:3], ""]) for m in per]
    s["mes"] = per.to_timestamp().strftime("%Y-%m-%d")   # 1º dia do mês, para o eixo de datas
    s["alerta"] = s["alerta"].astype(int)
    return s[["cat_id", "dept_id", "mes", "rotulo", "real", "previsto", "alerta"]]


def categoria(ped: pd.DataFrame, plano: pd.DataFrame, wape_dept: dict, replay: pd.DataFrame) -> pd.DataFrame:
    """Tabela da página Categoria: orçamento, comprado, saldo, venda prevista, erro e alerta do último mês."""
    base = plano[(plano["var_preco"] == 0.0) & (plano["spec_elasticidade"] == "principal")]
    t = ped.merge(base[["dept_id", "mes_chegada", "vendas_previstas"]], on=["dept_id", "mes_chegada"])
    ult = replay[replay["mes"] == replay["mes"].max()].set_index("dept_id")["alerta"]
    t["wape"] = t["dept_id"].map(wape_dept)
    t["alerta_ultimo_mes"] = t["dept_id"].map(ult).astype(bool)
    return t[["cat_id", "dept_id", "mes_chegada", "vendas_previstas", "orcamento", "comprado", "saldo",
              "wape", "alerta_ultimo_mes"]]


def metodos(bt_otb_estat: pd.DataFrame, bt_otb_ml: pd.DataFrame, wape_dept: pd.DataFrame, ml_modelos) -> pd.DataFrame:
    """Por método e departamento: erro, capital parado, cobertura necessária e se atingiu o serviço."""
    cap = pd.concat([bt_otb_estat, bt_otb_ml], ignore_index=True)
    cap = cap[cap["modelo"] != "oraculo"].copy()
    cap["capital_medio"] = cap["capital"] / cap["meses"]
    m = cap.merge(wape_dept, on=["dept_id", "modelo"])
    m["tipo"] = np.where(m["modelo"].isin(list(ml_modelos)), "ml", "estatistico")
    return m[["modelo", "tipo", "dept_id", "wape", "capital_medio", "cobertura", "atingiu"]]


def dim_metodo(met: pd.DataFrame, wape_total: pd.Series, escolhido: str) -> pd.DataFrame:
    """Um método por linha: erro no teste inteiro, capital somado e em quantos departamentos não atinge o serviço."""
    g = met.groupby("modelo").agg(tipo=("tipo", "first"), capital=("capital_medio", "sum"),
                                  sem_atingir=("atingiu", lambda a: int((~a.astype(bool)).sum()))).reset_index()
    g["erro"] = g["modelo"].map(wape_total)
    g["nome"] = g["modelo"].map(NOME_METODO)
    g["grupo"] = np.where(g["modelo"] == escolhido, "escolhido", g["tipo"])
    return g.sort_values("erro")[["modelo", "nome", "grupo", "erro", "capital", "sem_atingir"]].reset_index(drop=True)


def dim_departamento(painel: pd.DataFrame) -> pd.DataFrame:
    """Departamento e categoria: o painel filtra por aqui (e o acesso por categoria também)."""
    d = painel[["dept_id", "cat_id"]].drop_duplicates().sort_values("dept_id").reset_index(drop=True)
    return d.assign(categoria=d["cat_id"].str.capitalize())


def dim_mes(ped: pd.DataFrame) -> pd.DataFrame:
    """Meses de chegada do plano, com o rótulo curto dos botões e o nome usado no título."""
    meses = sorted(ped["mes_chegada"].unique())
    nomes = [MESES_PT[int(m[5:7]) - 1] for m in meses]
    return pd.DataFrame({"mes_chegada": meses, "rotulo": [n[:3] for n in nomes], "nome": nomes})
