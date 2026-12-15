"""Gera o painel da jornada (44h -> 42h/40h) no Power BI (PBIP), em português e em inglês, na marca Vasco Política.

Mesmas 9 páginas e mesmos números da versão Tableau (tableau/gerar_tableau.py): os dados vêm de tableau/dados.py,
gravados em CSV em powerbi/dados-pt e powerbi/dados-en. Diferenças de ferramenta: no lugar dos parâmetros do Tableau,
segmentações (listas); no lugar dos mapas, barras (os mapas do Power BI dependem de serviço externo); no lugar dos
gráficos de pontos, barras agrupadas.

Uso: py tableau/gerar_tableau.py   (grava os dados)  e depois  py powerbi/gerar_pbip.py [pt] [en]
     --publicar grava um caminho genérico em PastaDados, para versionar. Rode com o Power BI fechado.
"""
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PORTFOLIO = RAIZ.parents[1]
sys.path.insert(0, str(RAIZ / "tableau"))
sys.path.insert(0, str(PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau"))
sys.path.insert(0, str(RAIZ))
import dados as D  # noqa: E402
from gerar_tableau import Idioma  # noqa: E402

TEMA_ARQ = PORTFOLIO / "auxiliar" / "padrao-paineis" / "powerbi" / "tema-vasco.json"
BASE_TEMA = PORTFOLIO / "varejo" / "pricing-olist" / "powerbi" / "pbip" / "pricing-olist.Report" / "StaticResources" \
    / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU10.json"
LOGO = PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "politica" / "logo-512.png"
LOGO_NOME = "logo-vasco-politica.png"
TEMA = "tema-vasco.json"
NS = uuid.UUID("5f1d2c80-0000-4000-8000-00000000a141")

PRETO, VERMELHO, CINZA_TXT, CINZA_MED, CINZA_CLARO, LINHA = "#111111", "#D62828", "#4A4745", "#8A8683", "#C9C5C1", "#E3DFDB"
TITULO, CORPO = "Georgia", "Trebuchet MS"
RAIO = 20
PCT1, PCT0, BI2, RS0 = "0.0%", "0%", "#,0.00", '"R$ "#,0'
PAISES_PT = {"Brazil": "Brasil", "United States": "Estados Unidos", "Germany": "Alemanha", "France": "França",
             "United Kingdom": "Reino Unido", "Japan": "Japão", "Mexico": "México", "Chile": "Chile",
             "Colombia": "Colômbia", "Argentina": "Argentina", "South Korea": "Coreia do Sul", "Italy": "Itália",
             "Spain": "Espanha", "Portugal": "Portugal", "Netherlands": "Países Baixos", "Canada": "Canadá",
             "Australia": "Austrália", "India": "Índia", "China": "China", "South Africa": "África do Sul",
             "Peru": "Peru"}
PESSOAS = [1, 2, 3, 5, 10, 15, 20, 30, 50, 100, 200, 500, 1000, 5000, 10000]
SALARIOS = [1500, 2000, 2500, 2800, 3000, 3500, 4000, 5000, 6000, 8000, 10000, 15000, 20000, 25000, 30000]
HORAS = [30, 36, 40, 41, 42, 43, 44]
BENEFICIOS = [0, 200, 400, 600, 800, 1000, 1200, 1500, 2000, 2500, 3000, 4000, 5000]


def uid(*partes) -> str:
    return str(uuid.uuid5(NS, "/".join(partes)))


def escrever(caminho: Path, texto: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8", newline="\n")


# ================================================================ dados e modelo
T, I, N = "text", "int", "num"
TIPO_TMDL = {T: ("string", None), I: ("int64", "0"), N: ("double", None)}
TIPO_M = {T: "type text", I: "Int64.Type", N: "type number"}


def preparar(L):
    """Tabelas do Tableau (dados.py) + as que só o Power BI usa (listas das segmentações e números fixos)."""
    t = L.t
    abas, info = D.preparar(L, RAIZ)
    q = abas["quem"]
    q["ordem_geral"] = q["ordem_bloco"] * 10 + q["ordem"]
    uf = abas["estados"]
    uf["top6"] = uf["fatia"].rank(ascending=False).le(6).map({True: "sim", False: "nao"})
    pm = abas["paises_mapa"]
    pm = pm[pm["geo"].isin(PAISES_PT)].copy()
    pm["destaque"] = (pm["geo"] == "Brazil").map({True: "sim", False: "nao"})
    if not L.en:
        pm["geo"] = pm["geo"].map(PAISES_PT)
    abas["paises_mapa"] = pm
    ps = abas["paises_serie"]
    ps["a_cada_5"] = ((ps["ano"] % 5 == 0) | (ps["ano"] == ps["ano"].max())).map({True: "sim", False: "nao"})
    cf = abas["conf_faixas"]
    cf["rotulo"] = cf["estudo"] + " (" + cf["faixa"] + ")"
    abas["dim_setor"] = pd.DataFrame([{"setor": L.setor(c), "ordem_setor": o} for o, c in enumerate(info["ordem"], 1)])
    abas["dim_setor_porte"] = pd.DataFrame([{"setor": s, "ordem_setor": o}
                                            for o, s in enumerate(info["setores_porte"], 1)])
    abas["p_pessoas"] = pd.DataFrame({"pessoas": PESSOAS})
    abas["p_salario"] = pd.DataFrame({"salario": SALARIOS})
    abas["p_horas"] = pd.DataFrame({"horas": HORAS})
    abas["p_limite"] = pd.DataFrame([{"limite": k, "nova_jornada": v, "ordem": o}
                                     for o, (k, v) in enumerate(info["limites"].items(), 1)])
    abas["p_beneficios"] = pd.DataFrame({"beneficios": BENEFICIOS})
    assert info["beneficios"] in BENEFICIOS
    abas["p_regime"] = pd.DataFrame([{"regime": nome, "chave": k, "mult": info["mult"][k], "ordem": o}
                                     for o, (k, nome) in enumerate(info["regimes"].items(), 1)])
    nac = info["nacional"]
    abas["resumo"] = pd.DataFrame([{
        "salh44": nac["salario_44h"] / (nac["horas_44h"] * 5), "salh_menos": nac["salario_menos"] / (nac["horas_menos"] * 5),
        "horas_livres": info["horas_livres"], "pessoas44_mi": info["pessoas44_mi"]}])
    for k in ("empresa_comp",):
        abas.pop(k, None)
    return abas, info


ORDENS = {  # coluna mostrada: coluna que dá a ordem (tem de ser uma ordem por valor)
    "composicao": {"medida": "ordem_medida", "quem": "ordem_quem"}, "salarios_setor": {"grupo": "ordem"},
    "quem": {"grupo": "ordem_geral"}, "faixa": {"grupo": "ordem"}, "sexo_setor": {"setor": "ordem"},
    "porte": {"grupo": "ordem"}, "porte_fatia": {"grupo": "ordem"},
    "simples": {"grupo": "ordem", "medida": "ordem_medida"}, "empresa_linha": {"jornada": "ordem"},
    "empresa_conta": {"componente": "ordem"}, "empresa_opcao": {"opcao": "ordem"},
    "virada_opcao": {"saida": "ordem"}, "p_limite": {"limite": "ordem"},
    "conf_faixas": {"rotulo": "ordem"}, "conf_pontos": {"indicador": "ordem"}, "links": {"estudo": "ordem"},
    "ramo_aumento": {"ramo": "ordem"}, "ramo_horas": {"ramo": "ordem", "faixa": "ordem_faixa"},
    "ramo_caged": {"mes": "ordem"}, "dim_setor": {"setor": "ordem_setor"}, "dim_setor_porte": {"setor": "ordem_setor"},
    "p_regime": {"regime": "ordem"},
}
RELACOES = [(tab, "dim_setor") for tab in ("composicao", "indicadores", "salarios_setor", "ramo_aumento", "ramo_horas",
                                            "ramo_caged", "ramo_kpi")] + \
           [(tab, "dim_setor_porte") for tab in ("porte", "porte_fatia", "simples")]


def colunas_de(df):
    out = []
    for c in df.columns:
        k = df[c].dtype.kind
        out.append((c, I if k in "iu" else N if k == "f" else T))
    return out


def medidas(L, info):
    """{tabela: [(nome, dax, formato, descrição)]}. Nomes únicos no modelo."""
    t = L.t
    lim = info["limite_art8"]
    peso = info["peso_hora_extra"]
    caso = "SWITCH ( SELECTEDVALUE ( p_regime[chave], \"geral\" ), " + ", ".join(
        f'"{k}", SUM ( empresa_conta[c_{k}] )' for k in info["regimes"]) + " )"
    falta, equipe = f"[{t('Horas para cobrir', 'Hours to cover')}]", f"[{t('Equipe', 'Team')}]"
    por_pessoa, saida = f"[{t('Extra por pessoa', 'Overtime per person')}]", f"[{t('A mais na saída', 'Extra for the option')}]"
    cor = lambda cond: f'IF ( {cond}, "{VERMELHO}", "{CINZA_CLARO}" )'
    aviso_sal = t(f"Com diploma superior e salário a partir de R$ {L.num(lim, 0)}, a emenda não vale (art. 8º).",
                  f"With a college degree and pay from R$ {L.num(lim, 0)}, the amendment does not apply (art. 8).")
    aviso_h = t("Com 40h ou menos, as horas não mudam; a segunda folga semanal vale (art. 7º, XV).",
                "At 40h or less, hours do not change; the second weekly rest day applies (art. 7, XV).")
    return {
        "setores": [
            (t("R$ bi a mais por mês", "Extra R$ bn per month"), "SUM ( setores[extra_bi] )", BI2,
             t("Custo a mais por mês, em R$ bilhões, na jornada e forma escolhidas.", "Extra monthly cost, R$ bn.")),
            (t("Aumento da folha", "Payroll increase"), "DIVIDE ( SUM ( setores[extra_bi] ), SUM ( setores[folha_bi] ) )",
             PCT1, t("Custo a mais sobre a folha atual.", "Extra cost over current payroll.")),
            (t("R$ bi a mais por ano", "Extra R$ bn per year"), "SUM ( setores[extra_bi] ) * 12", "#,0",
             t("Custo a mais em 12 meses.", "Extra cost over 12 months.")),
            (t("Vagas, milhões", "Jobs, millions"), "SUM ( setores[vagas_mi] )", "#,0.0",
             t("Teto mecânico: horas que somem divididas por um contrato de 40h.", "Mechanical ceiling.")),
            (t("Aumento do setor", "Sector increase"), "SUM ( setores[pct] )", PCT1,
             t("Aumento da folha do setor.", "Sector payroll increase.")),
            (t("Cor do ranking", "Ranking colour"), cor('MAX ( setores[destaque] ) = "sim"'), None,
             t("Vermelho nos dois setores que mais sobem.", "Red for the top two sectors.")),
            (t("Cor do setor escolhido", "Chosen sector colour"),
             cor("MAX ( setores[setor] ) = SELECTEDVALUE ( dim_setor[setor] )"), None,
             t("Vermelho no setor da segmentação.", "Red for the selected sector."))],
        "composicao": [(t("Valor da composição", "Composition value"), "SUM ( composicao[valor] )", PCT0,
                        t("Fatia de pessoas ou da folha.", "Share of people or payroll."))],
        "indicadores": [
            (t("Aumento em 40h no setor", "Sector increase at 40h"), "SUM ( indicadores[pct40] )", PCT1,
             t("Aumento da folha do setor em 40h, contratando.", "Sector increase at 40h, hiring.")),
            (t("Pessoas com 44h no setor", "Sector people on 44h"), "SUM ( indicadores[pessoas44] )", PCT0,
             t("Parcela com contrato de 44h.", "Share on 44h contracts.")),
            (t("R$ bi a mais no setor", "Sector extra R$ bn"), "SUM ( indicadores[extra40] )", BI2,
             t("R$ bilhões a mais por mês em 40h.", "Extra R$ bn per month at 40h.")),
            (t("A conta do setor", "Sector maths"), "SELECTEDVALUE ( indicadores[conta] )", None,
             t("Fatia da folha vezes 10%.", "Payroll share times 10%."))],
        "salarios_setor": [(t("Salário médio do setor", "Sector average salary"), "SUM ( salarios_setor[salario] )",
                            RS0, t("Salário médio por mês.", "Average monthly salary."))],
        "quem": [(t("Com 44h no grupo", "Group on 44h"), "SUM ( quem[pct44] )", PCT0,
                  t("Parcela do grupo com contrato de 44h.", "Share of the group on 44h.")),
                 (t("Cor do grupo", "Group colour"), cor('MAX ( quem[destaque] ) = "sim"'), None, "")],
        "faixa": [(t("Com 44h na faixa", "Band on 44h"), "SUM ( faixa[pct44] )", PCT0,
                   t("Parcela da faixa salarial com contrato de 44h.", "Share of the pay band on 44h.")),
                  (t("Cor da faixa", "Band colour"), cor('MAX ( faixa[destaque] ) = "sim"'), None, "")],
        "sexo_setor": [(t("Com 44h por sexo", "On 44h by sex"), "SUM ( sexo_setor[pct44] )", PCT0,
                        t("Parcela com contrato de 44h, por sexo e setor.", "Share on 44h by sex and sector."))],
        "porte": [(t("Aumento por tamanho", "Increase by size"), "SUM ( porte[valor] )", PCT1,
                   t("Aumento da folha em 40h, contratando, por tamanho do estabelecimento.", "Increase by size."))],
        "porte_fatia": [(t("Fatia dos reais", "Share of reais"), "SUM ( porte_fatia[fatia] )", PCT0,
                         t("Fatia do custo a mais por tamanho.", "Share of the extra cost by size."))],
        "simples": [(t("Valor do Simples", "Simples value"), "SUM ( simples[valor] )", PCT1,
                     t("Simples contra as demais empresas.", "Simples against other firms."))],
        "estados": [(t("Aumento no estado", "State increase"), "SUM ( estados[aumento] )", PCT1,
                     t("Aumento da folha em 40h, contratando.", "Payroll increase at 40h, hiring.")),
                    (t("Fatia do estado", "State share"), "SUM ( estados[fatia] )", PCT0,
                     t("Fatia dos reais a mais.", "Share of the extra reais.")),
                    (t("Cor do estado", "State colour"), cor('MAX ( estados[destaque] ) = "sim"'), None, "")],
        "paises_mapa": [(t("Horas no ano", "Hours a year"), "SUM ( paises_mapa[horas] )", "#,0",
                         t("Horas trabalhadas por pessoa no ano (Penn World Table).", "Hours per worker (PWT).")),
                        (t("Cor do país", "Country colour"), cor('MAX ( paises_mapa[destaque] ) = "sim"'), None, "")],
        "paises_serie": [(t("Horas por ano", "Hours per year"), "SUM ( paises_serie[horas] )", "#,0",
                          t("Horas trabalhadas por pessoa no ano.", "Hours per worker per year."))],
        "empresa": [
            ("_n", "SELECTEDVALUE ( p_pessoas[pessoas], 10 )", "#,0", t("Pessoas escolhidas.", "People chosen.")),
            ("_h", "SELECTEDVALUE ( p_horas[horas], 44 )", "#,0", t("Horas do contrato.", "Contract hours.")),
            ("_sal", "SELECTEDVALUE ( p_salario[salario], 2800 )", RS0, t("Salário escolhido.", "Salary chosen.")),
            ("_mult", f"SELECTEDVALUE ( p_regime[mult], {info['mult']['geral']!r} )", "0.000",
             t("Custo por real de salário no regime.", "Cost per real of salary.")),
            ("_base", "[_n] * [_sal] * [_mult]", RS0, t("Custo mensal hoje.", "Monthly cost today.")),
            ("_f40", "MAX ( 0, [_h] / 40 - 1 )", "0.000", t("Acréscimo nas 40h.", "Increase at 40h.")),
            ("_f42", "MAX ( 0, [_h] / 42 - 1 )", "0.000", t("Acréscimo nas 42h.", "Increase at 42h.")),
            (t("Custo hoje", "Cost today"), "[_base]", RS0, t("Custo mensal hoje.", "Monthly cost today.")),
            (t("A mais nas 42h", "Extra at 42h"), "[_base] * [_f42]", RS0, t("Contratando.", "Hiring.")),
            (t("A mais nas 40h", "Extra at 40h"), "[_base] * [_f40]", RS0, t("Contratando.", "Hiring.")),
            (t("Pessoas a contratar", "Hires needed"), "CEILING ( ROUND ( [_n] * [_f40], 6 ), 1 )", "#,0",
             t("Gente inteira para as 40h.", "Whole people for 40h.")),
            (t("Aviso", "Note"), f'IF ( [_sal] >= {lim:.2f}, "{aviso_sal}", IF ( [_h] <= 40, "{aviso_h}", " " ) )', None,
             t("Art. 8º ou contrato de 40h ou menos.", "Art. 8 or 40h or less."))],
        "empresa_linha": [(t("A mais por mês", "Extra per month"),
                           "MAX ( 0, [_h] / MAX ( empresa_linha[nova] ) - 1 ) * MAX ( empresa_linha[peso_modo] ) * [_base]",
                           RS0, t("Contratando ou com hora extra, em cada jornada.", "Hiring or overtime."))],
        "empresa_conta": [(t("Parte do custo", "Cost part"),
                           f"( {caso} ) * [_n] * [_sal] * IF ( MAX ( empresa_conta[ordem] ) = 4, [_f40], 1 )", RS0,
                           t("Partes do custo mensal.", "Parts of the monthly cost.")),
                          (t("Cor da parte", "Part colour"), cor('MAX ( empresa_conta[destaque] ) = "sim"'), None, "")],
        "empresa_opcao": [(t("A mais na opção", "Extra for option"),
                           f"IF ( MAX ( empresa_opcao[ordem] ) = 1, CEILING ( ROUND ( [_n] * [_f40], 6 ), 1 ) * [_sal] * [_mult], "
                           f"[_base] * [_f40] * {peso!r} )", RS0,
                           t("Contratando gente inteira ou pagando hora extra.", "Whole hires or overtime."))],
        # "Extra ou contratar": a mesma conta de src/custo.py (cobertura)
        "virada": [
            ("_j", "MIN ( SELECTEDVALUE ( p_limite[nova_jornada], 42 ), [_h] )", "#,0", t("Jornada nova.", "New weekly hours.")),
            ("_contratar1", f"[_sal] * [_mult] + SELECTEDVALUE ( p_beneficios[beneficios], {info['beneficios']} )", RS0,
             t("Uma pessoa a mais no mês, com benefícios.", "One more person a month, with benefits.")),
            ("_hora_extra1", f"[_sal] * [_mult] * {peso!r} / [_j]", RS0,
             t("Uma hora extra por semana, no mês.", "One weekly overtime hour, per month.")),
            (t("Horas para cobrir", "Hours to cover"), "[_n] * ( [_h] - [_j] )", "#,0",
             t("Horas por semana que a jornada menor deixa descobertas.", "Weekly hours left uncovered.")),
            ("_virada", "ROUND ( [_contratar1] / [_hora_extra1], 6 )", "0.0",
             t("Horas em que a extra custa o mesmo que contratar.", "Hours where overtime costs the same as hiring.")),
            ("_cheias", f"IF ( {falta} = 0, 0, INT ( DIVIDE ( {falta} - 1, [_j] ) ) )", "#,0",
             t("Contratações que enchem a jornada.", "Hires that fill a week.")),
            ("_sobra", f"{falta} - [_cheias] * [_j]", "#,0", t("Última fatia de horas.", "Last slice of hours.")),
            ("_contratacoes", "IF ( [_virada] >= [_j], 0, [_cheias] + IF ( [_sobra] > [_virada], 1, 0 ) )", "#,0",
             t("Contratações na saída mais barata.", "Hires in the cheapest way.")),
            (t("Extra compensa até", "Overtime pays up to"), "INT ( MIN ( [_virada], [_j] ) )", "#,0",
             t("Horas por semana.", "Weekly hours.")),
            (t("Equipe de até", "Team of up to"),
             f'IF ( [_h] <= [_j], "-", IF ( [_virada] >= [_j], "{t("qualquer", "any")}", '
             'FORMAT ( INT ( [_virada] / ( [_h] - [_j] ) + 0.000001 ), "0" ) ) )', None,
             t("Equipes em que só a hora extra já é mais barata.", "Teams where overtime alone is cheaper.")),
            (t("Saída mais barata", "Cheapest way"),
             f'SWITCH ( TRUE (), {falta} = 0, "{t("Nada muda", "No change")}", [_contratacoes] = 0, '
             f'"{t("Só hora extra", "Overtime only")}", [_contratacoes] * [_j] >= {falta}, '
             f'"{t("Contratar", "Hire")} " & [_contratacoes], '
             f'"{t("Contratar", "Hire")} " & [_contratacoes] & "{t(" + extra", " + overtime")}" )', None,
             t("Sem demitir.", "Without layoffs.")),
            (t("A mais por mês na saída", "Extra per month that way"),
             f"[_contratacoes] * [_contratar1] + MAX ( 0, {falta} - [_contratacoes] * [_j] ) * [_hora_extra1]", RS0,
             t("Custo da saída mais barata sem demitir.", "Cost of the cheapest way without layoffs.")),
            (t("Custo das horas", "Cost of the hours"),
             "IF ( MAX ( virada[hora] ) <= [_j], MIN ( MAX ( virada[hora] ) * [_hora_extra1], [_contratar1] ) )", RS0,
             t("Hora extra ou uma contratação, o que for mais barato.", "Overtime or one hire, whichever is cheaper.")),
            (t("Cor das horas", "Hours colour"),
             f'SWITCH ( TRUE (), MAX ( virada[hora] ) = [_sobra], "{PRETO}", MAX ( virada[hora] ) <= [_virada], '
             f'"{CINZA_CLARO}", "{VERMELHO}" )', None, "")],
        "virada_opcao": [
            ("_corte", "MAX ( 1, INT ( [_n] * 0.1 + 0.5 ) )", "#,0", t("Pessoas a cortar.", "People to cut.")),
            (t("Equipe", "Team"),
             "VAR cheias = [_cheias] VAR n = [_n] VAR corte = [_corte] "
             f"VAR m = SWITCH ( SELECTEDVALUE ( virada_opcao[chave] ), \"tudo\", IF ( {falta} > 0, n + cheias + 1 ), "
             "\"parte\", IF ( cheias > 0 && [_sobra] < [_j], n + cheias ), \"mesma\", n, \"corte\", n - corte, "
             "\"corte_dobro\", n - 2 * corte ) RETURN IF ( m >= 1, m )", "#,0",
             t("Pessoas em cada saída.", "People in each option.")),
            ("_horas_extra_total", f"IF ( NOT ISBLANK ( {equipe} ), MAX ( 0, [_n] * [_h] - {equipe} * [_j] ) )", "#,0",
             t("Horas extras da equipe na semana.", "Team overtime a week.")),
            (t("Extra por pessoa", "Overtime per person"), f"DIVIDE ( [_horas_extra_total], {equipe} )", '0.0"h"',
             t("Horas extras por pessoa na semana.", "Weekly overtime per person.")),
            (t("A mais na saída", "Extra for the option"),
             f"IF ( NOT ISBLANK ( {equipe} ), ( {equipe} - [_n] ) * [_contratar1] + [_horas_extra_total] * [_hora_extra1] )",
             RS0, t("Custo a mais por mês, com benefícios.", "Extra monthly cost, with benefits.")),
            (t("Dentro da lei", "Within the law"),
             f'IF ( NOT ISBLANK ( {equipe} ), IF ( {por_pessoa} <= {info["limite_extra"]}, "{t("sim", "yes")}", '
             f'"{t("não", "no")}" ) )', None, t("Até 10h extras por pessoa na semana.", "Up to 10h overtime per person a week.")),
            (t("Cor da saída", "Option colour"),
             f"VAR menor = MINX ( FILTER ( ALL ( virada_opcao ), NOT ISBLANK ( {equipe} ) && {por_pessoa} <= "
             f"{info['limite_extra']} ), {saida} ) RETURN IF ( ABS ( {saida} - menor ) < 0.005 && {por_pessoa} <= "
             f'{info["limite_extra"]}, "{VERMELHO}", "{CINZA_CLARO}" )', None, "")],
        "conf_faixas": [(t("Início da faixa", "Range start"), "SUM ( conf_faixas[minimo] )", "#,0", ""),
                        (t("Largura da faixa", "Range width"), "SUM ( conf_faixas[largura] )", "#,0", "")],
        "conf_pontos": [(t("Valor do indicador", "Indicator value"), "SUM ( conf_pontos[valor] )", PCT1, "")],
        "ramo_aumento": [(t("Aumento no ramo", "Industry increase"), "SUM ( ramo_aumento[pct] )", PCT1,
                          t("Aumento da folha em 40h, contratando.", "Increase at 40h, hiring.")),
                         (t("Cor do ramo", "Industry colour"),
                          f'IF ( MAX ( ramo_aumento[tipo] ) = "setor", "{CINZA_TXT}", "{CINZA_CLARO}" )', None, "")],
        "ramo_horas": [(t("Parcela dos vínculos", "Share of jobs"), "SUM ( ramo_horas[parcela] )", PCT0, "")],
        "ramo_caged": [(t("Mil por mês", "Thousand per month"), "SUM ( ramo_caged[mil] )", "#,0", "")],
        "ramo_kpi": [(t("Contratações por mês", "Hires per month"), "SUM ( ramo_kpi[adm_mes_mil] )", "#,0", ""),
                     (t("Desligamentos por vínculo", "Separations per job"), "SUM ( ramo_kpi[rotatividade] )", PCT0, ""),
                     (t("Vagas para as 40h", "Jobs for 40h"), "SUM ( ramo_kpi[vagas_mil] )", "#,0", ""),
                     (t("Semanas de contratação", "Weeks of hiring"), "SUM ( ramo_kpi[semanas] )", "#,0", "")],
        "resumo": [(t("Salário-hora 44h", "Hourly pay 44h"), "SUM ( resumo[salh44] )", '"R$ "#,0.00', ""),
                   (t("Salário-hora menor", "Hourly pay shorter"), "SUM ( resumo[salh_menos] )", '"R$ "#,0.00', ""),
                   (t("Horas livres", "Free hours"), "SUM ( resumo[horas_livres] )", "#,0", ""),
                   (t("Pessoas com 44h", "People on 44h"), "SUM ( resumo[pessoas44_mi] )", "#,0.0", "")],
    }


def m_tabela(nome, cols):
    tipos = ", ".join(f'{{"{c}", {TIPO_M[k]}}}' for c, k in cols)
    linhas = ["let",
              f'    Fonte = Csv.Document(File.Contents(PastaDados & "{nome}.csv"),',
              '        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
              "    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),",
              f'    Tipos = Table.TransformColumnTypes(Cabecalho, {{{tipos}}}, "en-US")',
              "in", "    Tipos"]
    return "\n".join("\t\t\t\t" + l for l in linhas)


def tmdl_tabela(nome, df, meds):
    cols = colunas_de(df)
    ordens = ORDENS.get(nome, {})
    out = [f"table {nome}", f"\tlineageTag: {uid(nome)}", ""]
    for c, k in cols:
        tipo, fmt = TIPO_TMDL[k]
        out += [f"\tcolumn {c}", f"\t\tdataType: {tipo}"]
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out += [f"\t\tlineageTag: {uid(nome, c)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}"]
        if c in ordens:
            assert df.groupby(c)[ordens[c]].nunique().max() == 1, (nome, c)
            out.append(f"\t\tsortByColumn: {ordens[c]}")
        if nome == "links" and c == "url":
            out.append("\t\tdataCategory: WebUrl")
        out.append("")
    for nm, dax, fmt, desc in meds:
        if desc:
            out.append(f"\t/// {desc}")
        q = nm if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nm) else "'" + nm.replace("'", "''") + "'"
        out.append(f"\tmeasure {q} = {dax}")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out += [f"\t\tlineageTag: {uid(nome, nm)}", ""]
    out += [f"\tpartition {nome} = m", "\t\tmode: import", "\t\tsource =", m_tabela(nome, cols), "",
            "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(out)


class Projeto:
    def __init__(self, L):
        self.L = L
        self.nome = "vasco-labour-hours" if L.en else "vasco-trabalho-jornada"
        self.dados = AQUI / f"dados-{L.cod}"
        self.sm = AQUI / f"{self.nome}.SemanticModel"
        self.rp = AQUI / f"{self.nome}.Report"


def conferir_nomes(abas, meds):
    """O Power BI recusa medida com nome repetido ou igual ao de uma coluna (sem diferenciar maiúsculas)."""
    colunas = {c.lower() for df in abas.values() for c in df.columns}
    vistos = set()
    for tab, lista in meds.items():
        assert tab in abas, f"medidas numa tabela que não existe: {tab}"
        for nm, *_ in lista:
            k = nm.lower()
            assert k not in colunas, f"medida '{nm}' tem nome de coluna"
            assert k not in vistos, f"medida '{nm}' repetida"
            vistos.add(k)


def gerar_modelo(pj, abas, meds):
    conferir_nomes(abas, meds)
    d = pj.sm / "definition"
    cultura = "en-US" if pj.L.en else "pt-BR"
    pj.dados.mkdir(parents=True, exist_ok=True)
    for nome, df in abas.items():
        df.to_csv(pj.dados / f"{nome}.csv", index=False, encoding="utf-8")
    escrever(pj.sm / "definition.pbism", json.dumps({"version": "4.2", "settings": {}}, indent=2))
    escrever(pj.sm / ".platform", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": pj.nome},
        "config": {"version": "2.0", "logicalId": uid(pj.nome, "sm")}}, indent=2))
    escrever(d / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n")
    escrever(d / "model.tmdl",
             f"model Model\n\tculture: {cultura}\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
             f"\tsourceQueryCulture: {cultura}\n\tvalueFilterBehavior: independent\n\tdataAccessOptions\n"
             "\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
             'annotation PBI_QueryOrder = ["PastaDados",' + ",".join(f'"{n}"' for n in abas) + "]\n\n"
             'annotation PBI_ProTooling = ["DevMode"]\n\n' + "\n".join(f"ref table {n}" for n in abas) + "\n")
    caminho = (rf"C:\caminho\para\escala-5x2-folha\powerbi\dados-{pj.L.cod}" if "--publicar" in sys.argv
               else str(pj.dados)) + "\\"
    escrever(d / "expressions.tmdl",
             f'expression PastaDados = "{caminho}"\n\tlineageTag: {uid(pj.nome, "PastaDados")}\n\n'
             "\tannotation PBI_NavigationStepName = Navegação\n\n\tannotation PBI_ResultType = Text\n")
    rel = []
    for tab, dim in RELACOES:
        rel += [f"relationship {uid(pj.nome, tab, dim)}", f"\tfromColumn: {tab}.setor", f"\ttoColumn: {dim}.setor", ""]
    escrever(d / "relationships.tmdl", "\n".join(rel))
    for nome, df in abas.items():
        escrever(d / "tables" / f"{nome}.tmdl", tmdl_tabela(nome, df, meds.get(nome, [])))


# ================================================================ relatório (peças do Vasco Política)
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def cor(hexa):
    return {"solid": {"color": lit(f"'{hexa}'")}}


def proj(tipo, entidade, prop, nome=None, ativo=False):
    p = {"field": {tipo: {"Expression": {"SourceRef": {"Entity": entidade}}, "Property": prop}},
         "queryRef": f"{entidade}.{prop}", "nativeQueryRef": nome or prop}
    if nome:
        p["displayName"] = nome
    if ativo:
        p["active"] = True
    return p


def C(e, p, n=None, a=False):
    return proj("Column", e, p, n, a)


def M(e, p, n=None):
    return proj("Measure", e, p, n)


def igual(entidade, coluna, valor):
    return {"Comparison": {"ComparisonKind": 0,
                           "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entidade}}, "Property": coluna}},
                           "Right": {"Literal": {"Value": f"'{valor}'"}}}}


def condicao(entidade, coluna, valores):
    return {"Version": 2, "From": [{"Name": "x", "Entity": entidade, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "x"}},
                                                                        "Property": coluna}}],
                                            "Values": [[{"Literal": {"Value": f"'{v}'"}}] for v in valores]}}}]}


