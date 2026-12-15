"""Gera o painel da jornada (44h -> 42h/40h) no Tableau, na marca Vasco Política, em português e em inglês.

Páginas: Setores, Seu setor, Seu ramo, Quem faz 44h, Porte, Mapas, Sua empresa e Conferência.
Passos por idioma: dados(.xlsx) a partir de data/processado (tableau/dados.py), fundos em Pillow e o .twb.
Uso: py scripts/calcular_custo.py  e depois  py tableau/gerar_tableau.py [pt] [en]
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PORTFOLIO = RAIZ.parents[1]
sys.path.insert(0, str(PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau"))
sys.path.insert(0, str(RAIZ))
from src import custo  # noqa: E402
import dados as D  # noqa: E402
from vasco_fundo import CINZA_TXT, FUNDO, PRETO, Marca, Pagina, menu_caixas  # noqa: E402
from vasco_twb import (CINZA_CLARO, CINZA_MED, VERMELHO, Calc, Col, Eixo, Filtro, Fonte, Painel,  # noqa: E402
                       Parametro, Planilha, Topo, gerar, kpi)

LOGO = PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "politica" / "logo-512.png"
SETOR_INICIAL = "04"
R, I, S_ = "real", "integer", "string"
BI, PC, PC0, RS = "n#,##0.00", "p0.0%", "p0%", 'n"R$ "#,##0'


class Idioma:
    def __init__(self, cod):
        self.cod, self.en = cod, cod == "en"
        self.xlsx = AQUI / f"dados-{cod}.xlsx"
        self.fundos = AQUI / f"fundos-{cod}"
        self.twb = AQUI / ("vasco-labour-hours.twb" if self.en else "vasco-trabalho-jornada.twb")
        self.prefixo = "jornada_en_" if self.en else "jornada_"

    def t(self, pt, en):
        return en if self.en else pt

    def num(self, v, casas=1):
        s = f"{v:,.{casas}f}"
        return s if self.en else s.replace(",", "x").replace(".", ",").replace("x", ".")

    def pct(self, v, casas=1):
        return self.num(v * 100, casas) + "%"

    def setor(self, cod):
        return D.SETORES[cod][self.en]


def gravar_xlsx(caminho, abas):
    """Só regrava se o conteúdo mudou, para o Tableau reaproveitar a extração."""
    marca_ = hashlib.sha256("".join(df.to_csv(index=False) for df in abas.values()).encode()).hexdigest()
    selo = caminho.with_suffix(".sha256")
    if not (caminho.exists() and selo.exists() and selo.read_text() == marca_):
        with pd.ExcelWriter(caminho) as xl:
            for nome, df in abas.items():
                df.to_excel(xl, sheet_name=nome, index=False)
        selo.write_text(marca_)


# ---------------------------------------------------------------- fontes
def parametros(L, info):
    opcoes = [L.setor(c) for c in info["ordem"]]
    setor = Parametro(L.t("Escolha o setor", "Choose the sector"), opcoes, L.setor(SETOR_INICIAL))
    n = Parametro(L.t("Pessoas com esse contrato", "People on this contract"), None, "10", 2, (1, 100000, 1))
    sal = Parametro(L.t("Salário médio por mês (R$)", "Average monthly salary (R$)"), None, "2800", 3, (1000, 100000, 100))
    reg = Parametro(L.t("Regime da empresa", "Tax regime"), list(info["regimes"].values()), info["regimes"]["geral"], 4)
    horas = Parametro(L.t("Horas por semana no contrato", "Weekly hours in the contract"), None, "44", 5, (20, 44, 1))
    setor_porte = Parametro(L.t("Ver o setor", "Show sector"), info["setores_porte"], info["setores_porte"][0], 6)
    limite = Parametro(L.t("Nova jornada", "New weekly limit"), list(info["limites"]), "42h", 7)
    benef = Parametro(L.t("Benefícios pagos pela empresa (R$/mês)", "Benefits paid by the firm (R$/month)"), None,
                      str(info["beneficios"]), 8, (0, 20000, 10))
    return setor, n, sal, reg, horas, setor_porte, limite, benef


def contas_virada(info, P, t):
    """Fórmulas da página "Extra ou contratar": a mesma conta de src/custo.py (cobertura), só com parâmetros."""
    _, n, sal, reg, horas, _, limite, benef = P
    n, h, b = n.ref, horas.ref, benef.ref
    mult = "CASE " + reg.ref + " " + " ".join(f'WHEN "{nome}" THEN {info["mult"][k]!r}'
                                              for k, nome in info["regimes"].items()) + " END"
    j = f'MIN(IIF({limite.ref} = "42h", 42, 40), {h})'
    pessoa = f"({sal.ref} * ({mult}))"
    falta = f"({n} * ({h} - {j}))"
    contratar = f"({pessoa} + {b})"
    extra = f"({pessoa} * {info['peso_hora_extra']!r} / {j})"
    virada = f"ROUND({contratar} / {extra}, 6)"
    cheias = f"IIF({falta} = 0, 0, INT(({falta} - 1) / {j}))"
    sobra = f"({falta} - {cheias} * {j})"
    mais = f"IIF({virada} >= {j}, 0, {cheias} + IIF({sobra} > {virada}, 1, 0))"   # contratações na saída mais barata
    corte = f"MAX(1, INT({n} * 0.1 + 0.5))"
    equipes = {"tudo": f"IIF({falta} = 0, NULL, {n} + {cheias} + 1)",
               "parte": f"IIF({cheias} > 0 AND {sobra} < {j}, {n} + {cheias}, NULL)", "mesma": n,
               "corte": f"IIF({n} - {corte} < 1, NULL, {n} - {corte})",
               "corte_dobro": f"IIF({n} - 2 * {corte} < 1, NULL, {n} - 2 * {corte})"}
    horas_extra = lambda m: f"MAX(0, {n} * {h} - ({m}) * {j})"
    custo_de = lambda m: f"((({m}) - {n}) * {contratar} + {horas_extra(m)} * {extra})"
    caso = lambda f: "CASE [chave] " + " ".join(f'WHEN "{k}" THEN {f(m)}' for k, m in equipes.items()) + " END"
    validos = [f"IFNULL(IIF({horas_extra(m)} / ({m}) <= {info['limite_extra']}, {custo_de(m)}, NULL), 1E15)"
               for m in equipes.values()]
    menor = validos[0]
    for v in validos[1:]:
        menor = f"MIN({menor}, {v})"
    s_extra = t("Só hora extra", "Overtime only")
    return {"falta": falta, "virada": virada, "j": j, "sobra": sobra, "contratar": contratar, "extra": extra,
            "custo_melhor": custo_de(f"{n} + {mais}"), "equipe": caso(lambda m: m), "custo": caso(custo_de),
            "por_pessoa": caso(lambda m: f"{horas_extra(m)} / ({m})"), "menor": menor,
            "maxima": f'IIF({h} <= {j}, "-", IIF({virada} >= {j}, "{t("qualquer", "any")}", '
                      f"STR(INT({virada} / ({h} - {j}) + 0.000001))))",
            "saida": f'IF {falta} = 0 THEN "{t("Nada muda", "No change")}" ELSEIF {mais} = 0 THEN "{s_extra}" '
                     f'ELSEIF {mais} * {j} >= {falta} THEN "{t("Contratar", "Hire")} " + STR({mais}) '
                     f'ELSE "{t("Contratar", "Hire")} " + STR({mais}) + "{t(" + extra", " + overtime")}" END'}


def fontes(L, info, P):
    t, X, pre = L.t, L.xlsx, L.prefixo
    setor_p, n, sal, reg, horas, setor_porte = P[:6]
    sim_nao = lambda campo: {campo: {"sim": VERMELHO, "nao": CINZA_CLARO}}
    escolhido = Calc("escolhido", t("Setor escolhido", "Chosen sector"),
                     f'IF [setor] = {setor_p.ref} THEN "sim" ELSE "nao" END', S_, "dimension")
    setor = Col("setor", S_, legenda=t("Setor", "Sector"))
    grupo = Col("grupo", S_, legenda=t("Grupo", "Group"))
    ordem = Col("ordem", I, "measure")
    p44 = Col("pct44", R, "measure", t("Com contrato de 44h", "On 44h contracts"), PC0)
    destaque = Col("destaque", S_)
    F = {}
    F["a"] = Fonte("setores", X, [
        setor, Col("fase", S_, legenda=t("Jornada", "Weekly hours")), Col("forma", S_, legenda=t("Como cobrir", "Coverage")),
        Col("pct", R, "measure", t("Aumento do setor", "Sector increase"), PC),
        Col("extra_bi", R, "measure", t("R$ bi a mais por mês", "Extra R$ bn per month"), BI),
        Col("folha_bi", R, "measure", t("Folha atual, R$ bi", "Current payroll, R$ bn"), BI),
        Col("vagas_mi", R, "measure", t("Vagas, milhões", "Jobs, millions"), "n#,##0.0"), destaque,
        Col("no_ranking", S_), Col("cenario", S_), Col("ordem_cenario", I, "measure")],
        calcs=[Calc("pct_total", t("Aumento da folha", "Payroll increase"), "SUM([extra_bi]) / SUM([folha_bi])", formato=PC),
               Calc("ano_bi", t("R$ bi a mais por ano", "Extra R$ bn per year"), "SUM([extra_bi]) * 12",
                    formato="n#,##0")],
        paletas=sim_nao("destaque"), prefixo=pre)
    F["comp"] = Fonte("composicao", X, [
        setor, Col("medida", S_, legenda=t("Medida", "Measure")), Col("quem", S_, legenda=t("Comparação", "Comparison")),
        Col("valor", R, "measure", t("Valor", "Value"), PC0), Col("ordem_medida", I, "measure"),
        Col("ordem_quem", I, "measure")], calcs=[escolhido],
        paletas={"quem": {t("Neste setor", "This sector"): VERMELHO, t("Média geral", "Overall average"): CINZA_MED}},
        prefixo=pre)
    F["ind"] = Fonte("indicadores", X, [
        setor, Col("pct40", R, "measure", t("Aumento da folha em 40h", "Payroll increase at 40h"), PC),
        Col("pessoas44", R, "measure", t("Com contrato de 44h", "On 44h contracts"), PC0),
        Col("extra40", R, "measure", t("R$ bi a mais por mês em 40h", "Extra R$ bn per month at 40h"), BI),
        Col("no_ranking", S_), Col("conta", S_, legenda=t("A conta", "The maths"))],
        calcs=[escolhido], paletas=sim_nao("escolhido"), prefixo=pre)
    F["sal"] = Fonte("salarios_setor", X, [
        setor, grupo, ordem, Col("salario", R, "measure", t("Salário médio", "Average salary"), RS)], calcs=[escolhido],
        paletas={"grupo": {t("Contrato de 44h", "44h contract"): VERMELHO, t("Abaixo de 44h", "Below 44h"): CINZA_CLARO}},
        prefixo=pre)
    F["quem"] = Fonte("quem", X, [
        Col("bloco", S_, legenda=t("Bloco", "Block")), grupo, Col("ordem_bloco", I, "measure"), ordem, p44,
        Col("salh44", R, "measure", t("Salário-hora 44h", "Hourly pay 44h"), 'n"R$ "#,##0.00'),
        Col("salh_menos", R, "measure", t("Salário-hora abaixo", "Hourly pay below"), 'n"R$ "#,##0.00'), destaque],
        paletas=sim_nao("destaque"), prefixo=pre)
    F["faixa"] = Fonte("faixa", X, [grupo, ordem, p44, destaque], paletas=sim_nao("destaque"), prefixo=pre)
    F["sexo"] = Fonte("sexo_setor", X, [setor, ordem, Col("sexo", S_, legenda=t("Sexo", "Sex")), p44],
                      paletas={"sexo": {t("Mulheres", "Women"): VERMELHO, t("Homens", "Men"): CINZA_MED}}, prefixo=pre)
    esc_porte = Calc("escolhido_porte", t("Setor escolhido", "Chosen sector"),
                     f'IF [setor] = {setor_porte.ref} THEN "sim" ELSE "nao" END', S_, "dimension")
    F["porte"] = Fonte("porte", X, [setor, grupo, ordem, Col("serie", S_, legenda=t("Série", "Series")),
                                    Col("valor", R, "measure", t("Aumento da folha", "Payroll increase"), PC)],
                       paletas={"serie": {t("Observado", "Observed"): VERMELHO,
                                          t("Com o mesmo mix de setores do Brasil", "With Brazil's sector mix"):
                                              CINZA_CLARO}}, calcs=[esc_porte], prefixo=pre)
    F["fatia"] = Fonte("porte_fatia", X, [setor, grupo, ordem,
                                          Col("fatia", R, "measure", t("Fatia do R$", "Share of R$"), PC0)],
                       calcs=[esc_porte], prefixo=pre)
    F["simples"] = Fonte("simples", X, [setor, Col("medida", S_, legenda=t("Medida", "Measure")), Col("ordem_medida", I, "measure"),
                                        grupo, ordem, Col("valor", R, "measure", t("Valor", "Value"), PC)],
                         paletas={"grupo": {"Simples Nacional": VERMELHO, "Simples (small-firm regime)": VERMELHO,
                                            t("Demais empresas", "Other firms"): CINZA_CLARO}}, calcs=[esc_porte],
                         prefixo=pre)
    ramo = Col("ramo", S_, legenda=t("Ramo", "Industry"))
    F["ra"] = Fonte("ramo_aumento", X, [
        setor, ramo, ordem, Col("pct", R, "measure", t("Aumento da folha em 40h", "Payroll increase at 40h"), PC),
        Col("tipo", S_), Col("vinculos_mil", R, "measure", t("Vínculos, mil", "Jobs, thousand"), "n#,##0")],
        calcs=[escolhido], paletas={"tipo": {"setor": CINZA_TXT, "ramo": CINZA_CLARO}}, prefixo=pre)
    faixas = [v[L.en] for v in D.ROTULOS["horas"].values()]
    F["rh"] = Fonte("ramo_horas", X, [
        setor, ramo, ordem, Col("faixa", S_, legenda=t("Horas no contrato", "Contract hours")),
        Col("ordem_faixa", I, "measure"), Col("parcela", R, "measure", t("Parcela dos vínculos", "Share of jobs"), PC0)],
        calcs=[escolhido], paletas={"faixa": dict(zip(faixas, ("#E6E3E0", CINZA_CLARO, "#A9A5A1", CINZA_MED, VERMELHO)))},
        prefixo=pre)
    F["rc"] = Fonte("ramo_caged", X, [
        setor, Col("mes", S_, legenda=t("Mês", "Month")), ordem, Col("movimento", S_, legenda=t("Movimento", "Movement")),
        Col("mil", R, "measure", t("Mil por mês", "Thousand per month"), "n#,##0")], calcs=[escolhido],
        paletas={"movimento": {t("Contratações", "Hires"): VERMELHO, t("Desligamentos", "Separations"): CINZA_MED}},
        prefixo=pre)
    F["rk"] = Fonte("ramo_kpi", X, [
        setor, Col("adm_mes_mil", R, "measure", t("Contratações por mês, mil", "Hires per month, thousand"), "n#,##0"),
        Col("rotatividade", R, "measure", t("Desligamentos em 12 meses por vínculo", "Separations per job"), PC0),
        Col("vagas_mil", R, "measure", t("Vagas para as 40h, mil", "Jobs for 40h, thousand"), "n#,##0"),
        Col("semanas", R, "measure", t("Semanas de contratação", "Weeks of hiring"), "n#,##0")], calcs=[escolhido],
        prefixo=pre)
    F["uf"] = Fonte("estados", X, [
        Col("pais", S_, legenda=t("País", "Country"), geo="[Country].[ISO3166_2]"),
        Col("uf", S_, legenda=t("Estado", "State"), geo="[State].[Name]"), Col("sigla", S_),
        Col("aumento", R, "measure", t("Aumento da folha", "Payroll increase"), PC),
        Col("fatia", R, "measure", t("Fatia do R$ a mais", "Share of the extra R$"), PC0),
        Col("extra_mi", R, "measure", t("R$ mi a mais por mês", "Extra R$ m per month"), "n#,##0"), destaque],
        paletas=sim_nao("destaque"), prefixo=pre)
    F["mundo"] = Fonte("paises_mapa", X, [
        Col("geo", S_, legenda=t("País", "Country"), geo="[Country].[Name]"),
        Col("horas", R, "measure", t("Horas por ano", "Hours per year"), "n#,##0")], prefixo=pre)
    nomes = [D.PAISES[c][L.en] for c in ("BRA", "USA", "DEU")]
    F["serie"] = Fonte("paises_serie", X, [
        Col("pais", S_, legenda=t("País", "Country")), Col("ano", I, legenda=t("Ano", "Year")),
        Col("horas", R, "measure", t("Horas por ano", "Hours per year"), "n#,##0")],
        paletas={"pais": dict(zip(nomes, (VERMELHO, CINZA_MED, CINZA_CLARO)))}, prefixo=pre)

    # ----- sua empresa: tudo em função dos parâmetros
    mult = "CASE " + reg.ref + " " + " ".join(f'WHEN "{nome}" THEN {info["mult"][k]!r}'
                                              for k, nome in info["regimes"].items()) + " END"
    base = f"{n.ref} * {sal.ref} * ({mult})"
    ac = info["ac"]
    peso_he = info["peso_hora_extra"]
    fator = lambda nova: f"MAX(0, {horas.ref} / {nova} - 1)"   # acréscimo para quem tem esse contrato
    f40 = fator("40.0")
    um = "MIN([um]) * "
    lim = info["limite_art8"]
    F["emp"] = Fonte("empresa", X, [Col("um", I, "measure")], calcs=[
        Calc("folha", t("Custo hoje", "Cost today"), f"{um}{base}", formato=RS),
        Calc("c42", t("A mais nas 42h", "Extra at 42h"), f"{um}{base} * {fator('42.0')}", formato=RS),
        Calc("c40", t("A mais nas 40h", "Extra at 40h"), f"{um}{base} * {f40}", formato=RS),
        Calc("gente", t("Pessoas a contratar", "Hires needed"), f"MIN([um]) * CEILING(ROUND({n.ref} * {f40}, 6))",
             formato="n#,##0"),
        Calc("aviso", t("Aviso", "Note"),
             f'IF [um] = 1 AND {sal.ref} >= {lim:.2f} THEN '
             + t(f'"Com diploma superior e salário a partir de R$ {L.num(lim, 0)}, a emenda não vale (art. 8º)."',
                 f'"With a college degree and pay from R$ {L.num(lim, 0)}, the amendment does not apply (art. 8)."')
             + f' ELSEIF [um] = 1 AND {horas.ref} <= 40 THEN '
             + t('"Com 40h ou menos, as horas não mudam; a segunda folga semanal vale (art. 7º, XV)."',
                 '"At 40h or less, hours do not change; the second weekly rest day applies (art. 7, XV)."')
             + ' ELSE "" END', S_, "dimension")], prefixo=pre)
    F["linha"] = Fonte("empresa_linha", X, [
        Col("jornada", S_, legenda=t("Jornada", "Weekly hours")), ordem, Col("modo", S_, legenda=t("Como cobrir", "Coverage")),
        Col("nova", I, "measure"), Col("peso_modo", R, "measure")], calcs=[
        Calc("custo_linha", t("A mais por mês", "Extra per month"),
             f"MAX(0, {horas.ref} / FLOAT(MIN([nova])) - 1) * MIN([peso_modo]) * {base}", formato=RS)],
        paletas={"modo": {t("Contratando", "Hiring"): VERMELHO, t("Hora extra", "Overtime"): CINZA_MED}}, prefixo=pre)
    soma_reg = "CASE " + reg.ref + " " + " ".join(f'WHEN "{nome}" THEN SUM([c_{k}])'
                                                  for k, nome in info["regimes"].items()) + " END"
    F["conta"] = Fonte("empresa_conta", X, [
        Col("componente", S_, legenda=t("Parte do custo", "Cost item")), ordem, destaque] +
        [Col(f"c_{k}", R, "measure") for k in info["regimes"]], calcs=[
        Calc("valor_conta", t("R$ por mês", "R$ per month"), f"({soma_reg}) * {n.ref} * {sal.ref} * IIF(MIN([ordem]) = 4, {f40}, 1)",
             formato=RS)],
        paletas=sim_nao("destaque"), prefixo=pre)
    F["opcao"] = Fonte("empresa_opcao", X, [Col("opcao", S_, legenda=t("Opção", "Option")), ordem], calcs=[
        Calc("custo_opcao", t("A mais por mês nas 40h", "Extra per month at 40h"),
             f"IF MIN([ordem]) = 1 THEN CEILING(ROUND({n.ref} * {f40}, 6)) * {sal.ref} * ({mult}) "
             f"ELSE {base} * {f40} * {peso_he!r} END", formato=RS)], prefixo=pre)
    v = contas_virada(info, P, t)
    F["emp"].calcs += [   # números da página "Extra ou contratar"
        Calc("v_falta", t("Horas para cobrir", "Hours to cover"), f"{um}{v['falta']}", formato="n#,##0"),
        Calc("v_virada", t("Extra compensa até", "Overtime pays up to"), f"{um}INT(MIN({v['virada']}, {v['j']}))", formato="n#,##0"),
        Calc("v_maxima", t("Equipe de até", "Team of up to"), f'IF [um] = 1 THEN {v["maxima"]} END', S_, "dimension"),
        Calc("v_saida", t("Saída mais barata", "Cheapest way"), f'IF [um] = 1 THEN {v["saida"]} END', S_, "dimension"),
        Calc("v_custo", t("A mais por mês na saída", "Extra per month, cheapest"), f"{um}{v['custo_melhor']}", formato=RS)]
    F["vh"] = Fonte("virada", X, [Col("hora", I, legenda=t("Horas por semana para cobrir", "Weekly hours to cover"))], calcs=[
        Calc("cabe", t("Cabe na jornada", "Within the week"), f'IIF([hora] <= {v["j"]}, "sim", "nao")', S_, "dimension"),
        Calc("custo_hora", t("A mais por mês", "Extra per month"), f"MIN(MIN([hora]) * {v['extra']}, {v['contratar']})", formato=RS),
        Calc("quem_ganha", t("Saída mais barata", "Cheapest way"),
             f'IF [hora] = {v["sobra"]} THEN "voce" ELSEIF [hora] <= {v["virada"]} THEN "extra" ELSE "contratar" END', S_, "dimension"),
        Calc("rotulo_voce", t("Você", "You"), f'IF [hora] = {v["sobra"]} THEN "{t("Você", "You")}" ELSE "" END', S_, "dimension")],
        paletas={"quem_ganha": {"voce": PRETO, "extra": CINZA_CLARO, "contratar": VERMELHO}}, prefixo=pre)
    pp = f"ROUND({v['por_pessoa']}, 1)"
    F["vo"] = Fonte("virada_opcao", X, [Col("chave", S_), Col("saida", S_, legenda=t("Saída", "Option")), ordem], calcs=[
        Calc("existe", t("Existe", "Exists"), f'IIF(ISNULL({v["equipe"]}), "nao", "sim")', S_, "dimension"),
        Calc("equipe_txt", t("Pessoas", "People"), f'STR({v["equipe"]}) + "{t(" pessoas", " people")}"', S_, "dimension"),
        Calc("extra_txt", t("Extra por pessoa", "Overtime per person"),
             f'IF {v["por_pessoa"]} = 0 THEN "{t("sem extra", "no overtime")}" ELSE '
             + (f'STR({pp})' if L.en else f'REPLACE(STR({pp}), ".", ",")')
             + f' + "{t("h extras cada", "h extra each")}" + IIF({v["por_pessoa"]} > {info["limite_extra"]}, '
             f'"{t(": acima da lei", ": over the limit")}", "") END', S_, "dimension"),
        Calc("custo_saida", t("A mais por mês", "Extra per month"), f"MIN({v['custo']})", formato=RS),
        Calc("e_a_menor", t("A mais barata", "Cheapest"),
             f'IIF(ABS({v["custo"]} - {v["menor"]}) < 0.005 AND {v["por_pessoa"]} <= {info["limite_extra"]}, "sim", "nao")',
             S_, "dimension")], paletas=sim_nao("e_a_menor"), prefixo=pre)
    F["cf"] = Fonte("conf_faixas", X, [
        Col("estudo", S_, legenda=t("Estudo", "Study")), ordem,
        Col("minimo", R, "measure", t("R$ bi por ano", "R$ bn per year"), "n#,##0"), Col("largura", R, "measure"),
        Col("nosso", S_), Col("faixa", S_, legenda=t("Faixa", "Range"))], paletas=sim_nao("nosso"), prefixo=pre)
    F["cp"] = Fonte("conf_pontos", X, [
        Col("indicador", S_, legenda=t("Indicador", "Indicator")), ordem, Col("quem", S_, legenda=t("Quem", "Who")),
        Col("valor", R, "measure", t("Valor", "Value"), PC)],
        paletas={"quem": {t("Estudo", "Study"): CINZA_MED, t("Nosso", "Ours"): VERMELHO}}, prefixo=pre)
    F["lk"] = Fonte("links", X, [
        Col("estudo", S_, legenda=t("Fonte", "Source")), Col("ano", S_, legenda=t("Ano", "Year")),
        Col("url", S_), ordem, Col("abrir", S_, legenda=t("Link", "Link")),
        Col("quem", S_, legenda=t("Quem fez", "Made by"))], prefixo=pre)
    return F


# ---------------------------------------------------------------- páginas
def kpi_fixo(p, caixa, txt, cor="white"):
    """Número fixo desenhado no fundo (quando não depende de filtro)."""
    x0, y0, x1, y1 = caixa
    p.texto((x0 + x1) / 2, (y0 + y1) / 2 + 2, txt, 27, "r", cor, "mm")


def paginas(L, info, F, P):
    t, N = L.t, L.num
    setor_p, n_p, sal_p, reg_p, horas_p, porte_p, limite_p, benef_p = P
    MENU = [("setores", t("Setores", "Sectors")), ("setor", t("Seu setor", "Your sector")),
            ("ramo", t("Seu ramo", "Your industry")),
            ("quem", t("Quem faz 44h", "Who works 44h")), ("porte", t("Porte", "Firm size")),
            ("mapas", t("Mapas", "Maps")), ("empresa", t("Sua empresa", "Your firm")),
            ("virada", t("Extra ou contratar", "Overtime or hire")),
            ("conferencia", t("Conferência", "Checks"))]
    nomes = dict(MENU)
    marca = Marca(t("Vasco Política", "Vasco Politics"), LOGO, t(
        "Empresa fictícia. Dados públicos: RAIS 2025 (MTE) e PNAD Contínua (IBGE). Setor privado com carteira e "
        "domésticos. Contrato de 44h não é o mesmo que escala 6x1.",
        "Fictional company. Public data: RAIS 2025 (MTE) and PNAD Contínua (IBGE). Formal private sector and domestic "
        "workers. A 44h contract is not the same as a 6-day schedule."), x_menu=340)
    out = []

    def nova(chave):
        i = [c for c, _ in MENU].index(chave)
        prox = t("Voltar ao início", "Back to start") if i == len(MENU) - 1 else \
            f"{t('Próximo', 'Next')}: {MENU[i + 1][1]}"
        return Pagina(chave, marca, MENU, proximo=prox + " »")

    def fim(pn):
        for (c, _), ret in zip(MENU, menu_caixas(MENU, marca.x_menu)):
            if c != pn.chave:
                pn.botao(c, ret)
        i = [c for c, _ in MENU].index(pn.chave)
        pn.botao(MENU[(i + 1) % len(MENU)][0], (1150, 762, 1390, 792))
        out.append(pn)

    def barras(nome, f, linhas, medida, cor=CINZA_CLARO, cor_campo=None, filtros=(), ordem=None, larg=None, **kw):
        return Planilha(nome, f, linhas=linhas, colunas=[medida], cor=None if cor_campo else cor, cor_campo=cor_campo,
                        texto=medida, rotulos=True, todos_rotulos=True, filtros=list(filtros), ordem=ordem,
                        eixos=[Eixo(medida, "cols", mostrar=False, minimo=0)], larg_cab=larg, **kw)

    def pontos(nome, f, linhas, medida, cor_campo, filtros=(), ordem=None, larg=None, minimo=0, **kw):
        return Planilha(nome, f, linhas=linhas, colunas=[medida], marca="Circle", cor_campo=cor_campo, texto=medida,
                        rotulos=True, todos_rotulos=True, filtros=list(filtros), ordem=ordem, tamanho="1.6",
                        eixos=[Eixo(medida, "cols", mostrar=False, minimo=minimo)], larg_cab=larg, **kw)

    c40, he40 = info["total"][("40", "contratar")], info["total"][("40", "hora_extra")]
    ac40 = info["ac"]["40"]["contratar"]

    # ---------- 1. Setores
    a = F["a"]
    top = info["ordem"][:2]
    pib = info["nosso_ano"][0] / D.PIB_2025_BI
    p = nova("setores")
    p.titulo(t(f"Jornada de 40h: {L.setor(top[0]).lower()} e {L.setor(top[1]).lower()} têm o maior aumento da folha",
               f"40-hour week: {L.setor(top[0]).lower()} and {L.setor(top[1]).lower()} see the largest payroll increase"),
             t(f"Contratando, a folha sobe R$ {N(c40[0])} bi por mês ({L.pct(c40[1])} da folha; no ano, {L.pct(pib)} do PIB "
               f"de 2025); com hora extra, R$ {N(he40[0])} bi. Custo bruto, antes de ajustes de produtividade, preço ou "
               "emprego. A conta é das 4 horas a menos: a segunda folga (fim da 6x1) não entra.",
               f"Hiring, payroll rises R$ {N(c40[0])} bn a month ({L.pct(c40[1])} of payroll; over a year, {L.pct(pib)} of "
               f"2025 GDP); with overtime, R$ {N(he40[0])} bn. Gross cost, before productivity, price or employment "
               "adjustments. It covers the 4 fewer hours: the second day off (end of the 6-day week) is not included."),
             largura=940)
    kp = p.faixa_kpi(20, 165, 1380, 255, [t("R$ bilhões a mais por mês", "Extra R$ billion per month"),
                                          t("Aumento sobre a folha", "Increase over payroll"),
                                          t("R$ bilhões a mais por ano", "Extra R$ billion per year"),
                                          t("Vagas: teto mecânico, não previsão (milhões)", "Jobs: mechanical ceiling, not a forecast (m)")])
    p.cartao(20, 270, 760, 750, t("Quanto a folha do setor sobe", "How much the sector's payroll rises"),
             t("Clique num setor e depois em “Seu setor” para ver o porquê.",
               "Click a sector, then “Your sector”, to see why."))
    p.cartao(775, 270, 1380, 750, t("Quanto isso dá em reais", "What it means in reais"),
             t("R$ bilhões a mais por mês", "Extra R$ billion per month"))
    pn = Painel("setores", nomes["setores"], p.salvar(L.fundos))
    fases = [Filtro(a.d("fase"), ["40h"], todas=True), Filtro(a.d("forma"), [t("Contratando", "Hiring")], todas=True)]
    no_rank = [Filtro(a.d("no_ranking"), ["sim"])]
    for i, campo in enumerate((a.soma("extra_bi"), a.calc("pct_total"), a.calc("ano_bi"), a.soma("vagas_mi"))):
        pn.planilha(kpi(f"Setores: número {i + 1}", a, campo, filtros=fases), kp[i])
    ordem = (a.d("setor"), a.soma("pct"), "DESC")
    rank = barras("Setores: ranking", a, [a.d("setor")], a.soma("pct"), cor_campo=a.d("destaque"),
                  filtros=fases + no_rank, ordem=ordem, larg=[230])
    reais = barras("Setores: reais", a, [a.d("setor")], a.soma("extra_bi"), cor_campo=a.d("destaque"),
                   filtros=fases + no_rank, ordem=ordem, cabecalho=False)
    pn.planilha(rank, (30, 335, 750, 740))
    pn.planilha(reais, (790, 335, 1370, 740))
    pn.filtro(rank, a.d("fase"), (1000, 100, 1180, 148), modo="radiolist", tudo=False)
    pn.filtro(rank, a.d("forma"), (1200, 100, 1380, 148), modo="radiolist", tudo=False)
    pn.acao(rank, a.d("setor"), setor_p)
    pn.acao(reais, a.d("setor"), setor_p)
    fim(pn)

    # ---------- 2. Seu setor
    comp, ind, sal = F["comp"], F["ind"], F["sal"]
    p = nova("setor")
    p.titulo(t("Por que o seu setor sobe esse tanto?", "Why does your sector go up this much?"),
             t(f"O aumento é a fatia da folha que vai para quem tem contrato de 44h, vezes {L.pct(ac40, 0)}: contratando "
               "para chegar às 40h, cada hora fica 10% mais cara. Quem tem contrato de 44h ganha menos, por isso a fatia "
               "da folha é menor que a fatia de pessoas.",
               f"The increase is the share of payroll paid to people on 44h contracts, times {L.pct(ac40, 0)}: hiring "
               "to reach 40h makes each hour 10% dearer. People on 44h contracts earn less, so their payroll share is "
               "smaller than their headcount share."), largura=1020)
    kp = p.faixa_kpi(20, 165, 1380, 255, [t("Aumento da folha em 40h, contratando", "Payroll increase at 40h, hiring"),
                                          t("Têm contrato de 44h", "On 44h contracts"),
                                          t("R$ bilhões a mais por mês", "Extra R$ billion per month"),
                                          t("A conta: fatia da folha × 10%", "The maths: payroll share × 10%")])
    p.cartao(20, 270, 690, 750, t("O que compõe o aumento", "What makes up the increase"),
             t("Setor escolhido (vermelho) contra a média geral (cinza)", "Chosen sector (red) against the overall "
               "average (grey)"))
    p.cartao(705, 270, 1380, 500, t("Salário médio no setor", "Average salary in the sector"),
             t("Contrato de 44h contra contratos menores", "44h contracts against shorter ones"))
    p.cartao(705, 515, 1380, 750, t("Onde o setor fica entre os dez", "Where the sector sits among the ten"),
             t("Aumento da folha em 40h, contratando", "Payroll increase at 40h, hiring"))
    pn = Painel("setor", nomes["setor"], p.salvar(L.fundos))
    esc = lambda f: [Filtro(f.calc("escolhido"), ["sim"])]
    for i, campo in enumerate((ind.soma("pct40"), ind.soma("pessoas44"), ind.soma("extra40"))):
        pn.planilha(kpi(f"Setor: número {i + 1}", ind, campo, filtros=esc(ind)), kp[i])
    pn.planilha(kpi("Setor: conta", ind, ind.d("conta"), tam=20, filtros=esc(ind)), kp[3])
    pn.planilha(pontos("Setor: composição", comp, [comp.d("medida"), comp.d("quem")], comp.soma("valor"), comp.d("quem"),
                       filtros=esc(comp), ordem=[(comp.d("medida"), comp.minimo("ordem_medida"), "ASC"),
                                                 (comp.d("quem"), comp.minimo("ordem_quem"), "ASC")],
                       larg=[200, 100], minimo=0.3),
                (35, 340, 675, 740))
    pn.planilha(barras("Setor: salário", sal, [sal.d("grupo")], sal.soma("salario"), cor_campo=sal.d("grupo"),
                       filtros=esc(sal), ordem=(sal.d("grupo"), sal.minimo("ordem"), "ASC"), larg=[130]),
                (720, 330, 1365, 490))
    pn.planilha(Planilha("Setor: entre os dez", ind, colunas=[ind.soma("pct40")], marca="Circle", detalhe=[ind.d("setor")],
                         cor_campo=ind.calc("escolhido"), tamanho="1.8", filtros=[Filtro(ind.d("no_ranking"), ["sim"])],
                         eixos=[Eixo(ind.soma("pct40"), "cols", titulo="", minimo=0)]), (720, 575, 1365, 740))
    pn.parametro(setor_p, (1080, 100, 1380, 150))
    fim(pn)

    # ---------- 2b. Seu ramo
    ra, rh, rc, rk = F["ra"], F["rh"], F["rc"], F["rk"]
    r07 = info["ramos"]["07"]
    minusc = lambda s: s[0].lower() + s[1:]
    baixo, alto = min(r07, key=r07.get), max(r07, key=r07.get)
    com = info["ramo_kpi"][L.setor("04")]
    p = nova("ramo")
    p.titulo(t("Dentro do setor, o ramo muda a conta", "Within a sector, the industry changes the bill"),
             t(f"Em {minusc(L.setor('07'))}, o aumento vai de {L.pct(r07[baixo])} ({D.DIVISOES[baixo][0].lower()}, com "
               f"muita gente abaixo de 40h) a {L.pct(r07[alto])} ({D.DIVISOES[alto][0].lower()}). A rotatividade ajuda: no "
               f"comércio, as vagas para chegar às 40h equivalem a {N(com['semanas'], 0)} semanas de contratações normais. "
               "Domésticos não aparecem: não estão na RAIS nem no CAGED.",
               f"In {minusc(L.setor('07'))}, the increase ranges from {L.pct(r07[baixo])} ({D.DIVISOES[baixo][1].lower()}, "
               f"with many below 40h) to {L.pct(r07[alto])} ({D.DIVISOES[alto][1].lower()}). Turnover helps: in retail "
               f"and wholesale, the jobs needed for 40h equal {N(com['semanas'], 0)} weeks of normal hiring. Domestic "
               "workers are not shown: they are not in RAIS or CAGED."), largura=1020)
    kp = p.faixa_kpi(20, 165, 1380, 255, [t("Contratações por mês hoje (mil)", "Hires per month today (thousand)"),
                                          t("Desligamentos em 12 meses, por vínculo", "Separations in 12 months, per job"),
                                          t("Vagas para chegar às 40h (mil, teto)", "Jobs needed for 40h (thousand, ceiling)"),
                                          t("Semanas de contratação normal", "Weeks of normal hiring")])
    p.cartao(20, 270, 900, 750, t("Horas no contrato e aumento, por ramo", "Contract hours and increase, by industry"),
             t(f"Os {D.RAMOS_POR_SETOR} ramos com mais vínculos. À esquerda, horas no contrato: vermelho 44h; cinza, do "
               "escuro ao claro, 41-43h, 37-40h, 31-36h e 30h ou menos. À direita, aumento em 40h, contratando.",
               f"The {D.RAMOS_POR_SETOR} industries with most jobs. Left, contract hours: red 44h; grey, dark to light, "
               "41-43h, 37-40h, 31-36h and 30h or less. Right, increase at 40h, hiring."))
    p.cartao(915, 270, 1380, 750, t("Contratações e desligamentos", "Hires and separations"),
             t(f"Por mês, em milhares (CAGED, {info['caged'][0]} a {info['caged'][1]}). Vermelho: contratações.",
               f"Per month, in thousands (CAGED, {info['caged'][0]} to {info['caged'][1]}). Red: hires."))
    pn = Painel("ramo", nomes["ramo"], p.salvar(L.fundos))
    for i, campo in enumerate((rk.soma("adm_mes_mil"), rk.soma("rotatividade"), rk.soma("vagas_mil"), rk.soma("semanas"))):
        pn.planilha(kpi(f"Ramo: número {i + 1}", rk, campo, filtros=esc(rk)), kp[i])
    ordem_r = (ra.d("ramo"), ra.minimo("ordem"), "ASC")
    pn.planilha(Planilha("Ramo: horas", rh, linhas=[rh.d("ramo")], colunas=[rh.soma("parcela")], cor_campo=rh.d("faixa"),
                         filtros=esc(rh), ordem=[(rh.d("ramo"), rh.minimo("ordem"), "ASC"),
                                                 (rh.d("faixa"), rh.minimo("ordem_faixa"), "ASC")],
                         eixos=[Eixo(rh.soma("parcela"), "cols", mostrar=False, minimo=0, maximo=1)], larg_cab=[215]),
                (35, 335, 620, 740))
    pn.planilha(barras("Ramo: aumento", ra, [ra.d("ramo")], ra.soma("pct"), cor_campo=ra.d("tipo"), filtros=esc(ra),
                       ordem=ordem_r, cabecalho=False), (630, 335, 885, 740))
    pn.planilha(Planilha("Ramo: CAGED", rc, colunas=[rc.d("mes")], linhas=[rc.soma("mil")], marca="Line",
                         cor_campo=rc.d("movimento"), filtros=esc(rc), ordem=(rc.d("mes"), rc.minimo("ordem"), "ASC"),
                         eixos=[Eixo(rc.soma("mil"), "rows", titulo="", minimo=0)]), (930, 335, 1365, 740))
    pn.parametro(setor_p, (1080, 100, 1380, 150))
    fim(pn)

    # ---------- 3. Quem faz 44h
    q, fx, sx = F["quem"], F["faixa"], F["sexo"]
    nac = info["nacional"]
    h44, hm = nac["salario_44h"] / (nac["horas_44h"] * 5), nac["salario_menos"] / (nac["horas_menos"] * 5)
    p = nova("quem")
    p.titulo(t("O contrato de 44h concentra quem ganha menos", "44h contracts concentrate the lowest paid"),
             t(f"Quem tem contrato de 44h ganha R$ {N(h44, 2)} por hora; quem tem contrato menor, R$ {N(hm, 2)}. "
               f"Com até 2 salários mínimos, mais de 8 em cada 10 estão nas 44h; acima de 10, menos de 4. O tempo livre só "
               "vem se a empresa contratar: com hora extra, a pessoa segue nas 44h e ganha renda, não tempo.",
               f"People on 44h contracts earn R$ {N(h44, 2)} an hour; on shorter contracts, R$ {N(hm, 2)}. "
               f"Up to 2 minimum wages, over 8 in 10 are on 44h; above 10, fewer than 4. Free time only comes if the "
               "firm hires: with overtime, people stay on 44h and gain income, not time."))
    kp = p.faixa_kpi(20, 165, 1380, 255, [t("Salário por hora, contrato de 44h", "Hourly pay, 44h contract"),
                                          t("Salário por hora, contrato menor", "Hourly pay, shorter contract"),
                                          t("Horas livres a mais por ano, se a empresa contratar", "Extra free hours a year, if the firm hires"),
                                          t("Com contrato de 44h (milhões; informais fora)", "On 44h contracts (millions; informal excluded)")])
    for caixa, txt, cor in ((kp[0], f"R$ {N(h44, 2)}", VERMELHO), (kp[1], f"R$ {N(hm, 2)}", "white"),
                            (kp[2], N(info["horas_livres"], 0), "white"), (kp[3], N(info["pessoas44_mi"]), "white")):
        kpi_fixo(p, caixa, txt, cor)
    p.cartao(20, 270, 690, 750, t("Quem tem contrato de 44h", "Who is on a 44h contract"),
             t(f"Linha tracejada: média de todos ({L.pct(nac['pct_44h'], 0)})",
               f"Dashed line: overall average ({L.pct(nac['pct_44h'], 0)})"))
    p.cartao(705, 270, 1380, 470, t("Por faixa de salário", "By pay band"),
             t("Salário em múltiplos do mínimo; com contrato de 44h", "Pay in minimum wages; on 44h contracts"))
    p.cartao(705, 485, 1380, 750, t("Homem ou mulher? Depende do setor", "Men or women? It depends on the sector"),
             t("Com contrato de 44h. Dentro do setor, a diferença some.", "On 44h contracts. Within a sector, the gap "
               "disappears."))
    pn = Painel("quem", nomes["quem"], p.salvar(L.fundos))
    pn.planilha(pontos("Quem: grupos", q, [q.d("bloco"), q.d("grupo")], q.soma("pct44"), q.d("destaque"),
                       ordem=[(q.d("bloco"), q.minimo("ordem_bloco"), "ASC"), (q.d("grupo"), q.minimo("ordem"), "ASC")],
                       larg=[110, 170], linha_ref=(q.soma("pct44"), nac["pct_44h"], ""), minimo=0.4), (35, 335, 675, 740))
    pn.planilha(barras("Quem: faixa", fx, [fx.d("grupo")], fx.soma("pct44"), cor_campo=fx.d("destaque"),
                       ordem=(fx.d("grupo"), fx.minimo("ordem"), "ASC"), larg=[170]), (720, 330, 1365, 462))
    pn.planilha(pontos("Quem: sexo", sx, [sx.d("setor"), sx.d("sexo")], sx.soma("pct44"), sx.d("sexo"),
                       ordem=(sx.d("setor"), sx.minimo("ordem"), "ASC"), larg=[170, 80], minimo=0.3),
                (720, 540, 1365, 742))
    fim(pn)

    # ---------- 4. Porte
    po, fa, si = F["porte"], F["fatia"], F["simples"]
    pq, gd = info["porte"]["1-4"], info["porte"]["1000+"]
    p = nova("porte")
    p.titulo(t("A empresa pequena tem aumento maior, mas a maior parte dos reais está nas grandes",
               "Small firms see a bigger increase, but most of the reais are in big ones"),
             t(f"Aumento da folha em 40h, contratando: {L.pct(pq)} no estabelecimento com 1 a 4 empregados e {L.pct(gd)} "
               "no de 1.000 ou mais (tamanho do estabelecimento, não do grupo). Sem as medidas do art. 5º para MEI, ME e "
               "EPP, que dependem de lei complementar e exigem manter o emprego. Escolha um setor no alto à direita.",
               f"Payroll increase at 40h, hiring: {L.pct(pq)} in workplaces with 1 to 4 employees and {L.pct(gd)} in "
               "those with 1,000 or more (workplace, not company). Excludes the art. 5 measures for small firms, which "
               "depend on a complementary law and require keeping jobs. Pick a sector at the top right."), largura=1020)
    p.cartao(20, 165, 850, 455, t("Aumento da folha por número de empregados", "Payroll increase by number of employees"),
             t("Vermelho: como é. Cinza (todos os setores): se cada tamanho tivesse o mix de setores do Brasil.",
               "Red: as it is. Grey (all sectors): if every size had Brazil's sector mix."))
    p.cartao(20, 470, 850, 750, t("De onde vêm os reais a mais", "Where the extra reais come from"),
             t("Fatia do custo a mais, por número de empregados no estabelecimento", "Share of the extra cost, by employees per workplace"))
    p.cartao(865, 165, 1380, 455, t("Simples contra as demais: contrato de 44h", "Simples against other firms: 44h contracts"),
             t("Com contrato de 44h", "On 44h contracts"))
    p.cartao(865, 470, 1380, 750, t("Simples contra as demais: aumento", "Simples against other firms: increase"),
             t("Aumento da folha em 40h, contratando", "Payroll increase at 40h, hiring"))
    pn = Painel("porte", nomes["porte"], p.salvar(L.fundos))
    escp = lambda f: [Filtro(f.calc("escolhido_porte"), ["sim"])]
    pn.planilha(Planilha("Porte: linha", po, colunas=[po.d("grupo")], linhas=[po.soma("valor")], marca="Line",
                         cor_campo=po.d("serie"), texto=po.soma("valor"), rotulos=True, filtros=escp(po),
                         ordem=(po.d("grupo"), po.minimo("ordem"), "ASC"),
                         eixos=[Eixo(po.soma("valor"), "rows", mostrar=False, minimo=0)]), (35, 225, 835, 445))
    pn.planilha(barras("Porte: fatia", fa, [fa.d("grupo")], fa.soma("fatia"), filtros=escp(fa),
                       ordem=(fa.d("grupo"), fa.minimo("ordem"), "ASC"), larg=[90]), (35, 530, 835, 740))
    for (nome, om, ret) in ((t("Porte: Simples 44h", "Size: Simples 44h"), 1, (880, 230, 1365, 445)),
                            (t("Porte: Simples aumento", "Size: Simples increase"), 2, (880, 535, 1365, 740))):
        pn.planilha(pontos(nome, si, [si.d("grupo")], si.soma("valor"), si.d("grupo"),
                           filtros=[Filtro(si.d("medida"), [info["simples_medidas"][om - 1]])] + escp(si),
                           ordem=(si.d("grupo"), si.minimo("ordem"), "ASC"), larg=[150]), ret)
    pn.parametro(porte_p, (1080, 100, 1380, 150))
    fim(pn)

    # ---------- 5. Mapas
    uf, mu, se = F["uf"], F["mundo"], F["serie"]
    sp_fatia, sp_pct = info["sp"]
    pi = info["paises"]
    p = nova("mapas")
    p.titulo(t("Onde pesa e como o Brasil se compara", "Where it weighs and how Brazil compares"),
             t(f"São Paulo concentra {L.pct(sp_fatia, 0)} do aumento em reais, mas lá o aumento ({L.pct(sp_pct)}) é dos menores. No mundo, "
               f"o Brasil trabalhou {N(pi['br'], 0)} horas por pessoa em {pi['ano']}, contra {N(pi['br_inicio'][1], 0)} "
               f"em {pi['br_inicio'][0]}.",
               f"São Paulo holds {L.pct(sp_fatia, 0)} of the increase in reais, but its rate ({L.pct(sp_pct)}) is among the lowest. "
               f"Worldwide, Brazil worked {N(pi['br'], 0)} hours per worker in {pi['ano']}, against "
               f"{N(pi['br_inicio'][1], 0)} in {pi['br_inicio'][0]}."))
    p.cartao(20, 165, 690, 520, t("Aumento da folha por estado", "Payroll increase by state"),
             t("40h, contratando; quanto mais escuro, maior. Passe o mouse para ver os reais.",
               "40h, hiring; darker means higher. Hover to see reais."))
    p.cartao(20, 535, 690, 750, t("Onde se concentra o aumento", "Where the increase is concentrated"),
             t("Fatia dos reais a mais, seis maiores estados", "Share of the extra reais, six largest states"))
    p.cartao(705, 165, 1380, 520, t("Horas trabalhadas por pessoa no ano", "Hours worked per worker per year"),
             t(f"{pi['ano']}; quanto mais escuro, mais horas. Inclui informais e conta as horas efetivas.",
               f"{pi['ano']}; darker means more hours. Includes informal work; actual hours."))
    p.cartao(705, 535, 1380, 750, t("Brasil desde 1950", "Brazil since 1950"),
             t("Brasil (vermelho), Estados Unidos e Alemanha (cinza). Fonte: Penn World Table, via OWID.",
               "Brazil (red), United States and Germany (grey). Source: Penn World Table, via OWID."))
    pn = Painel("mapas", nomes["mapas"], p.salvar(L.fundos))
    pn.planilha(Planilha(t("Mapas: Brasil", "Maps: Brazil"), uf, marca="Multipolygon", mapa=[uf.d("pais"), uf.d("uf")],
                         cor_medida=uf.soma("aumento"), dica=[uf.soma("extra_mi"), uf.soma("fatia")]),
                (35, 225, 675, 510))
    pn.planilha(barras(t("Mapas: concentração", "Maps: concentration"), uf, [uf.d("uf")], uf.soma("fatia"),
                       cor_campo=uf.d("destaque"), filtros=[Topo(uf.d("uf"), 6, "SUM([fatia])")],
                       ordem=(uf.d("uf"), uf.soma("fatia"), "DESC"), larg=[150]), (35, 590, 675, 740))
    pn.planilha(Planilha(t("Mapas: mundo", "Maps: world"), mu, marca="Multipolygon", mapa=[mu.d("geo")],
                         cor_medida=mu.soma("horas"), gradiente=("#E3DFDB", "#4A4745")),
                (720, 225, 1365, 510))
    pn.planilha(Planilha(t("Mapas: linha", "Maps: line"), se, colunas=[se.continua("ano")], linhas=[se.soma("horas")],
                         marca="Line", cor_campo=se.d("pais"),
                         eixos=[Eixo(se.soma("horas"), "rows", titulo=""), Eixo(se.continua("ano"), "cols", titulo="")]),
                (720, 590, 1365, 740))
    fim(pn)

    # ---------- 6. Sua empresa
    em, li, co, op = F["emp"], F["linha"], F["conta"], F["opcao"]
    p = nova("empresa")
    p.titulo(t("Quanto muda a folha da sua empresa?", "How much does your firm's payroll change?"),
             t("Digite quantas pessoas têm o mesmo contrato, as horas por semana dele, o salário médio e o regime. "
               "Valores por mês, com encargos, 13º e férias. Hora extra com 50% e o reflexo no descanso semanal.",
               "Type how many people share the contract, its weekly hours, their average salary and the tax regime. "
               "Monthly values, with payroll taxes, 13th salary and vacation. Overtime at 50% plus weekly rest pay."),
             largura=900)
    for x in (20, 365, 710, 1055):
        p.cartao(x, 165, x + 325, 245)
    kp = p.faixa_kpi(20, 258, 1380, 358, [t("Custo mensal hoje dessas pessoas", "Their monthly cost today"),
                                          t("A mais nas 42h, contratando", "Extra at 42h, hiring"),
                                          t("A mais nas 40h, contratando", "Extra at 40h, hiring"),
                                          t("Pessoas a contratar nas 40h (inteiras)", "Hires needed at 40h (whole people)")])
    p.cartao(20, 372, 690, 750, t("Contratar ou pagar hora extra?", "Hire or pay overtime?"),
             t("A mais por mês em cada jornada. Vermelho: contratando. Cinza: hora extra.",
               "Extra per month at each weekly limit. Red: hiring. Grey: overtime."))
    p.cartao(705, 372, 1380, 580, t("De onde vem o custo", "Where the cost comes from"),
             t("Por mês, nas 40h, contratando", "Per month, at 40h, hiring"))
    p.cartao(705, 593, 1380, 750, t("Contratando gente inteira", "Hiring whole people"),
             t("Ninguém contrata meia pessoa: a mais por mês nas 40h, sem benefícios",
               "Nobody hires half a person: extra per month at 40h, without benefits"))
    pn = Painel("empresa", nomes["empresa"], p.salvar(L.fundos))
    for x, par in zip((35, 380, 725, 1070), (n_p, horas_p, sal_p, reg_p)):
        pn.parametro(par, (x, 180, x + 295, 232))
    pn.planilha(kpi("Empresa: aviso", em, em.calc("aviso"), tam=11, cor=VERMELHO, fundo=FUNDO), (935, 92, 1385, 156))
    for i, (nome, cor) in enumerate((("folha", "#ffffff"), ("c42", "#ffffff"), ("c40", VERMELHO), ("gente", "#ffffff"))):
        pn.planilha(kpi(f"Empresa: número {i + 1}", em, em.calc(nome), tam=24, cor=cor), kp[i])
    pn.planilha(Planilha("Empresa: linha", li, colunas=[li.d("jornada")], linhas=[li.calc("custo_linha")], marca="Line",
                         cor_campo=li.d("modo"), texto=li.calc("custo_linha"), rotulos=True,
                         ordem=(li.d("jornada"), li.minimo("ordem"), "ASC"),
                         eixos=[Eixo(li.calc("custo_linha"), "rows", mostrar=False, minimo=0)]), (35, 430, 675, 740))
    pn.planilha(barras("Empresa: partes", co, [co.d("componente")], co.calc("valor_conta"), cor_campo=co.d("destaque"),
                       ordem=(co.d("componente"), co.minimo("ordem"), "ASC"), larg=[150]), (720, 430, 1365, 572))
    pn.planilha(barras("Empresa: inteira", op, [op.d("opcao")], op.calc("custo_opcao"),
                       ordem=(op.d("opcao"), op.minimo("ordem"), "ASC"), larg=[190]), (720, 650, 1365, 742))
    fim(pn)

    # ---------- 7. Extra ou contratar
    vk, vh, vo = F["emp"], F["vh"], F["vo"]
    p = nova("virada")
    p.titulo(t("Até que ponto vale pagar hora extra, e quando contratar?",
               "How far does overtime pay off, and when should you hire?"),
             t("A hora extra custa 75% a mais que a hora normal (50% e o reflexo no descanso), mas não gera benefícios. Cada "
               "contratado traz salário, encargos e benefícios pagos pela empresa (vale-alimentação, plano de saúde), mesmo "
               "que falte pouca hora. Troque os campos pelos da sua empresa.",
               "Overtime costs 75% more than a regular hour (50% plus weekly rest pay) but brings no benefits. Each hire "
               "brings salary, payroll taxes and benefits paid by the firm (meal allowance, health plan), even if only a few "
               "hours are missing. Replace the fields with your firm's."))
    larg_c, passo = 214, 229.2
    for i in range(6):
        p.cartao(20 + i * passo, 165, 20 + i * passo + larg_c, 245)
    kp = p.faixa_kpi(20, 258, 1380, 358, [t("Horas por semana para cobrir", "Weekly hours to cover"),
                                          t("Extra compensa até (horas por semana)", "Overtime pays up to (weekly hours)"),
                                          t("Só extra em equipes de até (pessoas)", "Overtime only, teams of up to (people)"),
                                          t("O mais barato sem demitir", "Cheapest without layoffs"),
                                          t("A mais por mês nessa saída", "Extra per month that way")])
    p.cartao(20, 372, 640, 750, t("Quantas horas faltam? O ponto em que contratar ganha", "How many hours are missing? Where hiring wins"),
             t("Custo por mês da saída mais barata. Cinza: hora extra. Vermelho: contratar uma pessoa.",
               "Monthly cost of the cheapest way. Grey: overtime. Red: hiring one person."))
    p.texto_quebrado(40, 428, t("Preto: a sua equipe (as horas que sobram depois das contratações que enchem uma jornada).",
                                "Black: your team (hours left after the hires that fill a whole week)."), 580, 11.5, "r",
                     CINZA_TXT, 1.3)
    p.cartao(655, 372, 1380, 750, t("E se mudar o tamanho da equipe?", "What if the team size changes?"),
             t(f"A mais por mês, com benefícios. Vermelho: a saída mais barata dentro da lei (até {info['limite_extra']}h "
               "extras por pessoa na semana).",
               f"Extra per month, with benefits. Red: the cheapest way within the law (up to {info['limite_extra']}h overtime "
               "per person a week)."))
    p.texto_quebrado(675, 700, t("Cortar gente poupa salário e benefícios, mas as horas voltam 75% mais caras. Fora da conta: "
                                 "admissão, rescisão e adicional maior por convenção coletiva.",
                                 "Cutting people saves pay and benefits, but the hours come back 75% dearer. Not included: "
                                 "hiring and severance costs, and higher overtime set by union agreements."), 685, 11.5, "r",
                     CINZA_TXT, 1.3)
    pn = Painel("virada", nomes["virada"], p.salvar(L.fundos))
    for i, par in enumerate((n_p, horas_p, limite_p, sal_p, reg_p, benef_p)):
        x = 20 + i * passo
        pn.parametro(par, (x + 12, 180, x + larg_c - 12, 232))
    for i, (nome, cor, tam) in enumerate((("v_falta", "#ffffff", 24), ("v_virada", "#ffffff", 24), ("v_maxima", "#ffffff", 24),
                                          ("v_saida", VERMELHO, 18), ("v_custo", "#ffffff", 24))):
        pn.planilha(kpi(f"Virada: número {i + 1}", vk, vk.calc(nome), tam=tam, cor=cor), kp[i])
    pn.planilha(Planilha("Virada: horas", vh, colunas=[vh.d("hora", True)], linhas=[vh.calc("custo_hora")],
                         cor_campo=vh.calc("quem_ganha"), texto=vh.calc("rotulo_voce"), rotulos=True, todos_rotulos=True,
                         filtros=[Filtro(vh.calc("cabe"), ["sim"])], eixos=[Eixo(vh.calc("custo_hora"), "rows", minimo=0)]),
                (35, 455, 625, 740))
    pn.planilha(barras("Virada: equipe", vo, [vo.d("saida"), vo.calc("equipe_txt"), vo.calc("extra_txt")], vo.calc("custo_saida"),
                       cor_campo=vo.calc("e_a_menor"), filtros=[Filtro(vo.calc("existe"), ["sim"])],
                       ordem=(vo.d("saida"), vo.minimo("ordem"), "ASC"), larg=[195, 75, 110]), (670, 430, 1365, 695))
    fim(pn)

    # ---------- 8. Conferência
    cf, cp, lk = F["cf"], F["cp"], F["lk"]
    nosso = info["nosso_ano"]
    p = nova("conferencia")
    p.titulo(t("Dá para confiar nesses números?", "Can you trust these numbers?"),
             t(f"Comparamos com estudos publicados e com os totais oficiais. Os {L.pct(c40[1])} são sobre toda a folha, com "
               f"domésticos; por vínculo CLT, como o Ipea mede, dá {L.pct(D.ESTUDOS['ipea'][1], 2)}. As contas têm teste "
               "automático.",
               f"We compared them with published studies and official totals. The {L.pct(c40[1])} is over the whole "
               f"payroll, with domestic workers; per formal job, as Ipea measures it, it is "
               f"{L.pct(D.ESTUDOS['ipea'][1], 2)}. The calculations have automated tests."))
    p.cartao(20, 165, 690, 450, t("Custo por ano nas 40h, R$ bilhões", "Yearly cost at 40h, R$ billion"),
             t("Barra: de contratar a pagar hora extra. Vermelho: o nosso.", "Bar: from hiring to overtime. Red: ours."))
    p.cartao(20, 465, 690, 750, t("Nosso cálculo e os estudos, no mesmo indicador", "Our estimate and the studies, same indicator"),
             t("Cinza: o estudo. Vermelho: o nosso cálculo.", "Grey: the study. Red: our estimate."))
    p.cartao(705, 165, 1380, 450, t("Leia os estudos", "Read the studies"),
             t("Clique numa linha para abrir o link. Ao lado, quem fez.", "Click a row to open the link. Next to it, who made it."))
    p.cartao(705, 465, 1380, 750, t("O que fica de fora e o que se discute", "What is left out and what is debated"))
    textos = t(
        "Fora da conta: a segunda folga semanal (art. 7º, XV), que vale também para quem já faz 40h ou menos; admissão, "
        "benefícios e desoneração; e o reequilíbrio dos contratos com o poder público (art. 9º), que passa parte do custo "
        "ao Estado. Já descontados: diploma superior com salário de 2,5 tetos do INSS ou mais (art. 8º). No agro, o INSS "
        "patronal é sobre a receita.\n"
        "Projeções: a CNI (entidade da indústria) estima -0,7% do PIB (R$ 76,9 bi) num modelo de equilíbrio geral; "
        "Fernando Duque (Blog do Ibre, opinião do autor) vê custo imediato alto nos setores intensivos em mão de obra.\n"
        "Experiências passadas: Brasil, 1988 (48h para 44h), sem queda de emprego (Gonzaga, Menezes-Filho e Camargo, "
        "2003); Portugal, 1996, menos postos fechados (Raposo e van Ours, 2010); França, 1982, com perda de empregos "
        "(Crépon e Kramarz, 2002).",
        "Not included: the second weekly rest day (art. 7, XV), which also applies to those already on 40h or less; "
        "hiring costs, benefits and payroll tax relief; and the rebalancing of government contracts (art. 9), which "
        "shifts part of the cost to the state. Already excluded: graduates earning 2.5 times the social security cap "
        "or more (art. 8). In agriculture, employer social security is paid on revenue.\n"
        "Projections: CNI (the industry federation) estimates -0.7% of GDP (R$ 76.9 bn) in a general equilibrium "
        "model; Fernando Duque (Ibre blog, author's opinion) sees a high immediate cost in labour-intensive sectors.\n"
        "Past experience: Brazil, 1988 (48h to 44h), no drop in employment (Gonzaga, Menezes-Filho and Camargo, 2003); "
        "Portugal, 1996, fewer jobs destroyed (Raposo and van Ours, 2010); France, 1982, jobs were lost (Crépon and "
        "Kramarz, 2002).")
    p.texto_quebrado(725, 505, textos, 630, 11.5, "r", CINZA_TXT, 1.35)
    pn = Painel("conferencia", nomes["conferencia"], p.salvar(L.fundos))
    pn.planilha(Planilha("Conferência: faixas", cf, linhas=[cf.d("estudo")], colunas=[cf.soma("minimo")],
                         marca="GanttBar", tamanho_campo=cf.soma("largura"), cor_campo=cf.d("nosso"),
                         texto=cf.d("faixa"), rotulos=True, todos_rotulos=True,
                         ordem=(cf.d("estudo"), cf.minimo("ordem"), "ASC"), larg_cab=[200],
                         eixos=[Eixo(cf.soma("minimo"), "cols", titulo="", minimo=0)]), (35, 225, 675, 440))
    pn.planilha(pontos("Conferência: pontos", cp, [cp.d("indicador"), cp.d("quem")], cp.soma("valor"), cp.d("quem"),
                       ordem=(cp.d("indicador"), cp.minimo("ordem"), "ASC"), larg=[230, 70]), (35, 520, 675, 742))
    links = Planilha("Conferência: links", lk, linhas=[lk.d("estudo"), lk.d("quem"), lk.d("ano")], marca="Text",
                     texto=lk.d("abrir"), detalhe=[lk.d("url")], tabela={"tam": 10, "larg": [275, 140, 45]},
                     ordem=(lk.d("estudo"), lk.minimo("ordem"), "ASC"))
    pn.planilha(links, (720, 225, 1365, 440))
    pn.link(links, lk.d("url"), t("Abrir o estudo", "Open the study"))
    fim(pn)
    return out


def sem_caminho_pessoal(twb):
    """Para versionar: planilha e fundos com caminho relativo ao .twb; extração num caminho genérico, que o Tableau
    recria ao abrir (pergunta uma vez por fonte)."""
    from vasco_twb import EXTRACOES
    texto = twb.read_text(encoding="utf-8")
    texto = texto.replace(twb.parent.resolve().as_posix() + "/", "")
    texto = texto.replace(EXTRACOES.as_posix() + "/", "C:/extracao-a-recriar/")
    assert Path.home().as_posix() not in texto, "sobrou caminho pessoal no .twb"
    twb.write_text(texto, encoding="utf-8")


def main():
    for cod in [a for a in sys.argv[1:] if not a.startswith("--")] or ["pt", "en"]:
        L = Idioma(cod)
        abas, info = D.preparar(L, RAIZ)
        info["simples_medidas"] = list(dict.fromkeys(abas["simples"]["medida"]))
        gravar_xlsx(L.xlsx, abas)
        P = parametros(L, info)
        F = fontes(L, info, P)
        print("gravado:", gerar(L.twb, list(F.values()), paginas(L, info, F, P),
                                locale="en_US" if L.en else "pt_BR", parametro=list(P)))
        if "--publicar" in sys.argv:
            sem_caminho_pessoal(L.twb)


if __name__ == "__main__":
    main()
