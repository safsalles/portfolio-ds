"""Custo mensal de passar de 44h para 40h mantendo o salário, por setor.

Quem é afetado: empregados privados com carteira (VD4009 = 01) e domésticos com carteira (03) com 44h+
(resultado principal: horas de contrato da RAIS; piso: horas habituais da PNAD). Salário: privados pela RAIS (vínculos CLT ativos em 31/12, com os encargos do regime de
cada um: geral ou Simples); domésticos pelo rendimento habitual da PNAD. Setor público (05 e 07): à parte.
Quem faz mais de 44h entra como contrato de 44h (o excedente já é hora extra hoje).

Duas fases (EC 141): 42h e depois 40h, sempre comparadas com 44h. Quem a emenda isenta (art. 8) fica na folha,
mas não gera custo extra.

Três formas de cobrir as horas que somem:
- contratar: repõe as horas com gente nova no mesmo salário (sem custo de admissão nem arredondamento);
- hora_extra: os mesmos fazem as horas como extra, sobre o valor-hora novo, com o reflexo no DSR;
- reduzir_cobertura: não repõe; a folha não muda e as horas trabalhadas caem.
"""
import csv
import re

from .rotulos import SETORES

TIPOS_CLT = {"10", "15", "20", "25", "60", "65", "70", "75"}
FAIXAS_44_OU_MAIS = {"44", "45-48", "49+"}
ANEXO_IV = {"41", "42", "43", "80", "81"}
RURAL = {"01", "02", "03"}
DOMESTICOS = "11"