def filtros(*itens):
    """itens = (entidade, coluna, [valores]) → filtros do visual."""
    return {"filters": [{"name": uid(*map(str, it))[:20].replace("-", ""), "field": {"Column": {
        "Expression": {"SourceRef": {"Entity": e}}, "Property": c}}, "type": "Categorical",
        "filter": condicao(e, c, vs)} for it in itens for e, c, vs in [it]]}


def arredondado(cor_):
    return {"background": [{"properties": {"show": lit("true"), "color": cor(cor_), "transparency": lit("0D")}}],
            "border": [{"properties": {"show": lit("true"), "color": cor(cor_), "radius": lit(f"{RAIO}D")}}]}


def titulo(texto):
    return {"title": [{"properties": {"show": lit("true"), "text": lit("'" + texto.replace("'", "''") + "'"),
                                      "fontSize": lit("14D"), "bold": lit("false"), "fontColor": cor(PRETO),
                                      "fontFamily": lit(f"'{TITULO}'")}}],
            "subTitle": [{"properties": {"show": lit("false")}}],
            **arredondado("#FFFFFF"),
            "padding": [{"properties": {"top": lit("12D"), "bottom": lit("12D"), "left": lit("16D"),
                                        "right": lit("16D")}}]}


SEM_CAIXA = {"title": [{"properties": {"show": lit("false")}}], "background": [{"properties": {"show": lit("false")}}],
             "border": [{"properties": {"show": lit("false")}}]}


