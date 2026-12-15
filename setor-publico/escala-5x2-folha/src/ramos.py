"""Ramos (divisões CNAE de 2 dígitos) dentro de cada setor, e contratações e desligamentos pelo CAGED.

O aumento por ramo usa a mesma conta de custo.py, direto nos vínculos CLT privados ativos da RAIS (sem domésticos):
custo com os encargos do regime de cada vínculo; quem a emenda isenta (art. 8) não gera custo extra.
"""
from .custo import acrescimos, multiplicador, regime, vinculo_valido

# faixas de horas no contrato (chave, de, até)
FAIXAS_HORAS = (("ate30", 0, 30), ("31-36", 31, 36), ("37-40", 37, 40), ("41-43", 41, 43), ("44", 44, 999))
CAGED_FORA = {"999"}   # categoria não identificada


def faixa_horas(horas):
    h = int(horas)
    return next(k for k, a, b in FAIXAS_HORAS if a <= h <= b)


def por_divisao(rais, p, nova="jornada_nova_h"):
    """{divisão: vinculos, com_44h, faixas {faixa: vínculos}, custo, extra, pct_aumento}, folha mensal em R$."""
    ac = acrescimos(p, p[nova])["contratar"]
    soma = {}
    for l in rais:
        if not vinculo_valido(l):
            continue
        g = soma.setdefault(l["cnae_divisao"], {"vinculos": 0, "com_44h": 0, "custo": 0.0, "afetado": 0.0,
                                                "faixas": {k: 0 for k, _, _ in FAIXAS_HORAS}})
        n, h = int(l["vinculos"]), int(l["horas_contratuais"])
        custo = float(l["soma_rem_media_nom"]) * multiplicador(p, regime(l))
        g["vinculos"] += n
        g["faixas"][faixa_horas(h)] += n
        g["custo"] += custo
        if h >= 44:
            g["com_44h"] += n
            g["afetado"] += 0.0 if l["isento"] == "1" else custo
    for g in soma.values():
        g["extra"] = g.pop("afetado") * ac
        g["pct_aumento"] = g["extra"] / g["custo"] if g["custo"] else 0.0
    return soma


def somar(divisoes, chaves):
    """Junta várias divisões (ex.: todas as de um setor) no mesmo formato de por_divisao."""
    gs = [divisoes[c] for c in chaves if c in divisoes]
    t = {"vinculos": sum(g["vinculos"] for g in gs), "com_44h": sum(g["com_44h"] for g in gs),
         "custo": sum(g["custo"] for g in gs), "extra": sum(g["extra"] for g in gs),
         "faixas": {k: sum(g["faixas"][k] for g in gs) for k, _, _ in FAIXAS_HORAS}}
    t["pct_aumento"] = t["extra"] / t["custo"] if t["custo"] else 0.0
    return t


def caged_mensal(caged, setor_de):
    """{(setor, competência): [admissões, desligamentos]} de todas as categorias identificadas."""
    soma = {}
    for l in caged:
        if l["categoria"] in CAGED_FORA:
            continue
        g = soma.setdefault((setor_de[l["cnae_divisao"]], l["competencia"]), [0, 0])
        g[0 if l["saldo"] == "1" else 1] += int(l["movimentacoes"])
    return soma