def ler_csv(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def ler_premissas(caminho):
    texto = caminho.read_text(encoding="utf-8")
    return {k: float(v) for k, v in re.findall(r"^(\w+): ([\d.]+)", texto, re.M)}


def provisoes(p):
    """13º e 1/3 de férias sobre o salário mensal."""
    return 1 + p["decimo_terceiro"] + p["um_terco_ferias"]


def multiplicador(p, regime="geral"):
    """Custo do empregador por real de salário, conforme o regime."""
    encargos = {
        "geral": ("inss_patronal", "rat", "fgts", "terceiros"),
        "simples": ("fgts",),
        "simples_anexo_iv": ("inss_patronal", "rat", "fgts"),
        "rural": ("fgts", "rural_terceiros"),
        "domestico": ("domestico_inss", "domestico_acidente", "domestico_fgts", "domestico_indenizacao"),
    }[regime]
    return provisoes(p) * (1 + sum(p[e] for e in encargos))


FASES = ("jornada_fase1_h", "jornada_nova_h")


def acrescimos(p, nova):
    """Acréscimo de custo, em fração do custo atual de cada trabalhador afetado."""
    atual = p["jornada_atual_h"]
    contratar = atual / nova - 1
    return {"contratar": contratar,
            "hora_extra": contratar * (1 + p["adicional_hora_extra"]) * (1 + p["reflexo_dsr_hora_extra"]),
            "reduzir_cobertura": 0.0}


def regime(linha_rais):
    if linha_rais["simples"] != "1":
        return "rural" if linha_rais["cnae_divisao"] in RURAL else "geral"
    return "simples_anexo_iv" if linha_rais["cnae_divisao"] in ANEXO_IV else "simples"


def vinculo_valido(l):
    """CLT privado ativo em 31/12 e com horas informadas (99 = sem informação na RAIS)."""
    return (l["ativo_3112"] == "1" and l["tipo_vinculo"] in TIPOS_CLT and l["natureza_1dig"] != "1"
            and l["horas_contratuais"] != "99")


def salarios(rais, tabela, p):
    """{setor: ((salário, custo, custo afetado) 44h+, idem abaixo de 44h)}, médias por vínculo CLT privado ativo.

    Custo afetado é o custo sem os isentos do art. 8, dividido por todos os vínculos do grupo.
    """
    setor_de = {l["cnae_divisao"]: l["setor_vd4010"] for l in tabela}
    soma = {}
    for l in rais:
        if not vinculo_valido(l):
            continue
        s = soma.setdefault(setor_de[l["cnae_divisao"]], [[0.0, 0.0, 0.0, 0], [0.0, 0.0, 0.0, 0]])
        g = s[0 if int(l["horas_contratuais"]) >= 44 else 1]
        massa = float(l["soma_rem_media_nom"])
        g[0] += massa
        custo = massa * multiplicador(p, regime(l))
        g[1] += custo
        g[2] += 0.0 if l["isento"] == "1" else custo
        g[3] += int(l["vinculos_com_rem"])  # salário zerado fica fora da média
    return {k: tuple((m / n, c / n, a / n) if n else (0.0, 0.0, 0.0) for m, c, a, n in v) for k, v in soma.items()}


def salarios_pnadc(renda, posicao, fator):
    """Mesmo formato de salarios(), a partir do rendimento da PNAD; fator = custo por real de salário."""
    setores = {}
    for l in renda:
        if l["posicao_vd4009"] != posicao:
            continue
        s = setores.setdefault(l["setor_vd4010"], {"44+": (0.0, 0.0, 0.0), "ate43": (0.0, 0.0, 0.0)})
        sal = float(l["renda_media"])
        s[l["horas"]] = (sal, sal * fator, sal * fator)
    return {k: (v["44+"], v["ate43"]) for k, v in setores.items()}


def pessoas(arquivos_pnad, posicao="01"):
    """{setor: (com 44h+, abaixo de 44h)} de uma posição na ocupação, média dos trimestres."""
    soma, trimestres = {}, set()
    for arq in arquivos_pnad:
        for l in ler_csv(arq):
            trimestres.add((l["ano"], l["tri"]))
            if l["posicao_vd4009"] != posicao:
                continue
            s = soma.setdefault(l["setor_vd4010"], [0.0, 0.0])
            s[0 if l["faixa_horas"] in FAIXAS_44_OU_MAIS else 1] += float(l["pessoas"])
    n = len(trimestres)
    return {k: (a / n, b / n) for k, (a, b) in soma.items()}


def pelo_contrato(qtd, rais, tabela):
    """Mantém o total de empregados da PNAD e troca a parcela com 44h+ pela das horas de contrato da RAIS."""
    setor_de = {l["cnae_divisao"]: l["setor_vd4010"] for l in tabela}
    soma = {}
    for l in rais:
        if not vinculo_valido(l):
            continue
        s = soma.setdefault(setor_de[l["cnae_divisao"]], [0, 0])
        s[0] += int(l["vinculos"]) if int(l["horas_contratuais"]) >= 44 else 0
        s[1] += int(l["vinculos"])
    novo = {}
    for setor, (a, b) in qtd.items():
        if setor in soma:
            com, total = soma[setor]
            novo[setor] = ((a + b) * com / total, (a + b) * (1 - com / total))
    return novo


def pelos_vinculos(rais, tabela):
    """{setor: (vínculos com 44h+, abaixo de 44h)} direto da RAIS, sem usar o total da PNAD."""
    setor_de = {l["cnae_divisao"]: l["setor_vd4010"] for l in tabela}
    soma = {}
    for l in rais:
        if vinculo_valido(l):
            s = soma.setdefault(setor_de[l["cnae_divisao"]], [0, 0])
            s[0 if int(l["horas_contratuais"]) >= 44 else 1] += int(l["vinculos"])
    return {k: tuple(v) for k, v in soma.items()}


def calcular(qtd, sal, p):
    """Uma linha por fase e setor, com folha atual e custo extra mensal (R$) de cada estratégia."""
    linhas = []
    for setor in sorted(qtd):
        if setor not in sal or setor not in SETORES:
            continue
        (n44, nmenos), ((s44, c44, a44), (_, cmenos, _)) = qtd[setor], sal[setor]
        afetada = n44 * a44
        folha = n44 * c44 + nmenos * cmenos
        for fase in FASES:
            linha = {"jornada_h": int(p[fase]), "setor": setor, "setor_nome": SETORES[setor], "empregados": n44 + nmenos,
                 "com_44h_ou_mais": n44, "salario_44h_ou_mais": s44, "folha_atual": folha}
            for nome, a in acrescimos(p, p[fase]).items():
                linha[f"extra_{nome}"] = afetada * a
                linha[f"pct_{nome}"] = afetada * a / folha if folha else 0.0
            linhas.append(linha)
    return linhas