def eixos(fonte_pt=11, mostrar_valor=True):
    tx = {"fontSize": lit(f"{fonte_pt}D"), "labelColor": cor(CINZA_TXT), "fontFamily": lit(f"'{CORPO}'")}
    va = {**tx, "showAxisTitle": lit("false"), "gridlineColor": cor("#ECE9E6"), "show": lit(str(mostrar_valor).lower()),
          "labelDisplayUnits": lit("1D")}
    return {"categoryAxis": [{"properties": {**tx, "showAxisTitle": lit("false"), "axisType": lit("'Categorical'")}}],
            "valueAxis": [{"properties": va}]}


def cor_medida(entidade, medida):
    return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": entidade}},
                                                     "Property": medida}}}}}


def rotulos(pt=11, mostrar=True):
    return [{"properties": {"show": lit(str(mostrar).lower()), "fontSize": lit(f"{pt}D"), "color": cor(CINZA_TXT),
                            "fontFamily": lit(f"'{CORPO}'"), "labelDisplayUnits": lit("1D")}}]


def cores_fixas(entidade, coluna, mapa):
    return [{"properties": {"fill": cor(c)}, "selector": {"data": [{"scopeId": igual(entidade, coluna, v)}]}}
            for v, c in mapa.items()]


class Pagina:
    def __init__(self, pj, pid, nome):
        self.pj, self.pid, self.nome, self.visuais, self.z, self.z_fundo = pj, pid, nome, [], 1000, 0

    def add(self, nome, x, y, w, h, visual, extra=None, atras=False):
        if atras:
            self.z_fundo += 1
            z = self.z_fundo
        else:
            self.z += 1
            z = self.z
        v = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json",
             "name": f"{self.pid}v{len(self.visuais):02d}{nome}"[:20],
             "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
             "visual": visual}
        if extra:
            v.update(extra)
        self.visuais.append(v)
        return v

    def texto(self, nome, x, y, w, h, texto, pt=14, negrito=False, cor_=PRETO, fonte=CORPO, centro=False):
        estilo = {"fontSize": f"{pt}pt", "color": cor_, "fontFamily": fonte}
        if negrito:
            estilo["fontWeight"] = "bold"
        pars = []
        for linha in texto.split("\n"):
            par = {"textRuns": [{"value": linha or " ", "textStyle": estilo}]}
            if centro:
                par["horizontalTextAlignment"] = "center"
            pars.append(par)
        self.add(nome, x, y, w, h, {"visualType": "textbox", "objects": {"general": [{"properties": {
            "paragraphs": pars}}]}, "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def cartao(self, nome, x, y, w, h, entidade, medida, rotulo, cor_valor="#FFFFFF", cor_rotulo=CINZA_CLARO,
               pt=30, com_rotulo=True):
        self.add(nome, x, y, w, h, {"visualType": "card", "query": {"queryState": {"Values": {"projections": [
            M(entidade, medida, rotulo)]}}},
            "objects": {"labels": [{"properties": {"fontSize": lit(f"{pt}D"), "color": cor(cor_valor),
                                                   "labelDisplayUnits": lit("1D"), "fontFamily": lit(f"'{CORPO}'")}}],
                        "categoryLabels": [{"properties": {"show": lit(str(com_rotulo).lower()), "fontSize": lit("12D"),
                                                           "color": cor(cor_rotulo),
                                                           "fontFamily": lit(f"'{CORPO}'")}}]},
            "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def faixa(self, nome, x, y, w, h, cor_, atras=False, redondo=False):
        fundo = arredondado(cor_) if redondo else {
            "background": [{"properties": {"show": lit("true"), "color": cor(cor_), "transparency": lit("0D")}}],
            "border": [{"properties": {"show": lit("false")}}]}
        self.add(nome, x, y, w, h, {"visualType": "textbox", "objects": {"general": [{"properties": {
            "paragraphs": [{"textRuns": [{"value": " "}]}]}}]},
            "visualContainerObjects": {"title": [{"properties": {"show": lit("false")}}], **fundo,
                                       "padding": [{"properties": {"top": lit("0D"), "bottom": lit("0D"),
                                                                   "left": lit("0D"), "right": lit("0D")}}]},
            "drillFilterOtherVisuals": True}, atras=atras)

    def bloco(self, nome, x, y, w, h, cor_="#FFFFFF"):
        self.faixa(f"bl{nome}", x, y, w, h, cor_, atras=True, redondo=True)

    def numeros(self, x, y, w, h, itens, cores=None):
        """Linha de números num cartão preto só: itens = [(entidade, medida, rótulo)]."""
        self.bloco("num", x, y, w, h, PRETO)
        lw = (w - 32) / len(itens)
        for k, (ent, med, rot) in enumerate(itens):
            self.cartao(f"c{k}", round(x + 16 + k * lw), y + 8, round(lw), h - 16, ent, med, rot,
                        cor_valor=(cores or {}).get(k, "#FFFFFF"))

    def imagem(self, nome, x, y, w, h, arquivo):
        self.add(nome, x, y, w, h, {"visualType": "image", "objects": {"image": [{"properties": {"sourceFile": {
            "image": {"name": lit(f"'{arquivo}'"), "url": {"expr": {"ResourcePackageItem": {
                "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": arquivo}}},
                "scaling": lit("'Fit'")}}}}]}, "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def botao(self, nome, x, y, w, h, destino, texto="", cor_txt=PRETO, pt=14, alinhar=None):
        objs = {"icon": [{"properties": {"shapeType": lit("'blank'")}, "selector": {"id": "default"}}],
                "outline": [{"properties": {"show": lit("false")}}], "fill": [{"properties": {"show": lit("false")}}]}
        if texto:
            objs["text"] = [{"properties": {"show": lit("true")}},
                            {"properties": {"text": lit(f"'{texto}'"), "fontColor": cor(cor_txt), "fontSize": lit(f"{pt}D"),
                                            "bold": lit("false"), "fontFamily": lit(f"'{CORPO}'"),
                                            **({"horizontalAlignment": lit(f"'{alinhar}'")} if alinhar else {})},
                             "selector": {"id": "default"}}]
        self.add(nome, x, y, w, h, {"visualType": "actionButton", "objects": objs, "visualContainerObjects": {
            **SEM_CAIXA, "visualLink": [{"properties": {"show": lit("true"), "type": lit("'PageNavigation'"),
                                                        "navigationSection": lit(f"'{destino}'")}}]},
            "drillFilterOtherVisuals": True}, {"howCreated": "InsertVisualButton"})

    def segmentacao(self, nome, x, y, w, h, entidade, coluna, rotulo, inicial):
        self.add(nome, x, y, w, h, {"visualType": "slicer", "query": {"queryState": {"Values": {
            "projections": [C(entidade, coluna, rotulo, True)]}}},
            "objects": {"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                        "selection": [{"properties": {"singleSelect": lit("true"), "strictSingleSelect": lit("true")}}],
                        "header": [{"properties": {"show": lit("true"), "fontSize": lit("11D"), "fontColor": cor(CINZA_TXT),
                                                   "fontFamily": lit(f"'{CORPO}'")}}],
                        "items": [{"properties": {"fontSize": lit("13D"), "fontFamily": lit(f"'{CORPO}'")}}],
                        "general": [{"properties": {"filter": {"filter": condicao(entidade, coluna, [inicial])}}}]},
            "visualContainerObjects": {**SEM_CAIXA, **arredondado("#FFFFFF"),
                                       "padding": [{"properties": {"top": lit("6D"), "bottom": lit("6D"),
                                                                   "left": lit("12D"), "right": lit("12D")}}]},
            "drillFilterOtherVisuals": True})

    def barras(self, nome, x, y, w, h, cat, medida, titulo_, cor_med=None, cor_fixa=CINZA_CLARO, serie=None,
               cores_serie=None, ordem=None, desc=False, tipo="clusteredBarChart", filtro=None, mostrar_eixo=False,
               rot=True, legenda=False, ref=None):
        if cor_med:
            fill = [{"properties": {"fill": cor_medida(*cor_med)},
                     "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]
        elif cores_serie:
            fill = cores_fixas(*cores_serie)
        else:
            fill = [{"properties": {"fill": cor(cor_fixa)}}]
        qs = {"Category": {"projections": [cat]}, "Y": {"projections": [medida]}}
        if serie:
            qs["Series"] = {"projections": [serie]}
        ordem = ordem or (medida if desc else cat)
        objs = {**eixos(mostrar_valor=mostrar_eixo), "dataPoint": fill, "labels": rotulos(11, rot),
                "legend": [{"properties": {"show": lit(str(legenda).lower()), "position": lit("'Top'"),
                                           "fontSize": lit("11D"), "fontFamily": lit(f"'{CORPO}'")}}]}
        if ref is not None:
            objs["y1AxisReferenceLine"] = [{"properties": {"show": lit("true"), "value": lit(f"{ref}D"),
                                                           "lineColor": cor(VERMELHO), "style": lit("'dashed'"),
                                                           "position": lit("'front'"), "dataLabelShow": lit("false")},
                                            "selector": {"id": "1"}}]
        v = self.add(nome, x, y, w, h, {"visualType": tipo, "query": {"queryState": qs, "sortDefinition": {"sort": [
            {"field": ordem["field"], "direction": "Descending" if desc else "Ascending"}]}},
            "objects": objs, "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True})
        if filtro:
            v["filterConfig"] = filtros(*filtro)
        return v

    def linha(self, nome, x, y, w, h, cat, medida, serie, cores_serie, titulo_, rot=False, legenda=True,
              mostrar_eixo=True, continuo=False, zero=False, filtro=None):
        qs = {"Category": {"projections": [cat]}, "Y": {"projections": [medida]}}
        if serie:
            qs["Series"] = {"projections": [serie]}
        ex = eixos(mostrar_valor=mostrar_eixo)
        if continuo:
            ex["categoryAxis"][0]["properties"]["axisType"] = lit("'Continuous'")
        if zero:
            ex["valueAxis"][0]["properties"]["start"] = lit("0D")
        v = self.add(nome, x, y, w, h, {"visualType": "lineChart", "query": {"queryState": qs, "sortDefinition": {
            "sort": [{"field": cat["field"], "direction": "Ascending"}]}},
            "objects": {**ex, "dataPoint": cores_fixas(*cores_serie),
                        "lineStyles": [{"properties": {"lineChartType": lit("'linear'"), "showMarker": lit("true"),
                                                       "markerSize": lit("4D"), "strokeWidth": lit("2D")}}],
                        "labels": rotulos(10, rot),
                        "legend": [{"properties": {"show": lit(str(legenda).lower()), "position": lit("'Top'"),
                                                   "fontSize": lit("11D"), "fontFamily": lit(f"'{CORPO}'")}}]},
            "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True})
        if filtro:
            v["filterConfig"] = filtros(*filtro)
        return v

    def moldura(self, marca, rodape, pergunta, resposta, proximo, inicio, largura=1856):
        self.faixa("topo", 0, 0, 1920, 96, PRETO, atras=True)
        self.imagem("logo_img", 32, 18, 60, 60, LOGO_NOME)
        self.texto("marca", 100, 14, 320, 44, "VASCO", 22, False, "#FFFFFF", fonte=TITULO)
        self.texto("marca2", 102, 52, 320, 30, marca, 10, False, "#BBBBBB")
        txt = lambda c, extra=None: {"properties": {"fontColor": cor(c), **(extra or {})}}
        self.add("nav", 560, 22, 1340, 52, {"visualType": "pageNavigator", "objects": {
            "text": [{"properties": {"fontFamily": lit(f"'{CORPO}'"), "fontSize": lit("12D"), "fontColor": cor(CINZA_CLARO)},
                      "selector": {"id": "default"}},
                     {**txt("#FFFFFF"), "selector": {"id": "hover"}},
                     {**txt("#FFFFFF", {"bold": lit("true")}), "selector": {"id": "selected"}}],
            "fill": [{"properties": {"show": lit("false")}}], "outline": [{"properties": {"show": lit("false")}}],
            "accentBar": [{"properties": {"show": lit("true"), "position": lit("'Bottom'"), "color": cor(VERMELHO),
                                          "width": lit("2D")}, "selector": {"id": "selected"}}]},
            "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})
        self.botao("logo", 0, 0, 420, 92, inicio)
        self.botao("prox", 1548, 1032, 340, 40, proximo[0], proximo[1], PRETO, pt=12, alinhar="right")
        self.texto("rod", 32, 1040, 1500, 32, rodape, 11, False, CINZA_TXT)
        self.texto("per", 32, 106, largura, 50, pergunta, 22, False, fonte=TITULO)
        self.texto("res", 32, 150, largura, 54, resposta, 12.5, False, CINZA_TXT)

    def gravar(self):
        pasta = self.pj.rp / "definition" / "pages" / self.pid
        pg = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
              "name": self.pid, "displayName": self.nome, "displayOption": "FitToPage", "height": 1080, "width": 1920}
        escrever(pasta / "page.json", json.dumps(pg, indent=2, ensure_ascii=False))
        for v in self.visuais:
            escrever(pasta / "visuals" / v["name"] / "visual.json", json.dumps(v, indent=2, ensure_ascii=False))


def report_json() -> dict:
    versao = {"visual": "2.14.0", "report": "3.4.0", "page": "2.3.1"}
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json",
        "themeCollection": {"baseTheme": {"name": "Fluent2-CY26SU10", "reportVersionAtImport": versao, "type": "SharedResources"},
                            "customTheme": {"name": TEMA, "reportVersionAtImport": versao, "type": "RegisteredResources"}},
        "objects": {"section": [{"properties": {"verticalAlignment": lit("'Top'")}}],
                    "outspacePane": [{"properties": {"expanded": lit("false")}}]},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources", "items": [
                {"name": "Fluent2-CY26SU10", "path": "BaseThemes/Fluent2-CY26SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [
                {"name": LOGO_NOME, "path": LOGO_NOME, "type": "Image"},
                {"name": TEMA, "path": TEMA, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True,
                     "useDefaultAggregateDisplayName": True}, "linguisticSchemaSyncVersion": 2}


def tabela(p, nome, x, y, w, h, cols, larg, titulo_):
    """Tabela simples, ordenada pela primeira coluna; larg = proporção de cada coluna."""
    util = w - 50
    p.add(nome, x, y, w, h, {"visualType": "tableEx", "query": {"queryState": {"Values": {"projections": cols}},
        "sortDefinition": {"sort": [{"field": cols[0]["field"], "direction": "Ascending"}]}},
        "objects": {"total": [{"properties": {"totals": lit("false")}}],
                    "columnHeaders": [{"properties": {"fontSize": lit("11D"), "autoSizeColumnWidth": lit("false"),
                                                      "wordWrap": lit("true"), "fontFamily": lit(f"'{CORPO}'")}}],
                    "values": [{"properties": {"fontSize": lit("11D"), "wordWrap": lit("false"), "urlIcon": lit("true"),
                                               "fontFamily": lit(f"'{CORPO}'")}}],
                    "grid": [{"properties": {"rowPadding": lit("4D")}}],
                    "columnWidth": [{"properties": {"value": lit(f"{util * lw / sum(larg):.0f}D")},
                                     "selector": {"metadata": c["queryRef"]}} for c, lw in zip(cols, larg)]},
        "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True})


# ================================================================ páginas
def paginas(pj, abas, info):
    L = pj.L
    t, N = L.t, L.num
    PAG = [("p1setores", t("Setores", "Sectors")), ("p2setor", t("Seu setor", "Your sector")),
           ("p3ramo", t("Seu ramo", "Your industry")), ("p4quem", t("Quem faz 44h", "Who works 44h")),
           ("p5porte", t("Porte", "Firm size")), ("p6estados", t("Estados e países", "States and countries")),
           ("p7empresa", t("Sua empresa", "Your firm")), ("p8virada", t("Extra ou contratar", "Overtime or hire")),
           ("p9conferencia", t("Conferência", "Checks"))]
    marca = t("P   O   L   Í   T   I   C   A", "P   O   L   I   T   I   C   S")
    rodape = t("Empresa fictícia. Dados públicos: RAIS 2025 (MTE) e PNAD Contínua (IBGE). Setor privado com carteira e "
               "domésticos. Contrato de 44h não é o mesmo que escala 6x1.",
               "Fictional company. Public data: RAIS 2025 (MTE) and PNAD Contínua (IBGE). Formal private sector and "
               "domestic workers. A 44h contract is not the same as a 6-day schedule.")
    out = []

    def nova(i, pergunta, resposta, largura=1856):
        pid, nome = PAG[i]
        p = Pagina(pj, pid, nome)
        prox = (PAG[i + 1][0], f"{t('Próximo', 'Next')}: {PAG[i + 1][1]} »") if i + 1 < len(PAG) else \
            (PAG[0][0], t("Voltar ao início »", "Back to start »"))
        p.moldura(marca, rodape, pergunta, resposta, prox, PAG[0][0], largura)
        out.append(p)
        return p

    c40, he40 = info["total"][("40", "contratar")], info["total"][("40", "hora_extra")]
    ac40 = info["ac"]["40"]["contratar"]
    contr, he = t("Contratando", "Hiring"), t("Hora extra", "Overtime")
    setor_ini = L.setor("04")

    # ---------- 1. Setores
    top = info["ordem"][:2]
    pib = info["nosso_ano"][0] / D.PIB_2025_BI
    p = nova(0, t(f"Jornada de 40h: {L.setor(top[0]).lower()} e {L.setor(top[1]).lower()} têm o maior aumento da folha",
                  f"40-hour week: {L.setor(top[0]).lower()} and {L.setor(top[1]).lower()} see the largest payroll increase"),
             t(f"Contratando, a folha sobe R$ {N(c40[0])} bi por mês ({L.pct(c40[1])} da folha; no ano, {L.pct(pib)} do PIB "
               f"de 2025); com hora extra, R$ {N(he40[0])} bi. Custo bruto, antes de ajustes de produtividade, preço ou "
               "emprego. A conta é das 4 horas a menos: a segunda folga (fim da 6x1) não entra.",
               f"Hiring, payroll rises R$ {N(c40[0])} bn a month ({L.pct(c40[1])} of payroll; over a year, {L.pct(pib)} of "
               f"2025 GDP); with overtime, R$ {N(he40[0])} bn. Gross cost, before productivity, price or employment "
               "adjustments. It covers the 4 fewer hours: the second day off (end of the 6-day week) is not included."),
             largura=1340)
    S = "setores"
    p.segmentacao("sfase", 1400, 108, 230, 90, S, "fase", t("Jornada", "Weekly hours"), "40h")
    p.segmentacao("sforma", 1658, 108, 230, 90, S, "forma", t("Como cobrir", "Coverage"), contr)
    p.numeros(32, 220, 1856, 140, [
        (S, t("R$ bi a mais por mês", "Extra R$ bn per month"), t("R$ bilhões a mais por mês", "Extra R$ billion per month")),
        (S, t("Aumento da folha", "Payroll increase"), t("Aumento sobre a folha", "Increase over payroll")),
        (S, t("R$ bi a mais por ano", "Extra R$ bn per year"), t("R$ bilhões a mais por ano", "Extra R$ billion per year")),
        (S, t("Vagas, milhões", "Jobs, millions"), t("Vagas: teto mecânico, não previsão (milhões)",
                                                    "Jobs: mechanical ceiling, not a forecast (m)"))])
    rank = [(S, "no_ranking", ["sim"])]
    p.barras("rank", 32, 384, 1100, 636, C(S, "setor", t("Setor", "Sector")),
             M(S, t("Aumento do setor", "Sector increase")),
             t("Quanto a folha do setor sobe (escolha o setor na página Seu setor)",
               "How much the sector's payroll rises (pick a sector on Your sector)"),
             cor_med=(S, t("Cor do ranking", "Ranking colour")), desc=True, filtro=rank)
    p.barras("reais", 1156, 384, 732, 636, C(S, "setor", t("Setor", "Sector")),
             M(S, t("R$ bi a mais por mês", "Extra R$ bn per month")),
             t("Quanto isso dá em reais: R$ bilhões a mais por mês", "What it means in reais: extra R$ billion per month"),
             cor_med=(S, t("Cor do ranking", "Ranking colour")), desc=True, filtro=rank)

    # ---------- 2. Seu setor
    p = nova(1, t("Por que o seu setor sobe esse tanto?", "Why does your sector go up this much?"),
             t(f"O aumento é a fatia da folha que vai para quem tem contrato de 44h, vezes {L.pct(ac40, 0)}: contratando "
               "para chegar às 40h, cada hora fica 10% mais cara. Quem tem contrato de 44h ganha menos, por isso a fatia "
               "da folha é menor que a fatia de pessoas.",
               f"The increase is the share of payroll paid to people on 44h contracts, times {L.pct(ac40, 0)}: hiring "
               "to reach 40h makes each hour 10% dearer. People on 44h contracts earn less, so their payroll share is "
               "smaller than their headcount share."), largura=1480)
    p.segmentacao("ssetor", 1540, 108, 348, 90, "dim_setor", "setor", t("Escolha o setor", "Choose the sector"), setor_ini)
    IN = "indicadores"
    p.numeros(32, 220, 1856, 140, [
        (IN, t("Aumento em 40h no setor", "Sector increase at 40h"), t("Aumento da folha em 40h, contratando",
                                                                     "Payroll increase at 40h, hiring")),
        (IN, t("Pessoas com 44h no setor", "Sector people on 44h"), t("Têm contrato de 44h", "On 44h contracts")),
        (IN, t("R$ bi a mais no setor", "Sector extra R$ bn"), t("R$ bilhões a mais por mês", "Extra R$ billion per month")),
        (IN, t("A conta do setor", "Sector maths"), t("A conta: fatia da folha × 10%", "The maths: payroll share × 10%"))])
    CO = "composicao"
    p.barras("comp", 32, 384, 900, 636, C(CO, "medida", t("Medida", "Measure")),
             M(CO, t("Valor da composição", "Composition value")),
             t("O que compõe o aumento: setor escolhido (vermelho) contra a média geral (cinza)",
               "What makes up the increase: chosen sector (red) against the overall average (grey)"),
             serie=C(CO, "quem", t("Comparação", "Comparison")),
             cores_serie=(CO, "quem", {t("Neste setor", "This sector"): VERMELHO,
                                       t("Média geral", "Overall average"): CINZA_MED}), legenda=True)
    SA = "salarios_setor"
    p.barras("sal", 956, 384, 932, 300, C(SA, "grupo", t("Contrato", "Contract")),
             M(SA, t("Salário médio do setor", "Sector average salary")),
             t("Salário médio no setor: contrato de 44h contra contratos menores",
               "Average salary in the sector: 44h contracts against shorter ones"),
             cores_serie=(SA, "grupo", {t("Contrato de 44h", "44h contract"): VERMELHO,
                                        t("Abaixo de 44h", "Below 44h"): CINZA_CLARO}))
    p.barras("dez", 956, 708, 932, 312, C(S, "setor", t("Setor", "Sector")),
             M(S, t("Aumento do setor", "Sector increase")),
             t("Onde o setor fica entre os dez (40h, contratando)", "Where the sector sits among the ten (40h, hiring)"),
             cor_med=(S, t("Cor do setor escolhido", "Chosen sector colour")), desc=True,
             filtro=rank + [(S, "fase", ["40h"]), (S, "forma", [contr])])

    # ---------- 3. Seu ramo
    r07 = info["ramos"]["07"]
    baixo, alto = min(r07, key=r07.get), max(r07, key=r07.get)
    com = info["ramo_kpi"][L.setor("04")]
    minusc = lambda s: s[0].lower() + s[1:]
    p = nova(2, t("Dentro do setor, o ramo muda a conta", "Within a sector, the industry changes the bill"),
             t(f"Em {minusc(L.setor('07'))}, o aumento vai de {L.pct(r07[baixo])} ({D.DIVISOES[baixo][0].lower()}, com "
               f"muita gente abaixo de 40h) a {L.pct(r07[alto])} ({D.DIVISOES[alto][0].lower()}). A rotatividade ajuda: no "
               f"comércio, as vagas para chegar às 40h equivalem a {N(com['semanas'], 0)} semanas de contratações normais. "
               "Domésticos não aparecem: não estão na RAIS nem no CAGED.",
               f"In {minusc(L.setor('07'))}, the increase ranges from {L.pct(r07[baixo])} ({D.DIVISOES[baixo][1].lower()}, "
               f"with many below 40h) to {L.pct(r07[alto])} ({D.DIVISOES[alto][1].lower()}). Turnover helps: in retail "
               f"and wholesale, the jobs needed for 40h equal {N(com['semanas'], 0)} weeks of normal hiring. Domestic "
               "workers are not shown: they are not in RAIS or CAGED."), largura=1480)
    p.segmentacao("ssetor", 1540, 108, 348, 90, "dim_setor", "setor", t("Escolha o setor", "Choose the sector"), setor_ini)
    RK = "ramo_kpi"
    p.numeros(32, 220, 1856, 140, [
        (RK, t("Contratações por mês", "Hires per month"), t("Contratações por mês hoje (mil)", "Hires per month today (thousand)")),
        (RK, t("Desligamentos por vínculo", "Separations per job"), t("Desligamentos em 12 meses, por vínculo",
                                                                     "Separations in 12 months, per job")),
        (RK, t("Vagas para as 40h", "Jobs for 40h"), t("Vagas para chegar às 40h (mil, teto)", "Jobs needed for 40h (thousand, ceiling)")),
        (RK, t("Semanas de contratação", "Weeks of hiring"), t("Semanas de contratação normal", "Weeks of normal hiring"))])
    RH, RA, RC = "ramo_horas", "ramo_aumento", "ramo_caged"
    faixas = [v[L.en] for v in D.ROTULOS["horas"].values()]
    p.barras("horas", 32, 384, 820, 636, C(RH, "ramo", t("Ramo", "Industry")),
             M(RH, t("Parcela dos vínculos", "Share of jobs")),
             t(f"Horas no contrato, nos {D.RAMOS_POR_SETOR} ramos com mais vínculos (vermelho: 44h)",
               f"Contract hours in the {D.RAMOS_POR_SETOR} industries with most jobs (red: 44h)"),
             serie=C(RH, "faixa", t("Horas no contrato", "Contract hours")),
             cores_serie=(RH, "faixa", dict(zip(faixas, (LINHA, CINZA_CLARO, CINZA_MED, CINZA_TXT, VERMELHO)))),
             tipo="hundredPercentStackedBarChart", rot=False, legenda=True)
    p.barras("aum", 876, 384, 520, 636, C(RA, "ramo", t("Ramo", "Industry")),
             M(RA, t("Aumento no ramo", "Industry increase")),
             t("Aumento em 40h, contratando", "Increase at 40h, hiring"), cor_med=(RA, t("Cor do ramo", "Industry colour")))
    p.linha("caged", 1420, 384, 468, 636, C(RC, "mes", t("Mês", "Month")), M(RC, t("Mil por mês", "Thousand per month")),
            C(RC, "movimento", t("Movimento", "Movement")),
            (RC, "movimento", {t("Contratações", "Hires"): VERMELHO, t("Desligamentos", "Separations"): CINZA_MED}),
            t(f"Contratações e desligamentos por mês, mil (CAGED, {info['caged'][0]} a {info['caged'][1]})",
              f"Hires and separations per month, thousand (CAGED, {info['caged'][0]} to {info['caged'][1]})"), zero=True)

    # ---------- 4. Quem faz 44h
    nac = info["nacional"]
    h44, hm = nac["salario_44h"] / (nac["horas_44h"] * 5), nac["salario_menos"] / (nac["horas_menos"] * 5)
    p = nova(3, t("O contrato de 44h concentra quem ganha menos", "44h contracts concentrate the lowest paid"),
             t(f"Quem tem contrato de 44h ganha R$ {N(h44, 2)} por hora; quem tem contrato menor, R$ {N(hm, 2)}. "
               f"Com até 2 salários mínimos, mais de 8 em cada 10 estão nas 44h; acima de 10, menos de 4. O tempo livre só "
               "vem se a empresa contratar: com hora extra, a pessoa segue nas 44h e ganha renda, não tempo.",
               f"People on 44h contracts earn R$ {N(h44, 2)} an hour; on shorter contracts, R$ {N(hm, 2)}. "
               f"Up to 2 minimum wages, over 8 in 10 are on 44h; above 10, fewer than 4. Free time only comes if the "
               "firm hires: with overtime, people stay on 44h and gain income, not time."))
    RS = "resumo"
    p.numeros(32, 220, 1856, 140, [
        (RS, t("Salário-hora 44h", "Hourly pay 44h"), t("Salário por hora, contrato de 44h", "Hourly pay, 44h contract")),
        (RS, t("Salário-hora menor", "Hourly pay shorter"), t("Salário por hora, contrato menor", "Hourly pay, shorter contract")),
        (RS, t("Horas livres", "Free hours"), t("Horas livres a mais por ano, se a empresa contratar",
                                               "Extra free hours a year, if the firm hires")),
        (RS, t("Pessoas com 44h", "People on 44h"), t("Com contrato de 44h (milhões; informais fora)",
                                                     "On 44h contracts (millions; informal excluded)"))], cores={0: VERMELHO})
    Q = "quem"
    p.barras("grupos", 32, 384, 900, 636, C(Q, "grupo", t("Grupo", "Group")), M(Q, t("Com 44h no grupo", "Group on 44h")),
             t(f"Quem tem contrato de 44h: escolaridade, raça e sexo (tracejado: média, {L.pct(nac['pct_44h'], 0)})",
               f"Who is on a 44h contract: schooling, race and sex (dashed: average, {L.pct(nac['pct_44h'], 0)})"),
             cor_med=(Q, t("Cor do grupo", "Group colour")), ref=round(nac["pct_44h"], 4))
    FX = "faixa"
    p.barras("faixa", 956, 384, 932, 300, C(FX, "grupo", t("Faixa", "Band")), M(FX, t("Com 44h na faixa", "Band on 44h")),
             t("Por faixa de salário (múltiplos do mínimo), com contrato de 44h",
               "By pay band (minimum wages), on 44h contracts"), cor_med=(FX, t("Cor da faixa", "Band colour")))
    SX = "sexo_setor"
    p.barras("sexo", 956, 708, 932, 312, C(SX, "setor", t("Setor", "Sector")), M(SX, t("Com 44h por sexo", "On 44h by sex")),
             t("Homem ou mulher? Dentro do setor, a diferença some", "Men or women? Within a sector, the gap disappears"),
             serie=C(SX, "sexo", t("Sexo", "Sex")),
             cores_serie=(SX, "sexo", {t("Mulheres", "Women"): VERMELHO, t("Homens", "Men"): CINZA_MED}), legenda=True)

    # ---------- 5. Porte
    pq, gd = info["porte"]["1-4"], info["porte"]["1000+"]
    p = nova(4, t("A empresa pequena tem aumento maior, mas a maior parte dos reais está nas grandes",
                  "Small firms see a bigger increase, but most of the reais are in big ones"),
             t(f"Aumento da folha em 40h, contratando: {L.pct(pq)} no estabelecimento com 1 a 4 empregados e {L.pct(gd)} "
               "no de 1.000 ou mais (tamanho do estabelecimento, não do grupo). Sem as medidas do art. 5º para MEI, ME e "
               "EPP, que dependem de lei complementar e exigem manter o emprego. Escolha um setor à direita.",
               f"Payroll increase at 40h, hiring: {L.pct(pq)} in workplaces with 1 to 4 employees and {L.pct(gd)} in "
               "those with 1,000 or more (workplace, not company). Excludes the art. 5 measures for small firms, which "
               "depend on a complementary law and require keeping jobs. Pick a sector on the right."), largura=1480)
    p.segmentacao("sporte", 1540, 108, 348, 90, "dim_setor_porte", "setor", t("Ver o setor", "Show sector"),
                  info["setores_porte"][0])
    PO, PF, SI = "porte", "porte_fatia", "simples"
    obs = t("Observado", "Observed")
    p.linha("linha", 32, 220, 1220, 400, C(PO, "grupo", t("Empregados no estabelecimento", "Employees per workplace")),
            M(PO, t("Aumento por tamanho", "Increase by size")), C(PO, "serie", t("Série", "Series")),
            (PO, "serie", {obs: VERMELHO, t("Com o mesmo mix de setores do Brasil", "With Brazil's sector mix"): CINZA_CLARO}),
            t("Aumento da folha por número de empregados (cinza, em todos os setores: com o mix de setores do Brasil)",
              "Payroll increase by number of employees (grey, all sectors: with Brazil's sector mix)"),
            rot=True, mostrar_eixo=False)
    p.barras("fatia", 32, 644, 1220, 376, C(PF, "grupo", t("Empregados", "Employees")), M(PF, t("Fatia dos reais", "Share of reais")),
             t("De onde vêm os reais a mais, por número de empregados", "Where the extra reais come from, by employees"),
             tipo="clusteredColumnChart")
    simp = {"Simples Nacional": VERMELHO, "Simples (small-firm regime)": VERMELHO,
            t("Demais empresas", "Other firms"): CINZA_CLARO}
    simp = {k: v for k, v in simp.items() if k in set(abas["simples"]["grupo"])}
    for k, (nome_, tit, y, h) in enumerate((("s44", t("Simples contra as demais: contrato de 44h",
                                                       "Simples against other firms: 44h contracts"), 220, 400),
                                            ("saum", t("Simples contra as demais: aumento em 40h",
                                                       "Simples against other firms: increase at 40h"), 644, 376))):
        p.barras(nome_, 1276, y, 612, h, C(SI, "grupo", t("Regime", "Regime")), M(SI, t("Valor do Simples", "Simples value")),
                 tit, cores_serie=(SI, "grupo", simp), filtro=[(SI, "medida", [info["simples_medidas"][k]])])

    # ---------- 6. Estados e países
    sp_fatia, sp_pct = info["sp"]
    pi = info["paises"]
    p = nova(5, t("Onde pesa e como o Brasil se compara", "Where it weighs and how Brazil compares"),
             t(f"São Paulo concentra {L.pct(sp_fatia, 0)} do aumento em reais, mas lá o aumento ({L.pct(sp_pct)}) é dos "
               f"menores. No mundo, o Brasil trabalhou {N(pi['br'], 0)} horas por pessoa em {pi['ano']}, contra "
               f"{N(pi['br_inicio'][1], 0)} em {pi['br_inicio'][0]}. (No Tableau, estas barras são mapas.)",
               f"São Paulo holds {L.pct(sp_fatia, 0)} of the increase in reais, but its rate ({L.pct(sp_pct)}) is among the "
               f"lowest. Worldwide, Brazil worked {N(pi['br'], 0)} hours per worker in {pi['ano']}, against "
               f"{N(pi['br_inicio'][1], 0)} in {pi['br_inicio'][0]}. (In Tableau, these bars are maps.)"))
    UF, PM, PS = "estados", "paises_mapa", "paises_serie"
    p.barras("uf", 32, 220, 600, 800, C(UF, "uf", t("Estado", "State")), M(UF, t("Aumento no estado", "State increase")),
             t("Aumento da folha por estado (40h, contratando)", "Payroll increase by state (40h, hiring)"),
             cor_med=(UF, t("Cor do estado", "State colour")), desc=True)
    p.barras("ufat", 656, 220, 600, 380, C(UF, "uf", t("Estado", "State")), M(UF, t("Fatia do estado", "State share")),
             t("Onde se concentra o aumento: seis maiores estados", "Where the increase is concentrated: six largest states"),
             cor_med=(UF, t("Cor do estado", "State colour")), desc=True, filtro=[(UF, "top6", ["sim"])])
    nomes = [D.PAISES[c][L.en] for c in ("BRA", "USA", "DEU")]
    p.linha("serie", 656, 624, 600, 396, C(PS, "ano", t("Ano", "Year")), M(PS, t("Horas por ano", "Hours per year")),
            C(PS, "pais", t("País", "Country")), (PS, "pais", dict(zip(nomes, (VERMELHO, CINZA_MED, CINZA_CLARO)))),
            t("Brasil desde 1950, contra EUA e Alemanha (Penn World Table, via OWID)",
              "Brazil since 1950, against the US and Germany (Penn World Table, via OWID)"),
            filtro=[(PS, "a_cada_5", ["sim"])])
    p.barras("paises", 1280, 220, 608, 800, C(PM, "geo", t("País", "Country")), M(PM, t("Horas no ano", "Hours a year")),
             t(f"Horas trabalhadas por pessoa em {pi['ano']}, países escolhidos (inclui informais)",
               f"Hours worked per worker in {pi['ano']}, selected countries (includes informal work)"),
             cor_med=(PM, t("Cor do país", "Country colour")), desc=True)

    # ---------- 7. Sua empresa
    p = nova(6, t("Quanto muda a folha da sua empresa?", "How much does your firm's payroll change?"),
             t("Escolha quantas pessoas têm o mesmo contrato, as horas por semana dele, o salário médio e o regime. "
               "Valores por mês, com encargos, 13º e férias. Hora extra com 50% e o reflexo no descanso semanal.",
               "Pick how many people share the contract, its weekly hours, their average salary and the tax regime. "
               "Monthly values, with payroll taxes, 13th salary and vacation. Overtime at 50% plus weekly rest pay."),
             largura=1180)
    EM = "empresa"
    p.cartao("aviso", 1230, 104, 658, 100, EM, t("Aviso", "Note"), "", cor_valor=VERMELHO, pt=12, com_rotulo=False)

    def escolhas(p, campos, larg, passo):
        """Linha de listas; a mesma lista em duas páginas fica sincronizada (syncGroup)."""
        for k, (tab, col, rot, ini) in enumerate(campos):
            p.segmentacao(f"s{col}", round(32 + k * passo), 220, larg, 100, tab, col, rot, ini)
            v = p.visuais[-1]["visual"]
            v["syncGroup"] = {"groupName": col, "fieldChanges": True, "filterChanges": True}
            if isinstance(ini, int):   # lista de números: o filtro inicial é um número, não texto
                f = v["objects"]["general"][0]["properties"]["filter"]["filter"]
                f["Where"][0]["Condition"]["In"]["Values"] = [[{"Literal": {"Value": f"{ini}L"}}]]

    c_pessoas = ("p_pessoas", "pessoas", t("Pessoas com esse contrato", "People on this contract"), 10)
    c_horas = ("p_horas", "horas", t("Horas por semana no contrato", "Weekly hours in the contract"), 44)
    c_sal = ("p_salario", "salario", t("Salário médio por mês (R$)", "Average monthly salary (R$)"), 2800)
    c_reg = ("p_regime", "regime", t("Regime da empresa", "Tax regime"), info["regimes"]["geral"])
    escolhas(p, (c_pessoas, c_horas, c_sal, c_reg), 448, 472)
    p.numeros(32, 344, 1856, 130, [
        (EM, t("Custo hoje", "Cost today"), t("Custo mensal hoje dessas pessoas", "Their monthly cost today")),
        (EM, t("A mais nas 42h", "Extra at 42h"), t("A mais nas 42h, contratando", "Extra at 42h, hiring")),
        (EM, t("A mais nas 40h", "Extra at 40h"), t("A mais nas 40h, contratando", "Extra at 40h, hiring")),
        (EM, t("Pessoas a contratar", "Hires needed"), t("Pessoas a contratar nas 40h (inteiras)",
                                                         "Hires needed at 40h (whole people)"))], cores={2: VERMELHO})
    LI, CN, OP = "empresa_linha", "empresa_conta", "empresa_opcao"
    p.linha("linha", 32, 498, 900, 522, C(LI, "jornada", t("Jornada", "Weekly hours")), M(LI, t("A mais por mês", "Extra per month")),
            C(LI, "modo", t("Como cobrir", "Coverage")), (LI, "modo", {contr: VERMELHO, he: CINZA_MED}),
            t("Contratar ou pagar hora extra? A mais por mês em cada jornada",
              "Hire or pay overtime? Extra per month at each weekly limit"), rot=True, mostrar_eixo=False)
    p.barras("conta", 956, 498, 932, 300, C(CN, "componente", t("Componente", "Component")),
             M(CN, t("Parte do custo", "Cost part")), t("De onde vem o custo: por mês, nas 40h, contratando",
                                                        "Where the cost comes from: per month, at 40h, hiring"),
             cor_med=(CN, t("Cor da parte", "Part colour")))
    p.barras("opcao", 956, 822, 932, 198, C(OP, "opcao", t("Opção", "Option")),
             M(OP, t("A mais na opção", "Extra for option")),
             t("Contratando gente inteira: ninguém contrata meia pessoa (a mais por mês nas 40h, sem benefícios)",
               "Hiring whole people: nobody hires half a person (extra per month at 40h, without benefits)"))

    # ---------- 8. Extra ou contratar
    p = nova(7, t("Até que ponto vale pagar hora extra, e quando contratar?",
                  "How far does overtime pay off, and when should you hire?"),
             t("A hora extra custa 75% a mais que a hora normal (50% e o reflexo no descanso), mas não gera benefícios. Cada "
               "contratado traz salário, encargos e benefícios pagos pela empresa (vale-alimentação, plano de saúde), mesmo "
               "que falte pouca hora. Fora da conta: admissão, rescisão e adicional maior por convenção coletiva.",
               "Overtime costs 75% more than a regular hour (50% plus weekly rest pay) but brings no benefits. Each hire "
               "brings salary, payroll taxes and benefits paid by the firm (meal allowance, health plan), even if only a few "
               "hours are missing. Not included: hiring and severance costs, and higher overtime set by union agreements."))
    VI, VO = "virada", "virada_opcao"
    c_h2 = (*c_horas[:2], t("Horas por semana hoje", "Weekly hours today"), 44)
    escolhas(p, (c_pessoas, c_h2, ("p_limite", "limite", t("Nova jornada", "New weekly limit"), "42h"), c_sal, c_reg,
                 ("p_beneficios", "beneficios", t("Benefícios da empresa (R$/mês)", "Firm-paid benefits (R$/mo)"),
                  info["beneficios"])), 290, 313.2)
    p.numeros(32, 344, 1856, 130, [
        (VI, t("Horas para cobrir", "Hours to cover"), t("Horas por semana para cobrir", "Weekly hours to cover")),
        (VI, t("Extra compensa até", "Overtime pays up to"), t("Extra compensa até (horas por semana)",
                                                               "Overtime pays up to (weekly hours)")),
        (VI, t("Equipe de até", "Team of up to"), t("Só extra em equipes de até (pessoas)",
                                                    "Overtime only, teams of up to (people)")),
        (VI, t("Saída mais barata", "Cheapest way"), t("O mais barato sem demitir", "Cheapest without layoffs")),
        (VI, t("A mais por mês na saída", "Extra per month that way"), t("A mais por mês nessa saída",
                                                                         "Extra per month, cheapest way"))],
        cores={3: VERMELHO})
    p.barras("horas", 32, 498, 980, 522, C(VI, "hora", t("Horas por semana para cobrir", "Weekly hours to cover")),
             M(VI, t("Custo das horas", "Cost of the hours")),
             t("Quantas horas faltam? Custo por mês (cinza: extra; vermelho: contratar uma pessoa; preto: você)",
               "How many hours are missing? Monthly cost (grey: overtime; red: hire one person; black: you)"),
             cor_med=(VI, t("Cor das horas", "Hours colour")), tipo="clusteredColumnChart", mostrar_eixo=True, rot=False)
    p.barras("saidas", 1036, 498, 852, 270, C(VO, "saida", t("Saída", "Option")),
             M(VO, t("A mais na saída", "Extra for the option")),
             t("E se mudar o tamanho da equipe? A mais por mês (vermelho: a mais barata dentro da lei)",
               "What if the team size changes? Extra per month (red: cheapest within the law)"),
             cor_med=(VO, t("Cor da saída", "Option colour")))
    cols = [C(VO, "saida", t("Saída", "Option")), M(VO, t("Equipe", "Team"), t("Pessoas", "People")),
            M(VO, t("Extra por pessoa", "Overtime per person"), t("Extra por pessoa na semana", "Weekly overtime each")),
            M(VO, t("Dentro da lei", "Within the law"), t("Até 10h extras", "Up to 10h"))]
    tabela(p, "equipe", 1036, 792, 852, 228, cols, [2.6, 0.8, 1.7, 1.0],
           t("Pessoas e horas em cada saída", "People and hours in each option"))

    # ---------- 9. Conferência
    p = nova(8, t("Dá para confiar nesses números?", "Can you trust these numbers?"),
             t(f"Comparamos com estudos publicados e com os totais oficiais. Os {L.pct(c40[1])} são sobre toda a folha, com "
               f"domésticos; por vínculo CLT, como o Ipea mede, dá {L.pct(D.ESTUDOS['ipea'][1], 2)}. As contas têm teste "
               "automático.",
               f"We compared them with published studies and official totals. The {L.pct(c40[1])} is over the whole "
               f"payroll, with domestic workers; per formal job, as Ipea measures it, it is "
               f"{L.pct(D.ESTUDOS['ipea'][1], 2)}. The calculations have automated tests."))
    CF, CP, LK = "conf_faixas", "conf_pontos", "links"
    rot_cf = C(CF, "rotulo", t("Estudo", "Study"))
    v = p.add("faixas", 32, 220, 900, 400, {"visualType": "barChart", "query": {"queryState": {
        "Category": {"projections": [rot_cf]},
        "Y": {"projections": [M(CF, t("Início da faixa", "Range start")), M(CF, t("Largura da faixa", "Range width"))]}},
        "sortDefinition": {"sort": [{"field": rot_cf["field"], "direction": "Ascending"}]}},
        "objects": {**eixos(mostrar_valor=True), "labels": rotulos(11, False),
                    "legend": [{"properties": {"show": lit("false")}}],
                    "dataPoint": [{"properties": {"fill": cor("#FFFFFF")},
                                   "selector": {"metadata": f"{CF}.{t('Início da faixa', 'Range start')}"}},
                                  {"properties": {"fill": cor(CINZA_MED)},
                                   "selector": {"metadata": f"{CF}.{t('Largura da faixa', 'Range width')}"}}]},
        "visualContainerObjects": titulo(t("Custo por ano nas 40h, R$ bilhões: de contratar a pagar hora extra",
                                           "Yearly cost at 40h, R$ billion: from hiring to overtime")),
        "drillFilterOtherVisuals": True})
    p.barras("pontos", 32, 644, 900, 376, C(CP, "indicador", t("Indicador", "Indicator")),
             M(CP, t("Valor do indicador", "Indicator value")),
             t("Nosso cálculo e os estudos, no mesmo indicador (cinza: estudo; vermelho: nosso)",
               "Our estimate and the studies, same indicator (grey: study; red: ours)"),
             serie=C(CP, "quem", t("Quem", "Who")),
             cores_serie=(CP, "quem", {t("Estudo", "Study"): CINZA_MED, t("Nosso", "Ours"): VERMELHO}))
    cols = [C(LK, "estudo", t("Fonte", "Source")), C(LK, "quem", t("Quem fez", "Made by")),
            C(LK, "ano", t("Ano", "Year")), C(LK, "url", "Link")]
    tabela(p, "links", 956, 220, 932, 400, cols, [2.2, 1.3, 0.5, 0.6],
           t("Leia os estudos (clique no ícone do link)", "Read the studies (click the link icon)"))
    textos = t(
        "Fora da conta: a segunda folga semanal (art. 7º, XV), que vale também para quem já faz 40h ou menos; admissão, "
        "benefícios e desoneração; e o reequilíbrio dos contratos com o poder público (art. 9º), que passa parte do custo "
        "ao Estado. Já descontados: diploma superior com salário de 2,5 tetos do INSS ou mais (art. 8º). No agro, o INSS "
        "patronal é sobre a receita.\n\n"
        "Projeções: a CNI (entidade da indústria) estima -0,7% do PIB (R$ 76,9 bi) num modelo de equilíbrio geral; "
        "Fernando Duque (Blog do Ibre, opinião do autor) vê custo imediato alto nos setores intensivos em mão de obra.\n\n"
        "Experiências passadas: Brasil, 1988 (48h para 44h), sem queda de emprego (Gonzaga, Menezes-Filho e Camargo, "
        "2003); Portugal, 1996, menos postos fechados (Raposo e van Ours, 2010); França, 1982, com perda de empregos "
        "(Crépon e Kramarz, 2002).",
        "Not included: the second weekly rest day (art. 7, XV), which also applies to those already on 40h or less; "
        "hiring costs, benefits and payroll tax relief; and the rebalancing of government contracts (art. 9), which "
        "shifts part of the cost to the state. Already excluded: graduates earning 2.5 times the social security cap "
        "or more (art. 8). In agriculture, employer social security is paid on revenue.\n\n"
        "Projections: CNI (the industry federation) estimates -0.7% of GDP (R$ 76.9 bn) in a general equilibrium "
        "model; Fernando Duque (Ibre blog, author's opinion) sees a high immediate cost in labour-intensive sectors.\n\n"
        "Past experience: Brazil, 1988 (48h to 44h), no drop in employment (Gonzaga, Menezes-Filho and Camargo, 2003); "
        "Portugal, 1996, fewer jobs destroyed (Raposo and van Ours, 2010); France, 1982, jobs were lost (Crépon and "
        "Kramarz, 2002).")
    p.bloco("txt", 956, 644, 932, 376)
    p.texto("ttxt", 980, 654, 880, 40, t("O que fica de fora e o que se discute", "What is left out and what is debated"),
            14, False, fonte=TITULO)
    p.texto("xtxt", 980, 696, 890, 318, textos, 11, False, CINZA_TXT)
    return out


def gerar_relatorio(pj, abas, info):
    rel = pj.rp / "definition"
    escrever(AQUI / f"{pj.nome}.pbip", json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{pj.nome}.Report"}}],
                                                  "settings": {"enableAutoRecovery": True}}, indent=2))
    escrever(pj.rp / "definition.pbir", json.dumps({"version": "4.0", "datasetReference": {
        "byPath": {"path": f"../{pj.nome}.SemanticModel"}}}, indent=2))
    escrever(pj.rp / ".platform", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": pj.nome}, "config": {"version": "2.0", "logicalId": uid(pj.nome, "rp")}},
        indent=2))
    escrever(rel / "version.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"}, indent=2))
    escrever(rel / "report.json", json.dumps(report_json(), indent=2, ensure_ascii=False))
    ps = paginas(pj, abas, info)
    escrever(rel / "pages" / "pages.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.pid for p in ps], "activePageName": ps[0].pid}, indent=2))
    for p in ps:
        p.gravar()
    rr = pj.rp / "StaticResources" / "RegisteredResources"
    rr.mkdir(parents=True, exist_ok=True)
    shutil.copy(LOGO, rr / LOGO_NOME)
    shutil.copy(TEMA_ARQ, rr / TEMA)
    bt = pj.rp / "StaticResources" / "SharedResources" / "BaseThemes"
    bt.mkdir(parents=True, exist_ok=True)
    shutil.copy(BASE_TEMA, bt / "Fluent2-CY26SU10.json")
    return ps


def main():
    cods = [a for a in sys.argv[1:] if not a.startswith("--")] or ["pt", "en"]
    for cod in cods:
        L = Idioma(cod)
        pj = Projeto(L)
        for pasta in (pj.sm, pj.rp):
            if pasta.exists():
                shutil.rmtree(pasta)
        abas, info = preparar(L)
        info["simples_medidas"] = list(dict.fromkeys(abas["simples"]["medida"]))
        gerar_modelo(pj, abas, medidas(L, info))
        ps = gerar_relatorio(pj, abas, info)
        print(f"PBIP gerado: {pj.nome} ({len(ps)} páginas)")


if __name__ == "__main__":
    main()
