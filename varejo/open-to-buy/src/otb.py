"""Open to buy (OTB): quanto comprar por departamento e mês, com premissas declaradas.

O M5 só tem venda e preço. Estoque, custo, pedidos em aberto e prazo de entrega NÃO existem na base:
são as PREMISSAS abaixo, simuladas de forma explícita. O que é real é a demanda.

Fórmula, para o mês `a` em que o pedido chega (a = t + 1 + prazo, decidido no fim do mês t):
    OTB(a) = vendas previstas(a) + estoque final desejado(a) - estoque inicial projetado(a)
    estoque final desejado(a) = cobertura x vendas previstas(a + 1)
    estoque inicial projetado(a) = estoque de hoje + pedidos em aberto (que chegam antes de a) - vendas previstas

A cobertura não é chutada: o backtest procura, para cada previsão, a MENOR cobertura que ainda atende
NIVEL_SERVICO da demanda real. Previsão melhor precisa de menos cobertura, ou seja, de menos capital parado.
"""
import numpy as np
import pandas as pd

import previsao

# --- premissas (todas simuladas; o README repete esta tabela) ---------------------------------
NIVEL_SERVICO = 0.98                                           # parte da demanda que tem de ser atendida
PRAZO = 1                                                      # meses entre decidir e receber
MARGEM = {"FOODS": 0.25, "HOUSEHOLD": 0.30, "HOBBIES": 0.35}   # margem bruta sobre o preço de venda
GRADE_COBERTURA = np.round(np.arange(0.0, 1.0001, 0.01), 2)    # meses de venda do mês seguinte
ORACULO = "oraculo"                                            # previsão perfeita: limite inferior
H_PLANO = 3                                                    # meses de chegada no plano


def decidir(F, estoque, chegadas, prazo: int, cobertura: float) -> float:
    """OTB em unidades do mês de chegada.

    F: previsão dos meses t+1 ... t+prazo+2 (F[0] = t+1). chegadas: pedidos em aberto, uma entrada por mês
    t+1 ... t+prazo. estoque: estoque no fim do mês t.
    """
    s = float(estoque)
    for k in range(prazo):
        s = max(0.0, s + chegadas[k] - F[k])
    return max(0.0, F[prazo] + cobertura * F[prazo + 1] - s)


def _previsoes(serie: pd.Series, modelo: str, t0: int, t_fim: int, h: int) -> np.ndarray:
    """F[t - t0] = previsão dos h meses depois de t, usando só a série até t (inclusive)."""
    y = serie.to_numpy(dtype=float)
    saida = np.full((t_fim - t0 + 1, h), np.nan)
    for i, t in enumerate(range(t0, t_fim + 1)):
        if modelo == ORACULO:
            seg = y[t + 1: t + 1 + h]
            saida[i, :len(seg)] = seg
        else:
            saida[i] = previsao.prever(modelo, serie.iloc[: t + 1], h)
    return saida


def previsoes_backtest(painel: pd.DataFrame, modelos, prazo_max: int = 2, origem_min: int = previsao.ORIGEM_MIN):
    """Previsões de cada modelo em cada mês de decisão, para todos os prazos (h = prazo_max + 2). Calcula uma vez."""
    h = prazo_max + 2
    out = {}
    for dept, g in painel.groupby("dept_id"):
        serie = g.sort_values("mes").set_index("mes")["unidades"]
        t0, t_fim = origem_min - 1, len(serie) - 3
        for m in modelos:
            out[(dept, m)] = _previsoes(serie, m, t0, t_fim, h)
    return out


def simular(y, preco, F, cat: str, prazo: int, cobertura: float, origem_min: int = previsao.ORIGEM_MIN) -> dict:
    """Roda a política mês a mês contra a demanda real de um departamento."""
    y = np.asarray(y, dtype=float)
    preco = np.asarray(preco, dtype=float)
    n = len(y)
    t0 = origem_min - 1
    base = y[t0 - 2: t0 + 1].mean()
    estoque = cobertura * base                  # premissa: começa na cobertura desejada
    chegadas = {t0 + 1 + k: base for k in range(prazo)}   # premissa: pedidos em aberto = reposição normal
    demanda = perdido = soma_estoque = capital = 0.0
    meses = 0
    t_ultimo = n - 3 - prazo   # o mês seguinte ao de chegada precisa existir (e o oráculo, enxergá-lo)
    for t in range(t0, n - 2):
        if t <= t_ultimo:
            F_t = F[t - t0][: prazo + 2]
            aberto = [chegadas.get(t + 1 + k, 0.0) for k in range(prazo)]
            chegadas[t + 1 + prazo] = decidir(F_t, estoque, aberto, prazo, cobertura)
        m = t + 1
        disponivel = estoque + chegadas.get(m, 0.0)
        vendido = min(y[m], disponivel)
        estoque = disponivel - vendido
        if m >= t0 + 1 + prazo:   # os primeiros meses vêm de pedidos em aberto da premissa, não da política
            demanda += y[m]
            perdido += y[m] - vendido
            soma_estoque += estoque
            capital += estoque * preco[m] * (1 - MARGEM[cat])
            meses += 1
    return {"demanda": demanda, "perdido": perdido, "soma_estoque": soma_estoque,
            "capital": capital, "meses": meses}


def cobertura_necessaria(y, preco, F, cat: str, prazo: int, nivel_servico: float = NIVEL_SERVICO) -> dict:
    """Menor cobertura da grade que atende `nivel_servico` da demanda; se nenhuma atende, a maior da grade."""
    for c in GRADE_COBERTURA:
        r = simular(y, preco, F, cat, prazo, float(c))
        if r["perdido"] <= (1 - nivel_servico) * r["demanda"]:
            return {"cobertura": float(c), "atingiu": True, **r}
    return {"cobertura": float(GRADE_COBERTURA[-1]), "atingiu": False, **r}


