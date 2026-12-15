"""Quem faz 44h e onde o aumento pesa mais, a partir de rais_perfil_AAAA.csv (vínculos CLT privados ativos).

Cada dimensão (sexo, raça, escolaridade, tamanho, UF) soma o mesmo total de vínculos. O aumento da folha usa a
mesma conta de custo.py, direto nos vínculos da RAIS (sem domésticos).
"""
from .custo import acrescimos, multiplicador, regime

SEXO = {"1": "homens", "2": "mulheres"}
RACA = {"2": "branca", "4": "preta", "8": "parda", "6": "amarela", "1": "indigena"}
ESCOLARIDADE = {"1": "ate_fundamental", "2": "ate_fundamental", "3": "ate_fundamental", "4": "ate_fundamental",
                "5": "fundamental", "6": "fundamental", "7": "medio", "8": "medio",
                "9": "superior", "10": "superior", "11": "superior"}
# Tamanho Estabelecimento: 1 = nenhum empregado em 31/12, 2 = 1 a 4 ... 10 = 1000 ou mais
TAMANHO = {"2": "1-4", "3": "5-9", "4": "10-19", "5": "20-49", "6": "50-99", "7": "100-249", "8": "250-499",
           "9": "500-999", "10": "1000+"}
UF = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO", "21": "MA", "22": "PI",
      "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE", "29": "BA", "31": "MG", "32": "ES",
      "33": "RJ", "35": "SP", "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
FAIXA_SM = {k: k for k in ("ate1.5", "1.5-2", "2-3", "3-5", "5-10", "10+")}   # "0" (sem salário) fica de fora
GRUPOS = {"sexo": SEXO, "raca": RACA, "escolaridade": ESCOLARIDADE, "tamanho": TAMANHO, "uf": UF, "faixa_sm": FAIXA_SM}


def resumo(linhas, dimensao, p, grupo=lambda l, v: v, nova="jornada_nova_h"):
    """{grupo: vinculos, com_44h, pct_44h, salario_44h, salario_menos, horas_44h, horas_menos (médias de contrato),
    custo (folha com encargos), extra e pct_aumento (contratando)}.
    Códigos sem rótulo (não informado) ficam de fora. dimensao "simples" reaproveita as linhas de sexo."""
    ac = acrescimos(p, p[nova])["contratar"]
    nomes = GRUPOS.get(dimensao)
    base = "sexo" if dimensao == "simples" else dimensao
    s = {}
    for l in linhas:
        if l["dimensao"] != base:
            continue
        if dimensao == "simples":
            chave = "simples" if l["simples"] == "1" else "geral"
        else:
            chave = nomes.get(l["valor"])
        if chave is None:
            continue
        g = s.setdefault(grupo(l, chave), [0, 0, 0.0, 0, 0.0, 0, 0.0, 0.0, 0, 0])
        n, massa, com = int(l["vinculos"]), float(l["soma_rem_media_nom"]), int(l["vinculos_com_rem"])
        m = multiplicador(p, regime(l))
        g[0] += n
        g[6] += massa * m
        horas = int(l.get("soma_horas") or 0)
        if l["horas"] == "44+":
            g[1] += n
            g[2] += massa
            g[3] += com
            g[7] += 0.0 if l["isento"] == "1" else massa * m
            g[8] += horas
        else:
            g[4] += massa
            g[5] += com
            g[9] += horas
    return {k: {"vinculos": g[0], "com_44h": g[1], "pct_44h": g[1] / g[0] if g[0] else 0.0,
                "salario_44h": g[2] / g[3] if g[3] else 0.0, "salario_menos": g[4] / g[5] if g[5] else 0.0,
                "horas_44h": g[8] / g[1] if g[1] else 0.0,
                "horas_menos": g[9] / (g[0] - g[1]) if g[0] > g[1] else 0.0,
                "custo": g[6], "extra": g[7] * ac,
                "pct_aumento": g[7] * ac / g[6] if g[6] else 0.0} for k, g in s.items()}
