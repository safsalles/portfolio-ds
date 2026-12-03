"""Base de análise, curva ABC e desvios mensais (regras em data/ACHADOS.md)."""
import pandas as pd

STATUS_FORA = {"canceled", "unavailable"}
JANELA = ("2017-01", "2018-08")  # único período com volume


def base_itens(dfs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Um registro por item vendido, com mês, categoria em inglês e receita (preço, sem frete)."""
    o = dfs["orders"][["order_id", "order_status", "order_purchase_timestamp"]]
    p = dfs["products"][["product_id", "product_category_name"]]
    c = dfs["categorias"]
    df = dfs["items"].merge(o, on="order_id").merge(p, on="product_id", how="left")
    df = df.merge(c, on="product_category_name", how="left")
    df["categoria"] = (
        df["product_category_name_english"]
        .fillna(df["product_category_name"])  # sem tradução: mantém o nome original
        .fillna("sem_categoria")
    )
    df["mes"] = df["order_purchase_timestamp"].str[:7]
    df = df[~df["order_status"].isin(STATUS_FORA)]
    df = df[(df["mes"] >= JANELA[0]) & (df["mes"] <= JANELA[1])]
    return df.rename(columns={"price": "receita", "freight_value": "frete"})[
        ["order_id", "product_id", "categoria", "mes", "receita", "frete"]
    ].reset_index(drop=True)


def curva_abc(df: pd.DataFrame, chave: str, valor: str = "receita",
              cortes: tuple[float, float] = (0.80, 0.95)) -> pd.DataFrame:
    """Classe A até 80% da receita acumulada, B até 95%, C o resto."""
    t = df.groupby(chave, as_index=False)[valor].sum().sort_values(valor, ascending=False)
    t["participacao"] = t[valor] / t[valor].sum()
    t["acumulado"] = t["participacao"].cumsum()
    # o item que atravessa o corte fica na classe anterior (usa o acumulado antes dele)
    antes = t["acumulado"] - t["participacao"]
    t["classe"] = pd.cut(antes, [-1, cortes[0], cortes[1], 2], labels=["A", "B", "C"], right=False)
    return t.reset_index(drop=True)


def desvios_mensais(df: pd.DataFrame, grupo: str = "categoria", valor: str = "receita",
                    janela: int = 3, limite: float = 2.0, piso: float = 5000.0) -> pd.DataFrame:
    """Receita do mês contra a média dos `janela` meses anteriores.

    Marca alerta quando |z| > `limite`, só se a média anterior for ao menos `piso`
    (evita alarme em categorias minúsculas) e o histórico tiver variação (dp > 0).
    """
    m = df.groupby([grupo, "mes"], as_index=False)[valor].sum().sort_values([grupo, "mes"])
    g = m.groupby(grupo)[valor]
    m["media_ant"] = g.transform(lambda s: s.shift(1).rolling(janela).mean())
    m["dp_ant"] = g.transform(lambda s: s.shift(1).rolling(janela).std())
    m["z"] = (m[valor] - m["media_ant"]) / m["dp_ant"].where(m["dp_ant"] > 0)
    m["alerta"] = (m["z"].abs() > limite) & (m["media_ant"] >= piso)
    return m.reset_index(drop=True)