def backtest(painel: pd.DataFrame, previstos: dict, modelos, prazo: int = PRAZO,
             nivel_servico: float = NIVEL_SERVICO) -> pd.DataFrame:
    """Uma linha por modelo e departamento: cobertura necessária e o que ela custa em estoque."""
    linhas = []
    for dept, g in painel.groupby("dept_id"):
        g = g.sort_values("mes")
        y, p, cat = g["unidades"].to_numpy(), g["preco_medio"].to_numpy(), g["cat_id"].iloc[0]
        for m in modelos:
            r = cobertura_necessaria(y, p, previstos[(dept, m)], cat, prazo, nivel_servico)
            linhas.append({"dept_id": dept, "modelo": m, **r})
    return pd.DataFrame(linhas)


def resumo(bt: pd.DataFrame) -> pd.DataFrame:
    """Por modelo: cobertura necessária (média ponderada pela demanda), capital médio parado e capital a mais que o oráculo."""
    bt = bt.assign(cob_x_demanda=bt["cobertura"] * bt["demanda"], capital_medio=bt["capital"] / bt["meses"])
    s = bt.groupby("modelo").agg(cob_x_demanda=("cob_x_demanda", "sum"), demanda=("demanda", "sum"),
                                 perdido=("perdido", "sum"), capital_medio=("capital_medio", "sum"),
                                 sem_atingir=("atingiu", lambda x: int((~x).sum())))
    s["cobertura_necessaria"] = s["cob_x_demanda"] / s["demanda"]
    s["taxa_ruptura"] = s["perdido"] / s["demanda"]
    cols = ["modelo", "cobertura_necessaria", "taxa_ruptura", "capital_medio", "sem_atingir"]
    if ORACULO in s.index:
        s["capital_extra_sobre_oraculo"] = s["capital_medio"] - s.loc[ORACULO, "capital_medio"]
        cols.append("capital_extra_sobre_oraculo")
    return s.reset_index()[cols]


def sensibilidade(painel: pd.DataFrame, previstos: dict, modelos) -> pd.DataFrame:
    """Repete o backtest para prazos de 0 a 2 meses e níveis de serviço de 95%, 98% e 99%."""
    linhas = []
    cenario = 0
    for prazo in (0, 1, 2):
        for nivel in (0.95, 0.98, 0.99):
            cenario += 1
            r = resumo(backtest(painel, previstos, modelos, prazo, nivel))
            for x in r.itertuples():
                linhas.append((cenario, prazo, nivel, x.modelo, x.cobertura_necessaria, x.capital_medio))
    return pd.DataFrame(linhas, columns=["cenario", "prazo", "nivel_servico", "modelo",
                                         "cobertura_necessaria", "capital_medio"])


def vencedores(sens: pd.DataFrame, excluir=(ORACULO,)) -> pd.Series:
    """Em cada cenário, o modelo de previsão que precisa de menos capital (o oráculo fica de fora)."""
    s = sens[~sens["modelo"].isin(excluir)]
    return s.loc[s.groupby("cenario")["capital_medio"].idxmin()].set_index("cenario")["modelo"]


def plano(painel: pd.DataFrame, modelo: str, el: dict, cobertura: dict, cenarios_preco=(-0.10, 0.0, 0.10),
          prazo: int = PRAZO) -> pd.DataFrame:
    """OTB dos próximos H_PLANO meses de chegada, por departamento, com cenários de preço.

    A demanda de cada cenário é a previsão x (1 + variação de preço) ** elasticidade, para as duas
    estimativas (principal e robustez). Plano em malha aberta: trata a previsão como se fosse a realidade.
    el: {dept: {"principal": e1, "robustez": e2}}; cobertura: {dept: meses}.
    """
    linhas = []
    h = prazo + H_PLANO + 1
    for dept, g in painel.groupby("dept_id"):
        g = g.sort_values("mes")
        cat = g["cat_id"].iloc[0]
        serie = g.set_index("mes")["unidades"]
        ult3 = g.tail(3)
        preco0 = float(ult3["receita"].sum() / ult3["unidades"].sum())
        custo_un = preco0 * (1 - MARGEM[cat])
        base = float(ult3["unidades"].mean())
        cob = cobertura[dept]
        F0 = previsao.prever(modelo, serie, h)
        meses = [serie.index[-1] + 1 + k for k in range(h)]
        for spec in ("principal", "robustez"):
            for dp in cenarios_preco:
                F = F0 * (1 + dp) ** el[dept][spec]
                estoque = cob * base
                chegadas = {k: base for k in range(1, prazo + 1)}   # k = meses depois de hoje
                for t in range(H_PLANO):
                    aberto = [chegadas.get(t + 1 + k, 0.0) for k in range(prazo)]
                    otb = decidir(F[t:], estoque, aberto, prazo, cob)
                    a = t + 1 + prazo
                    chegadas[a] = otb
                    disp = estoque + chegadas.get(t + 1, 0.0)    # avança um mês vendendo a previsão
                    estoque = disp - min(F[t], disp)
                    linhas.append({
                        "dept_id": dept, "cat_id": cat, "mes_chegada": str(meses[a - 1]),
                        "spec_elasticidade": spec, "var_preco": dp,
                        "vendas_previstas": float(F[a - 1]), "otb_unidades": otb, "otb_custo": otb * custo_un,
                        "receita": float(F[a - 1]) * preco0 * (1 + dp),
                        "margem": float(F[a - 1]) * (preco0 * (1 + dp) - custo_un),
                    })
    return pd.DataFrame(linhas)
