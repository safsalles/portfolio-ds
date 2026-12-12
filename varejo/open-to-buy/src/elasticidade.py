"""Elasticidade-preço da demanda a partir de variações de preço observadas no M5.

Modelo (por grupo de produtos): log(unidades da semana) = b * log(preço da semana)
                                 + efeito fixo da série (loja x item) + efeito fixo de estado x semana + erro.
- O efeito da série compara cada produto-loja com ele mesmo; o de estado x semana absorve calendário,
  feriado e SNAP (que muda por estado) e a tendência geral.
- Erro-padrão agrupado por item (as 10 lojas do mesmo item não são independentes).

Regras definidas antes de rodar:
- Especificação principal: semanas com pelo menos 1 unidade vendida.
- Robustez: semanas com pelo menos 5 unidades (semana com venda zero não entra no log e, em itens de
  pouco giro, isso puxa a estimativa para zero).
- Classe do grupo: elástica se o IC de 95% fica todo abaixo de -1; inelástica se fica todo entre -1 e 0;
  senão sem evidência. A classe só é "robusta" se a robustez dá a mesma classe.
"""
import numpy as np
import pandas as pd

Q_MIN_PRINCIPAL = 1
Q_MIN_ROBUSTEZ = 5


def _tirar_efeitos(x, grupos, n_grupos, tol=1e-9, max_iter=200):
    """Remove os efeitos fixos alternando as médias de cada grupo até convergir."""
    x = x.astype(np.float64).copy()
    contagens = [np.bincount(g, minlength=n) for g, n in zip(grupos, n_grupos)]
    for _ in range(max_iter):
        antes = x.copy()
        for g, n, c in zip(grupos, n_grupos, contagens):
            x -= (np.bincount(g, weights=x, minlength=n) / np.maximum(c, 1))[g]
        if np.max(np.abs(x - antes)) < tol:
            break
    return x


def estimar(lq, lp, serie, estado_semana, item) -> dict:
    """Inclinação de lq sobre lp com efeitos fixos de série e de estado x semana, erro agrupado por item."""
    n_s, n_e = int(serie.max()) + 1, int(estado_semana.max()) + 1
    zp = _tirar_efeitos(lp, (serie, estado_semana), (n_s, n_e))
    zq = _tirar_efeitos(lq, (serie, estado_semana), (n_s, n_e))
    sxx = float((zp ** 2).sum())
    b = float((zp * zq).sum() / sxx)
    e = zq - b * zp
    n_i = int(item.max()) + 1
    score = np.bincount(item, weights=zp * e, minlength=n_i)
    g = int((np.bincount(item, minlength=n_i) > 0).sum())
    ep = float(np.sqrt((score ** 2).sum() * g / (g - 1)) / sxx)
    com_variacao = np.bincount(serie, weights=(np.abs(zp) > 1e-9).astype(float), minlength=n_s) > 0
    return {
        "elasticidade": b, "ep": ep,
        "ic95_inf": b - 1.96 * ep, "ic95_sup": b + 1.96 * ep,
        "obs": int(len(lq)), "series": int(com_variacao.sum()), "itens": g,
    }


def estimar_grupo(dados: dict, mascara_grupo: np.ndarray, q_min: int) -> dict:
    """Monta as observações do grupo (série x semana com preço e q >= q_min) e estima."""
    q, p = dados["q"][mascara_grupo], dados["p"][mascara_grupo]
    valido = (q >= q_min) & ~np.isnan(p)
    linha, coluna = np.nonzero(valido)
    sel = np.flatnonzero(mascara_grupo)[linha]
    lq = np.log(q[linha, coluna].astype(np.float64))
    lp = np.log(p[linha, coluna].astype(np.float64))
    serie = pd.factorize(sel)[0]
    estado = pd.factorize(dados["estado_id"][sel])[0]
    es = pd.factorize(estado.astype(np.int64) * 100000 + coluna)[0]
    item = pd.factorize(dados["item_id"][sel])[0]
    return estimar(lq, lp, serie, es, item)


def classe(ic_inf: float, ic_sup: float) -> str:
    if ic_sup < -1:
        return "elástica"
    if ic_inf > -1 and ic_sup < 0:
        return "inelástica"
    return "sem evidência"


def por_grupo(dados: dict) -> pd.DataFrame:
    """Elasticidade de cada departamento e de cada categoria, nas duas especificações."""
    linhas = []
    for nivel, chave in (("departamento", "dept_id"), ("categoria", "cat_id")):
        for grupo in sorted(set(dados[chave])):
            m = dados[chave] == grupo
            for nome, qmin in (("principal", Q_MIN_PRINCIPAL), ("robustez", Q_MIN_ROBUSTEZ)):
                r = estimar_grupo(dados, m, qmin)
                r.update({"nivel": nivel, "grupo": grupo, "especificacao": nome,
                          "classe": classe(r["ic95_inf"], r["ic95_sup"])})
                linhas.append(r)
    cols = ["nivel", "grupo", "especificacao", "elasticidade", "ep", "ic95_inf", "ic95_sup",
            "classe", "obs", "series", "itens"]
    return pd.DataFrame(linhas)[cols]


def robusta(tabela: pd.DataFrame) -> pd.Series:
    """Por grupo: a classe da robustez é igual à da especificação principal?"""
    p = tabela[tabela["especificacao"] == "principal"].set_index(["nivel", "grupo"])["classe"]
    r = tabela[tabela["especificacao"] == "robustez"].set_index(["nivel", "grupo"])["classe"]
    return p == r
