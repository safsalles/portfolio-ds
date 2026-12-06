"""Gera o painel Vasco Moda no Power BI (PBIP): modelo em TMDL e telas em PBIR.

É a versão Power BI do painel do Tableau Public (tableau/), com as mesmas 5 páginas e os mesmos números.
Os dados vêm de resultados/ (saída de scripts/rodar_tudo.py); o script prepara as tabelas em powerbi/dados/.

Uso: python powerbi/gerar_pbip.py              (com o Power BI Desktop fechado)
     python powerbi/gerar_pbip.py --publicar   (grava um caminho genérico em PastaDados, para versionar)
"""
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
RES = RAIZ / "resultados"
PBI = RAIZ / "powerbi"
DADOS = PBI / "dados"
NOME = "vasco-moda"
SM = PBI / f"{NOME}.SemanticModel"
RP = PBI / f"{NOME}.Report"
PORTFOLIO = RAIZ.parents[1]
TEMA_ARQ = PORTFOLIO / "auxiliar" / "padrao-paineis" / "powerbi" / "tema-vasco.json"
BASE_TEMA = PORTFOLIO / "varejo" / "pricing-olist" / "powerbi" / "pbip" / "pricing-olist.Report" / "StaticResources" \
    / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU10.json"
LOGO = RAIZ / "tableau" / "assets" / "logo-vasco-moda.png"
NS = uuid.UUID("5f1d2c80-0000-4000-8000-00000000a002")

PRETO, VERMELHO, CINZA_TXT, CINZA_MED, CINZA_CLARO, LINHA = "#111111", "#D62828", "#4A4745", "#8A8683", "#C9C5C1", "#E3DFDB"
VERMELHO_CLARO = "#F2A5A2"
TITULO, CORPO = "Georgia", "Trebuchet MS"   # padrão: auxiliar/padrao-paineis/PADRAO.md
RAIO = 20

SEGMENTOS = ["Fiéis de alto valor", "Recentes de 1 compra", "Em risco", "Perdidos"]
ACAO = {"Fiéis de alto valor": "Fidelidade e lançamentos antecipados",
        "Recentes de 1 compra": "Incentivar a 2ª compra em 90 dias",
        "Em risco": "Reativação com cupom",
        "Perdidos": "Contato de baixo custo; não priorizar"}
NOME_VAR = {"dias_desde_cadastro": "Dias desde o cadastro", "recencia_dias": "Dias desde a última compra",
            "frequencia": "Pedidos anteriores", "pedidos_ult_90d": "Pedidos nos últimos 90 dias",
            "genero": "Gênero", "categorias_distintas": "Categorias compradas", "idade": "Idade",
            "monetario": "Valor gasto", "ticket_medio": "Ticket médio", "pais": "País",
            "origem_trafego": "Origem do tráfego", "itens_por_pedido": "Itens por pedido",
            "taxa_devolucao": "Taxa de devolução"}
TOTAL = "Total da loja"


def uid(*partes) -> str:
    return str(uuid.uuid5(NS, "/".join(partes)))


def escrever(caminho: Path, texto: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- formatação pt-BR (textos fixos)
def _troca(s):
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def f_pct(v, casas=1):
    return _troca(f"{v:.{casas}%}")


def f_dec(v, casas=2):
    return _troca(f"{v:.{casas}f}")


# ---------------------------------------------------------------- dados
def preparar_dados() -> dict:
    """Escreve powerbi/dados/*.csv a partir de resultados/ e devolve o json de resultados."""
    d = json.loads((RES / "resultados.json").read_text(encoding="utf-8"))
    DADOS.mkdir(parents=True, exist_ok=True)
    base = d["base"][0]
    st = {s["status"]: s["pct"] / 100 for s in d["status"]}
    met = {m["modelo"]: m for m in d["recompra_metricas"]}
    lift = {x["decil"]: x for x in d["recompra_lift"]}
    teste = next(r for r in d["recompra_base"] if r["conjunto"] == "teste")
    tot = next(e for e in d["previsao_erro"] if e["categoria"] == "TOTAL")
    mensal = pd.read_csv(RES / "exp_receita_mensal.csv")

    pd.DataFrame([{
        "clientes": base["clientes"], "pedidos": base["pedidos"],
        "receita_liquida": round(mensal["receita_liquida"].sum(), 2),
        "pct_devolvidos": st["Returned"], "pct_cancelados": st["Cancelled"],
        "clientes_rfm": d["rfm_base"][0]["clientes"],
        "auc_arvores": met["boosted_tree"]["roc_auc"], "auc_logistica": met["regressao_logistica"]["roc_auc"],
        "taxa_recompra_teste": teste["taxa"], "lift_decil1": lift[1]["lift"],
        "captura_top3": lift[3]["captura_acumulada"], "clientes_acima_15pct": d["recompra_scores"][0]["acima_15pct"],
        "wape_arima_total": tot["wape_arima"], "wape_ingenuo_total": tot["wape_ingenuo"],
        "series": d["previsao_resumo"]["series"], "arima_vence": d["previsao_resumo"]["arima_vence"],
    }]).to_csv(DADOS / "resumo.csv", index=False)

    m = mensal[["mes", "receita_liquida"]].copy()
    m.to_csv(DADOS / "receita_mensal.csv", index=False)

    perf = pd.read_csv(RES / "rfm_perfil.csv").set_index("segmento")
    total_cli = d["rfm_base"][0]["clientes"]
    total_rec = perf["receita_total"].sum()
    pd.DataFrame([{
        "ordem": i + 1, "segmento": s, "clientes": int(perf.loc[s, "clientes"]),
        "recencia_media": perf.loc[s, "recencia_media"], "frequencia_media": perf.loc[s, "frequencia_media"],
        "monetario_medio": perf.loc[s, "monetario_medio"],
        "pct_clientes": perf.loc[s, "clientes"] / total_cli, "pct_receita": perf.loc[s, "receita_total"] / total_rec,
        "acao": ACAO[s]} for i, s in enumerate(SEGMENTOS)]).to_csv(DADOS / "segmentos.csv", index=False)

    k = pd.read_csv(RES / "rfm_selecao_k.csv").sort_values("k")
    k.rename(columns={"davies_bouldin_index": "davies_bouldin"})[["k", "davies_bouldin"]].to_csv(
        DADOS / "selecao_k.csv", index=False)

    lf = pd.read_csv(RES / "recompra_lift.csv")
    lf["decil_txt"] = lf["decil"].astype(str) + "º"
    lf[["decil", "decil_txt", "lift", "captura_acumulada"]].to_csv(DADOS / "lift.csv", index=False)

    imp = pd.read_csv(RES / "recompra_importancia.csv").head(5)
    pd.DataFrame({"variavel": [NOME_VAR.get(v, v) for v in imp["feature"]], "ganho": imp["ganho"]}).to_csv(
        DADOS / "importancia.csv", index=False)

    pv = pd.read_csv(RES / "previsao_tableau.csv")
    pv = pv[pv["semana"] >= "2025-01-01"].copy()
    pv["categoria"] = pv["categoria"].replace({"TOTAL": TOTAL})
    larga = pv.pivot_table(index=["semana", "categoria"], columns="tipo", values="receita").reset_index()
    faixa = pv[pv["tipo"] == "previsto"][["semana", "categoria", "limite_inf", "limite_sup"]]
    larga = larga.merge(faixa, on=["semana", "categoria"], how="left")
    larga = larga.rename(columns={"real": "receita_real", "previsto": "receita_prevista"})
    larga[["semana", "categoria", "receita_real", "receita_prevista", "limite_inf", "limite_sup"]].to_csv(
        DADOS / "previsao.csv", index=False)

    er = pd.read_csv(RES / "previsao_erro.csv").sort_values("receita_periodo", ascending=False).reset_index(drop=True)
    pd.DataFrame({"ordem": range(1, len(er) + 1),
                  "serie": er["categoria"].replace({"TOTAL": TOTAL}),
                  "wape_arima": er["wape_arima"], "wape_ingenuo": er["wape_ingenuo"],
                  "melhor": ["ARIMA" if a < b else "Ingênuo" for a, b in zip(er["wape_arima"], er["wape_ingenuo"])]
                  }).to_csv(DADOS / "erro_series.csv", index=False)
    return d


# ---------------------------------------------------------------- modelo
T, I, N, D = "text", "int", "num", "date"
TIPO_TMDL = {T: ("string", None), I: ("int64", "0"), N: ("double", None), D: ("dateTime", "dd/mm/yyyy")}
TIPO_M = {T: "type text", I: "Int64.Type", N: "type number", D: "type date"}
US0, US2, PCT1 = '"US$ "#,0', '"US$ "#,0.00', "0.0%"


def _s(col, fmt="#,0"):
    return f"SUM ( resumo[{col}] )", fmt


def _seg(s):
    return f'CALCULATE ( SUM ( segmentos[clientes] ), segmentos[segmento] = "{s}" )'


TABELAS = {
    "resumo": dict(cols=[("clientes", I), ("pedidos", I), ("receita_liquida", N), ("pct_devolvidos", N),
                         ("pct_cancelados", N), ("clientes_rfm", I), ("auc_arvores", N), ("auc_logistica", N),
                         ("taxa_recompra_teste", N), ("lift_decil1", N), ("captura_top3", N),
                         ("clientes_acima_15pct", I), ("wape_arima_total", N), ("wape_ingenuo_total", N),
                         ("series", I), ("arima_vence", I)],
                   medidas=[
                       ("Clientes com pedido", *_s("clientes"), "Clientes com pelo menos um pedido na foto da base."),
                       ("Total de pedidos", *_s("pedidos"), "Pedidos na foto da base (01/12/2026)."),
                       ("Receita líquida", "SUM ( resumo[receita_liquida] )", US0,
                        "Receita sem itens cancelados e devolvidos, todo o período."),
                       ("Receita líquida (mi)", 'FORMAT ( SUM ( resumo[receita_liquida] ) / 1000000, "0.00" ) & " mi"',
                        None, "Receita líquida em milhões de US$, como texto para o cartão."),
                       ("Itens devolvidos %", *_s("pct_devolvidos", PCT1), "Parte dos itens com status Returned."),
                       ("Itens cancelados %", *_s("pct_cancelados", PCT1), "Parte dos itens com status Cancelled."),
                       ("AUC árvores", *_s("auc_arvores", "0.000"), "AUC das árvores com boosting no teste."),
                       ("AUC logística", *_s("auc_logistica", "0.000"), "AUC da regressão logística no teste."),
                       ("Lift 1º decil", 'FORMAT ( SUM ( resumo[lift_decil1] ), "0.00" ) & "×"', None,
                        "Quantas vezes a recompra dos 10% de cima supera a média."),
                       ("Captura 30% de cima", *_s("captura_top3", PCT1),
                        "Parte das recompras que cai nos 3 primeiros decis."),
                       ("Clientes acima de 15%", *_s("clientes_acima_15pct"),
                        "Clientes pontuados hoje com probabilidade de recompra acima de 15%."),
                       ("WAPE ARIMA total", *_s("wape_arima_total", PCT1),
                        "Erro do ARIMA_PLUS no total da loja (13 semanas de teste)."),
                       ("WAPE ingênuo total", *_s("wape_ingenuo_total", PCT1),
                        "Erro do modelo ingênuo (média de 4 semanas) no total da loja."),
                       ("Séries que o ARIMA ganha",
                        'FORMAT ( SUM ( resumo[arima_vence] ), "0" ) & " de " & FORMAT ( SUM ( resumo[series] ), "0" )',
                        None, "Em quantas séries o ARIMA_PLUS erra menos que o ingênuo."),
                   ]),
    "receita_mensal": dict(cols=[("mes", D), ("receita_liquida", N)], medidas=[
        ("Receita do mês", "SUM ( receita_mensal[receita_liquida] )", US0, "Receita líquida do mês (US$).")]),
    "segmentos": dict(cols=[("ordem", I), ("segmento", T), ("clientes", I), ("recencia_media", N),
                            ("frequencia_media", N), ("monetario_medio", N), ("pct_clientes", N),
                            ("pct_receita", N), ("acao", T)],
                      sort={"segmento": "ordem"},
                      fmt={"clientes": "#,0", "recencia_media": "#,0", "frequencia_media": "0.00",
                           "monetario_medio": US2},
                      medidas=[("% dos clientes", "SUM ( segmentos[pct_clientes] )", PCT1,
                                "Parte dos clientes do RFM em cada segmento."),
                               ("% da receita", "SUM ( segmentos[pct_receita] )", PCT1,
                                "Parte da receita gerada por cada segmento."),
                               ("Clientes Fiéis", _seg("Fiéis de alto valor"), "#,0", "Clientes fiéis de alto valor."),
                               ("Clientes Recentes", _seg("Recentes de 1 compra"), "#,0", "Clientes recentes de 1 compra."),
                               ("Clientes Em risco", _seg("Em risco"), "#,0", "Clientes em risco."),
                               ("Clientes Perdidos", _seg("Perdidos"), "#,0", "Clientes perdidos."),
                               ("% da receita dos fiéis",
                                'CALCULATE ( SUM ( segmentos[pct_receita] ), segmentos[segmento] = "Fiéis de alto valor" )',
                                PCT1, "Parte da receita que vem dos fiéis de alto valor."),
                               ("Cor da receita", 'IF ( SELECTEDVALUE ( segmentos[segmento] ) = "Fiéis de alto valor", '
                                '"#D62828", "#111111" )', None, "Cor da barra de receita: vermelho só nos fiéis.")]),
    "selecao_k": dict(cols=[("k", I), ("davies_bouldin", N)], medidas=[
        ("Davies-Bouldin", "SUM ( selecao_k[davies_bouldin] )", "0.00",
         "Índice Davies-Bouldin do k-means (menor é melhor).")]),
    "lift": dict(cols=[("decil", I), ("decil_txt", T), ("lift", N), ("captura_acumulada", N)],
                 sort={"decil_txt": "decil"},
                 medidas=[("Lift do decil", "SUM ( lift[lift] )", "0.00", "Recompra do decil ÷ recompra média."),
                          ("Recompras capturadas", "SUM ( lift[captura_acumulada] )", "0%",
                           "Parte acumulada das recompras até o decil."),
                          ("Cor do decil", 'IF ( MAX ( lift[decil] ) <= 3, "#D62828", "#C9C5C1" )', None,
                           "Vermelho nos 3 decis que recebem a campanha; cinza nos outros.")]),
    "importancia": dict(cols=[("variavel", T), ("ganho", N)], medidas=[
        ("Ganho de informação", "SUM ( importancia[ganho] )", "0.0", "Ganho de informação da variável nas árvores.")]),
    "previsao": dict(cols=[("semana", D), ("categoria", T), ("receita_real", N), ("receita_prevista", N),
                           ("limite_inf", N), ("limite_sup", N)],
                     medidas=[("Real", "SUM ( previsao[receita_real] )", US0, "Receita semanal real (US$)."),
                              ("Prevista", "SUM ( previsao[receita_prevista] )", US0,
                               "Previsão do ARIMA_PLUS final (US$)."),
                              ("Limite inferior", "SUM ( previsao[limite_inf] )", US0, "Limite inferior da faixa de 90%."),
                              ("Limite superior", "SUM ( previsao[limite_sup] )", US0,
                               "Limite superior da faixa de 90%.")]),
    "erro_series": dict(cols=[("ordem", I), ("serie", T), ("wape_arima", N), ("wape_ingenuo", N), ("melhor", T)],
                        sort={"serie": "ordem"},
                        medidas=[("ARIMA", "SUM ( erro_series[wape_arima] )", PCT1, "WAPE do ARIMA_PLUS na série."),
                                 ("Ingênuo", "SUM ( erro_series[wape_ingenuo] )", PCT1, "WAPE do ingênuo na série.")]),
}


def m_tabela(nome: str, t: dict) -> str:
    tipos = ", ".join(f'{{"{c}", {TIPO_M[k]}}}' for c, k in t["cols"])
    linhas = ["let",
              f'    Fonte = Csv.Document(File.Contents(PastaDados & "{nome}.csv"),',
              '        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
              "    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),",
              f'    Tipos = Table.TransformColumnTypes(Cabecalho, {{{tipos}}}, "en-US")',
              "in", "    Tipos"]
    return "\n".join("\t\t\t\t" + l for l in linhas)


def tmdl_tabela(nome: str, t: dict) -> str:
    out = [f"table {nome}", f"\tlineageTag: {uid(nome)}", ""]
    for c, k in t["cols"]:
        tipo, fmt = TIPO_TMDL[k]
        out += [f"\tcolumn {c}", f"\t\tdataType: {tipo}"]
        fmt = t.get("fmt", {}).get(c, fmt)
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out += [f"\t\tlineageTag: {uid(nome, c)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}"]
        if c in t.get("sort", {}):
            out.append(f"\t\tsortByColumn: {t['sort'][c]}")
        if k == D:
            out += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
        out.append("")
    for nm, dax, fmt, desc in t["medidas"]:
        out.append(f"\t/// {desc}")
        q = nm if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nm) else f"'{nm}'"
        out.append(f"\tmeasure {q} = {dax}")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out += [f"\t\tlineageTag: {uid(nome, nm)}", ""]
    out += [f"\tpartition {nome} = m", "\t\tmode: import", "\t\tsource =", m_tabela(nome, t), "",
            "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(out)


def gerar_modelo() -> None:
    d = SM / "definition"
    escrever(SM / "definition.pbism", json.dumps({"version": "4.2", "settings": {}}, indent=2))
    escrever(SM / ".platform", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NOME},
        "config": {"version": "2.0", "logicalId": uid("sm")}}, indent=2))
    escrever(d / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n")
    escrever(d / "model.tmdl",
             "model Model\n\tculture: pt-BR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: pt-BR\n"
             "\tvalueFilterBehavior: independent\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
             'annotation PBI_QueryOrder = ["PastaDados",' + ",".join(f'"{n}"' for n in TABELAS) + "]\n\n"
             'annotation PBI_ProTooling = ["DevMode"]\n\n' + "\n".join(f"ref table {n}" for n in TABELAS) + "\n")
    caminho = (r"C:\caminho\para\thelook-bigquery-ml\powerbi\dados" if "--publicar" in sys.argv else str(DADOS)) + "\\"
    escrever(d / "expressions.tmdl",
             f'expression PastaDados = "{caminho}"\n\tlineageTag: {uid("PastaDados")}\n\n'
             "\tannotation PBI_NavigationStepName = Navegação\n\n\tannotation PBI_ResultType = Text\n")
    for nome, t in TABELAS.items():
        escrever(d / "tables" / f"{nome}.tmdl", tmdl_tabela(nome, t))


# ---------------------------------------------------------------- relatório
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


def arredondado(cor_):
    """Fundo liso com canto arredondado: o Power BI só arredonda com a borda ligada, então ela tem a cor do fundo."""
    return {"background": [{"properties": {"show": lit("true"), "color": cor(cor_), "transparency": lit("0D")}}],
            "border": [{"properties": {"show": lit("true"), "color": cor(cor_), "radius": lit(f"{RAIO}D")}}]}


def titulo(texto):
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{texto}'"), "fontSize": lit("14D"),
                                      "bold": lit("false"), "fontColor": cor(PRETO),
                                      "fontFamily": lit(f"'{TITULO}'")}}],
            "subTitle": [{"properties": {"show": lit("false")}}],
            **arredondado("#FFFFFF"),
            "padding": [{"properties": {"top": lit("12D"), "bottom": lit("12D"), "left": lit("16D"),
                                        "right": lit("16D")}}]}


SEM_CAIXA = {"title": [{"properties": {"show": lit("false")}}], "background": [{"properties": {"show": lit("false")}}],
             "border": [{"properties": {"show": lit("false")}}]}


def eixos(fonte_pt=11, mil=False):
    tx = {"fontSize": lit(f"{fonte_pt}D"), "labelColor": cor(CINZA_TXT), "fontFamily": lit(f"'{CORPO}'")}
    va = {**tx, "showAxisTitle": lit("false"), "gridlineColor": cor("#ECE9E6")}
    if mil:
        va["labelDisplayUnits"] = lit("1000D")
    return {"categoryAxis": [{"properties": {**tx, "showAxisTitle": lit("false")}}], "valueAxis": [{"properties": va}]}


def cor_medida(entidade, medida):
    return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": entidade}},
                                                     "Property": medida}}}}}


class Pagina:
    def __init__(self, pid, nome):
        self.pid, self.nome, self.visuais, self.z, self.z_fundo = pid, nome, [], 1000, 0
        self.interacoes = []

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
        return v["name"]

    def texto(self, nome, x, y, w, h, texto, pt=14, negrito=False, cor_=PRETO, fonte=CORPO, centro=False):
        """texto pode ter várias linhas (\n vira parágrafo)."""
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

    def barras(self, nome, x, y, w, h, cat, medida, titulo_, cor_fixa=PRETO, cor_med=None, ordem=None,
               tipo="clusteredBarChart"):
        """Gráfico de barras de uma medida só; cor_med = (entidade, medida de cor) pinta barra a barra."""
        fill = ({"properties": {"fill": cor_medida(*cor_med)},
                 "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}} if cor_med
                else {"properties": {"fill": cor(cor_fixa)}})
        ordem = ordem or medida
        self.add(nome, x, y, w, h, {"visualType": tipo, "query": {"queryState": {
            "Category": {"projections": [cat]}, "Y": {"projections": [medida]}},
            "sortDefinition": {"sort": [{"field": ordem["field"],
                                         "direction": "Ascending" if ordem is not medida else "Descending"}]}},
            "objects": {**eixos(), "dataPoint": [fill],
                        "labels": [{"properties": {"show": lit("true"), "fontSize": lit("11D"),
                                                   "color": cor(CINZA_TXT)}}]},
            "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True})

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

    def fio(self, nome, x, y, w):
        self.faixa(f"fio{nome}", x, y, w, 2, LINHA)

    def bloco(self, nome, x, y, w, h, cor_="#FFFFFF"):
        self.faixa(f"bl{nome}", x, y, w, h, cor_, atras=True, redondo=True)

    def numeros(self, x, y, w, h, itens):
        """Linha de números num cartão preto só: itens = [(entidade, medida, rótulo)]."""
        self.bloco("num", x, y, w, h, PRETO)
        n = len(itens)
        lw = (w - 32) / n
        for k, (ent, med, rot) in enumerate(itens):
            self.cartao(f"c{k}", round(x + 16 + k * lw), y + 8, round(lw), h - 16, ent, med, rot)

    def imagem(self, nome, x, y, w, h, arquivo):
        self.add(nome, x, y, w, h, {"visualType": "image", "objects": {"image": [{"properties": {"sourceFile": {
            "image": {"name": lit(f"'{arquivo}'"), "url": {"expr": {"ResourcePackageItem": {
                "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": arquivo}}},
                "scaling": lit("'Fit'")}}}}]}, "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def botao(self, nome, x, y, w, h, destino, texto="", cor_txt=PRETO, pt=14, negrito=False, alinhar=None):
        objs = {"icon": [{"properties": {"shapeType": lit("'blank'")}, "selector": {"id": "default"}}],
                "outline": [{"properties": {"show": lit("false")}}], "fill": [{"properties": {"show": lit("false")}}]}
        if texto:
            objs["text"] = [{"properties": {"show": lit("true")}},
                            {"properties": {"text": lit(f"'{texto}'"), "fontColor": cor(cor_txt), "fontSize": lit(f"{pt}D"),
                                            "bold": lit(str(negrito).lower()), "fontFamily": lit(f"'{CORPO}'"),
                                            **({"horizontalAlignment": lit(f"'{alinhar}'")} if alinhar else {})},
                             "selector": {"id": "default"}}]
        self.add(nome, x, y, w, h, {"visualType": "actionButton", "objects": objs, "visualContainerObjects": {
            **SEM_CAIXA, "visualLink": [{"properties": {"show": lit("true"), "type": lit("'PageNavigation'"),
                                                        "navigationSection": lit(f"'{destino}'")}}]},
            "drillFilterOtherVisuals": True}, {"howCreated": "InsertVisualButton"})

    def moldura(self, pergunta, resposta, proximo):
        self.faixa("topo", 0, 0, 1920, 96, PRETO, atras=True)
        self.imagem("logo_img", 32, 18, 60, 60, "logo-vasco-moda.png")
        self.texto("marca", 100, 14, 320, 44, "VASCO", 22, False, "#FFFFFF", fonte=TITULO)
        self.texto("marca2", 102, 52, 320, 30, "M   O   D   A", 10, False, "#BBBBBB")
        txt = lambda c, extra=None: {"properties": {"fontColor": cor(c), **(extra or {})}}
        self.add("nav", 760, 22, 1130, 52, {"visualType": "pageNavigator", "objects": {
            "text": [{"properties": {"fontFamily": lit(f"'{CORPO}'"), "fontSize": lit("12D"), "fontColor": cor(CINZA_CLARO)},
                      "selector": {"id": "default"}},
                     {**txt("#FFFFFF"), "selector": {"id": "hover"}},
                     {**txt("#FFFFFF", {"bold": lit("true")}), "selector": {"id": "selected"}}],
            "fill": [{"properties": {"show": lit("false")}}], "outline": [{"properties": {"show": lit("false")}}],
            "accentBar": [{"properties": {"show": lit("true"), "position": lit("'Bottom'"), "color": cor(VERMELHO),
                                          "width": lit("2D")}, "selector": {"id": "selected"}}]},
            "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})
        self.botao("logo", 0, 0, 420, 92, "p0inicio")
        self.botao("prox", 1548, 1032, 340, 40, proximo[0], proximo[1], PRETO, pt=12, alinhar="right")
        self.texto("rod", 32, 1040, 1500, 32,
                   "Empresa fictícia. Dados sintéticos do thelook_ecommerce (Google, BigQuery), foto de 01/12/2026. "
                   "SQL e modelos no BigQuery ML.", 11, False, CINZA_TXT)
        self.texto("per", 32, 110, 1856, 50, pergunta, 22, False, fonte=TITULO)
        self.texto("res", 32, 156, 1856, 36, resposta, 13, False, CINZA_TXT)

    def sem_filtro(self, origem, alvos):
        self.interacoes += [{"source": origem, "target": a, "type": "NoFilter"} for a in alvos]

    def gravar(self):
        pasta = RP / "definition" / "pages" / self.pid
        pg = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
              "name": self.pid, "displayName": self.nome, "displayOption": "FitToPage", "height": 1080, "width": 1920}
        if self.interacoes:
            pg["visualInteractions"] = self.interacoes
        escrever(pasta / "page.json", json.dumps(pg, indent=2, ensure_ascii=False))
        for v in self.visuais:
            escrever(pasta / "visuals" / v["name"] / "visual.json", json.dumps(v, indent=2, ensure_ascii=False))


PAGINAS = [("p0inicio", "Início"), ("p1clientes", "Clientes"), ("p2recompra", "Recompra"),
           ("p3demanda", "Demanda"), ("p4metodo", "Método e limites")]


def _nova(i, pergunta, resposta):
    pid, nome = PAGINAS[i]
    p = Pagina(pid, nome)
    if i + 1 < len(PAGINAS):
        prox = (PAGINAS[i + 1][0], f"Próximo: {PAGINAS[i + 1][1]} »")
    else:
        prox = (PAGINAS[0][0], "Voltar ao início »")
    p.moldura(pergunta, resposta, prox)
    return p


def pagina_inicio(d):
    base = d["base"][0]
    st = {s["status"]: s["pct"] / 100 for s in d["status"]}
    perf = {s["segmento"]: s for s in d["rfm_perfil"]}
    p = _nova(0, "Quem compra, quem volta e quanto a loja vai vender?",
              f"Loja de roupas com dados sintéticos do Google, de {pd.Timestamp(base['primeiro_dia']):%d/%m/%Y} a "
              f"{pd.Timestamp(base['ultimo_dia']):%d/%m/%Y}. Tudo calculado com SQL e BigQuery ML.")
    p.numeros(32, 208, 1856, 150, [("resumo", "Clientes com pedido", "Clientes com pedido"),
                                   ("resumo", "Total de pedidos", "Pedidos"),
                                   ("resumo", "Receita líquida (mi)", "Receita líquida em US$ (sem cancelados e devolvidos)"),
                                   ("resumo", "Itens devolvidos %",
                                    f"Itens devolvidos ({f_pct(st['Cancelled'])} cancelados)")])
    p.add("rec", 32, 382, 1220, 638, {"visualType": "lineChart", "query": {"queryState": {
        "Category": {"projections": [C("receita_mensal", "mes", "Mês", True)]},
        "Y": {"projections": [M("receita_mensal", "Receita do mês", "Receita líquida")]}},
        "sortDefinition": {"sort": [{"field": C("receita_mensal", "mes")["field"], "direction": "Ascending"}]}},
        "objects": {**eixos(mil=True), "dataPoint": [{"properties": {"fill": cor(PRETO)}}],
                    "lineStyles": [{"properties": {"lineChartType": lit("'linear'"), "strokeWidth": lit("3D")}}],
                    "labels": [{"properties": {"show": lit("false")}}]},
        "visualContainerObjects": titulo("Receita líquida por mês (US$): a loja cresce todo ano; o último mês completo "
                                         "é novembro de 2026"), "drillFilterOtherVisuals": True})
    # por onde começar
    p.bloco("nav", 1276, 382, 612, 300)
    p.texto("tnav", 1300, 392, 560, 40, "Por onde começar", 18, False, fonte=TITULO)
    itens = ["1. Clientes: quem sustenta a receita", "2. Recompra: quem volta em 90 dias",
             "3. Demanda: as próximas 13 semanas", "4. Método e limites"]
    for k, t in enumerate(itens):
        y = 440 + k * 58
        p.botao(f"b{k}", 1300, y, 564, 44, PAGINAS[k + 1][0], f"{t}  »", PRETO, 14, alinhar="left")
        if k < len(itens) - 1:
            p.fio(f"n{k}", 1308, y + 50, 556)
    # em uma linha
    p.texto("tlin", 1292, 700, 560, 40, "Em uma linha", 18, False, fonte=TITULO)
    frases = [("segmentos", "% da receita dos fiéis",
               f"da receita vem dos fiéis, {f_pct(perf['Fiéis de alto valor']['clientes'] / d['rfm_base'][0]['clientes'], 0)} dos clientes"),
              ("resumo", "Lift 1º decil", "mais recompra nos 10% que o modelo aponta"),
              ("resumo", "WAPE ARIMA total", "de erro semanal na previsão do total (WAPE)")]
    for k, (ent, med, txt) in enumerate(frases):
        y = 748 + k * 92
        p.bloco(f"f{k}", 1276, y, 612, 80)
        p.cartao(f"fv{k}", 1292, y + 6, 160, 68, ent, med, "", cor_valor=PRETO, pt=24, com_rotulo=False)
        p.texto(f"ft{k}", 1460, y + 22, 420, 40, txt, 13, False, CINZA_TXT)
    return p


def pagina_clientes(d):
    perf = {s["segmento"]: s for s in d["rfm_perfil"]}
    total = d["rfm_base"][0]["clientes"]
    f = perf["Fiéis de alto valor"]
    p = _nova(1, "Quem são os clientes que sustentam a receita?",
              f"{f_pct(f['clientes'] / total, 0)} dos clientes (fiéis de alto valor) geram "
              f"{f_pct(f['participacao_receita'])} da receita; os clientes em risco são os mais baratos de reativar.")
    curto = {"Fiéis de alto valor": "Fiéis", "Recentes de 1 compra": "Recentes", "Em risco": "Em risco",
             "Perdidos": "Perdidos"}
    p.numeros(32, 208, 1856, 150, [("segmentos", f"Clientes {curto[s]}",
                                     f"{s}: {f_pct(perf[s]['participacao_receita'])} da receita") for s in SEGMENTOS])
    seg = C("segmentos", "segmento", "Segmento", True)
    m_cli, m_rec = M("segmentos", "% dos clientes", "% dos clientes"), M("segmentos", "% da receita", "% da receita")
    p.barras("pcl", 32, 382, 438, 330, seg, m_cli, "% dos clientes em cada segmento", cor_fixa=CINZA_MED,
             ordem=seg)
    p.barras("prc", 494, 382, 438, 330, seg, m_rec, "% da receita: os fiéis carregam a loja",
             cor_med=("segmentos", "Cor da receita"), ordem=seg)
    p.add("k", 32, 736, 900, 284, {"visualType": "lineChart", "query": {"queryState": {
        "Category": {"projections": [C("selecao_k", "k", "Número de grupos (k)", True)]},
        "Y": {"projections": [M("selecao_k", "Davies-Bouldin", "Davies-Bouldin")]}},
        "sortDefinition": {"sort": [{"field": C("selecao_k", "k")["field"], "direction": "Ascending"}]}},
        "objects": {**eixos(), "categoryAxis": [{"properties": {"axisType": lit("'Categorical'"), "fontSize": lit("11D"),
                                                                "labelColor": cor(CINZA_TXT), "showAxisTitle": lit("true"),
                                                                "fontFamily": lit(f"'{CORPO}'")}}],
                    "dataPoint": [{"properties": {"fill": cor(PRETO)}}],
                    "lineStyles": [{"properties": {"lineChartType": lit("'linear'"), "showMarker": lit("true"),
                                                   "markerSize": lit("6D")}}],
                    "labels": [{"properties": {"show": lit("true"), "fontSize": lit("11D"), "color": cor(CINZA_TXT)}}]},
        "visualContainerObjects": titulo("Por que 4 grupos? Índice Davies-Bouldin por k (menor é melhor); "
                                         "4 e 5 quase empatam, 4 lê melhor"), "drillFilterOtherVisuals": True})
    S = "segmentos"
    cols = [C(S, "segmento", "Segmento"), C(S, "clientes", "Clientes"), C(S, "recencia_media", "Recência (dias)"),
            C(S, "frequencia_media", "Pedidos"), C(S, "monetario_medio", "Gasto médio (US$)"),
            C(S, "acao", "Ação sugerida")]
    larg = [1.3, 0.8, 1.0, 0.7, 1.1, 2.1]
    util = 932 - 50
    p.add("tab", 956, 382, 932, 638, {"visualType": "tableEx", "query": {"queryState": {"Values": {"projections": cols}},
        "sortDefinition": {"sort": [{"field": C(S, "segmento")["field"], "direction": "Ascending"}]}},
        "objects": {"total": [{"properties": {"totals": lit("false")}}],
                    "columnHeaders": [{"properties": {"fontSize": lit("13D"), "autoSizeColumnWidth": lit("false"),
                                                      "wordWrap": lit("true")}}],
                    "values": [{"properties": {"fontSize": lit("13D"), "wordWrap": lit("true")}}],
                    "grid": [{"properties": {"rowPadding": lit("18D")}}],
                    "columnWidth": [{"properties": {"value": lit(f"{util * lw / sum(larg):.0f}D")},
                                     "selector": {"metadata": c["queryRef"]}} for c, lw in zip(cols, larg)]},
        "visualContainerObjects": titulo("Perfil de cada segmento e ação sugerida (médias por cliente; recência em "
                                         "dias até 01/12/2026)"), "drillFilterOtherVisuals": True})
    return p


def pagina_recompra(d):
    met = {m["modelo"]: m for m in d["recompra_metricas"]}
    lift = {x["decil"]: x for x in d["recompra_lift"]}
    teste = next(r for r in d["recompra_base"] if r["conjunto"] == "teste")
    p = _nova(2, "Quem vai comprar de novo nos próximos 90 dias?",
              f"O modelo não acerta cliente a cliente (AUC {f_dec(met['boosted_tree']['roc_auc'], 3)}), "
              f"mas ordena bem: os 30% de cima concentram {f_pct(lift[3]['captura_acumulada'])} das recompras.")
    p.numeros(32, 208, 1856, 150, [
        ("resumo", "AUC árvores", f"AUC das árvores (logística: {f_dec(met['regressao_logistica']['roc_auc'], 3)})"),
        ("resumo", "Lift 1º decil", "Recompra dos 10% de cima vs média"),
        ("resumo", "Captura 30% de cima", "Das recompras estão nos 30% de cima"),
        ("resumo", "Clientes acima de 15%", "Clientes hoje com chance acima de 15%")])
    dec = C("lift", "decil_txt", "Decil (1º = mais provável)", True)
    m_l, m_c = M("lift", "Lift do decil", "Lift"), M("lift", "Recompras capturadas", "Recompras capturadas")
    p.barras("lift", 32, 382, 1220, 330, dec, m_l, "Lift por decil: quantas vezes a recompra do decil supera a média "
             "(em vermelho, os 3 decis que recebem a campanha)", cor_med=("lift", "Cor do decil"), ordem=dec,
             tipo="clusteredColumnChart")
    p.add("cap", 32, 736, 1220, 284, {"visualType": "lineChart", "query": {"queryState": {
        "Category": {"projections": [dec]}, "Y": {"projections": [m_c]}},
        "sortDefinition": {"sort": [{"field": dec["field"], "direction": "Ascending"}]}},
        "objects": {**eixos(), "dataPoint": [{"properties": {"fill": cor(PRETO)}}],
                    "lineStyles": [{"properties": {"lineChartType": lit("'linear'"), "showMarker": lit("true"),
                                                   "strokeWidth": lit("2D")}}],
                    "labels": [{"properties": {"show": lit("true"), "fontSize": lit("11D"), "color": cor(PRETO)}}]},
        "visualContainerObjects": titulo("Recompras capturadas, acumulado do 1º ao 10º decil"),
        "drillFilterOtherVisuals": True})
    var = C("importancia", "variavel", "Variável", True)
    p.add("imp", 1276, 382, 612, 330, {"visualType": "clusteredBarChart", "query": {"queryState": {
        "Category": {"projections": [var]}, "Y": {"projections": [M("importancia", "Ganho de informação", "Ganho")]}},
        "sortDefinition": {"sort": [{"field": M("importancia", "Ganho de informação")["field"], "direction": "Descending"}]}},
        "objects": {**eixos(), "dataPoint": [{"properties": {"fill": cor(PRETO)}}],
                    "valueAxis": [{"properties": {"show": lit("false")}}],
                    "labels": [{"properties": {"show": lit("true"), "fontSize": lit("11D"), "color": cor(CINZA_TXT)}}]},
        "visualContainerObjects": titulo("O que mais pesa no modelo (ganho nas árvores, top 5)"),
        "drillFilterOtherVisuals": True})
    p.bloco("ler", 1276, 736, 612, 284)
    p.texto("tler", 1300, 746, 560, 40, "Como ler", 16, False, fonte=TITULO)
    p.texto("ler", 1300, 790, 572, 220,
            "Cada cliente recebe uma probabilidade de comprar de novo em 90 dias. Ordenados do mais provável ao menos "
            f"provável e cortados em 10 grupos iguais, o 1º decil recompra {f_dec(lift[1]['lift'])}× mais que a média "
            f"({f_pct(teste['taxa'])}).\n\nUso prático: mandar a campanha de recompra só para os 3 primeiros decis.",
            12.5, False, CINZA_TXT)
    return p


def pagina_demanda(d):
    tot = next(e for e in d["previsao_erro"] if e["categoria"] == "TOTAL")
    res = d["previsao_resumo"]
    p = _nova(3, "Quanto a loja vai vender nas próximas 13 semanas?",
              f"O ARIMA_PLUS erra {f_pct(tot['wape_arima'])} no total contra {f_pct(tot['wape_ingenuo'])} do modelo "
              f"ingênuo e ganha em {res['arima_vence']} de {res['series']} séries: serve de ponto de partida.")
    p.numeros(32, 208, 1340, 150, [("resumo", "WAPE ARIMA total", "Erro do ARIMA_PLUS no total (WAPE)"),
                                   ("resumo", "WAPE ingênuo total", "Erro do ingênuo (média de 4 semanas)"),
                                   ("resumo", "Séries que o ARIMA ganha", "Séries em que o ARIMA_PLUS ganha")])
    cat = C("previsao", "categoria", None, True)
    filtro_total = {"Version": 2, "From": [{"Name": "p", "Entity": "previsao", "Type": 0}],
                    "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}},
                                                                               "Property": "categoria"}}],
                                                    "Values": [[{"Literal": {"Value": f"'{TOTAL}'"}}]]}}}]}
    fil = p.add("cat", 1396, 208, 492, 150, {"visualType": "slicer", "query": {"queryState": {"Values": {
        "projections": [cat]}}},
        "objects": {"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                    "selection": [{"properties": {"singleSelect": lit("true"), "strictSingleSelect": lit("true")}}],
                    "header": [{"properties": {"show": lit("false")}}],
                    "items": [{"properties": {"fontSize": lit("13D"), "fontFamily": lit(f"'{CORPO}'")}}],
                    "general": [{"properties": {"filter": {"filter": filtro_total}}}]},
        "visualContainerObjects": titulo("Categoria"), "drillFilterOtherVisuals": True})
    sem = C("previsao", "semana", "Semana", True)
    ms = [M("previsao", "Real", "Real"), M("previsao", "Prevista", "Prevista"),
          M("previsao", "Limite inferior", "Limite inferior (90%)"), M("previsao", "Limite superior", "Limite superior (90%)")]
    cores = [PRETO, VERMELHO, VERMELHO_CLARO, VERMELHO_CLARO]
    graf = p.add("prev", 32, 382, 1220, 638, {"visualType": "lineChart", "query": {"queryState": {
        "Category": {"projections": [sem]}, "Y": {"projections": ms}},
        "sortDefinition": {"sort": [{"field": sem["field"], "direction": "Ascending"}]}},
        "objects": {**eixos(mil=True),
                    "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "fontSize": lit("11D")}}],
                    "lineStyles": [{"properties": {"lineChartType": lit("'linear'"), "strokeWidth": lit("2D")}}],
                    "labels": [{"properties": {"show": lit("false")}}],
                    "dataPoint": [{"properties": {"fill": cor(c)}, "selector": {"metadata": m["queryRef"]}}
                                  for m, c in zip(ms, cores)]},
        "visualContainerObjects": titulo("Receita semanal: real e prevista (US$), desde 2025. Previsão do modelo final "
                                         "com faixa de 90%"), "drillFilterOtherVisuals": True})
    E = "erro_series"
    cols = [C(E, "serie", "Série"), M(E, "ARIMA", "ARIMA"), M(E, "Ingênuo", "Ingênuo"), C(E, "melhor", "Melhor")]
    larg = [2.2, 0.9, 0.9, 0.9]
    util = 612 - 50
    tab = p.add("err", 1276, 382, 612, 638, {"visualType": "tableEx", "query": {"queryState": {"Values": {
        "projections": cols}}, "sortDefinition": {"sort": [{"field": C(E, "serie")["field"], "direction": "Ascending"}]}},
        "objects": {"total": [{"properties": {"totals": lit("false")}}],
                    "columnHeaders": [{"properties": {"fontSize": lit("13D"), "autoSizeColumnWidth": lit("false")}}],
                    "values": [{"properties": {"fontSize": lit("13D")}}],
                    "grid": [{"properties": {"rowPadding": lit("12D")}}],
                    "columnWidth": [{"properties": {"value": lit(f"{util * lw / sum(larg):.0f}D")},
                                     "selector": {"metadata": c["queryRef"]}} for c, lw in zip(cols, larg)]},
        "visualContainerObjects": titulo("Erro por série nas 13 semanas de teste (WAPE: erro absoluto somado ÷ "
                                         "receita somada)"), "drillFilterOtherVisuals": True})
    p.sem_filtro(fil, [tab])
    return p


def pagina_metodo(d):
    p = _nova(4, "Como o projeto foi feito e o que ele não permite dizer",
              "Seis arquivos SQL rodam no BigQuery; um script refaz tudo do zero e um teste confere cada número do README.")
    p.bloco("pas", 32, 208, 920, 812)
    p.texto("tpas", 56, 218, 860, 40, "Do dado bruto ao painel", 18, False, fonte=TITULO)
    passos = [("01", "Foto da base", "Copia o thelook_ecommerce com corte em 01/12/2026: a base pública muda todo dia."),
              ("02", "Exploração", "Receita mensal, status dos itens, margem e devolução por categoria."),
              ("03", "Segmentos RFM", "Recência, frequência e valor; k-means com sementes fixas (resultado repetível)."),
              ("04", "Base de recompra", "Um corte por trimestre; só o passado entra nas variáveis."),
              ("05", "Modelos de recompra", "Regressão logística x árvores com boosting; teste sempre depois do treino."),
              ("06", "Previsão semanal", "ARIMA_PLUS por categoria; 13 semanas fora da amostra contra um modelo ingênuo.")]
    for i, (n, t, desc) in enumerate(passos):
        y = 272 + i * 122
        p.texto(f"n{i}", 56, y + 8, 90, 60, n, 26, False, fonte=TITULO)
        p.texto(f"t{i}", 150, y, 780, 36, t, 16, False, fonte=TITULO)
        p.texto(f"d{i}", 150, y + 38, 780, 60, desc, 13, False, CINZA_TXT)
        if i < len(passos) - 1:
            p.fio(f"p{i}", 56, y + 106, 872)
    p.bloco("lim", 976, 208, 912, 380)
    p.texto("tlim", 1000, 218, 860, 40, "Limites", 18, False, fonte=TITULO)
    limites = ["Dados sintéticos: mostram o método, não clientes reais.",
               "A base não guarda a data do cancelamento; pedido cancelado depois do corte some do histórico.",
               "Semanas recentes ainda não tiveram tempo de ter devoluções: receita um pouco otimista.",
               "Recompra é rara (4% a 6%): o modelo serve para ordenar clientes, não para cravar quem volta.",
               "O ARIMA_PLUS ganha pouco do modelo ingênuo; não usar sozinho para comprar estoque."]
    p.texto("lim", 1000, 266, 864, 310, "\n".join(f"•  {li}" for li in limites), 15, False, PRETO)
    p.bloco("fer", 976, 608, 912, 196)
    p.texto("tfer", 1000, 618, 860, 40, "Ferramentas", 18, False, fonte=TITULO)
    p.texto("fer", 1000, 664, 864, 130,
            "BigQuery (SQL): foto da base, exploração e bases dos modelos.\n"
            "BigQuery ML: k-means, regressão logística, árvores com boosting e ARIMA_PLUS.\n"
            "Python: dispara os SQL, exporta os resultados e testa o README.\n"
            "Power BI: este painel (há uma versão igual no Tableau Public).", 14, False, PRETO)
    p.bloco("rep", 976, 824, 912, 196)
    p.texto("trep", 1000, 834, 860, 40, "Como reproduzir", 18, False, fonte=TITULO)
    p.texto("rep", 1000, 880, 470, 130, "pip install -r requirements.txt\n$env:BQ_PROJECT=\"<seu-projeto>\"\n"
            "python scripts/rodar_tudo.py\npython powerbi/gerar_pbip.py", 13.5, False, PRETO)
    p.texto("rep2", 1490, 880, 380, 130,
            "Código no GitHub: pasta varejo/thelook-bigquery-ml do portfolio-ds. No Power BI, aponte o parâmetro "
            "PastaDados para a pasta powerbi/dados.", 12, False, CINZA_TXT)
    return p


TEMA = "tema-vasco.json"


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
                {"name": "logo-vasco-moda.png", "path": "logo-vasco-moda.png", "type": "Image"},
                {"name": TEMA, "path": TEMA, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True,
                     "useDefaultAggregateDisplayName": True}, "linguisticSchemaSyncVersion": 2}


def gerar_relatorio(d) -> None:
    r = RP / "definition"
    escrever(PBI / f"{NOME}.pbip", json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{NOME}.Report"}}],
                                               "settings": {"enableAutoRecovery": True}}, indent=2))
    escrever(RP / "definition.pbir", json.dumps({"version": "4.0", "datasetReference": {
        "byPath": {"path": f"../{NOME}.SemanticModel"}}}, indent=2))
    escrever(RP / ".platform", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NOME}, "config": {"version": "2.0", "logicalId": uid("rp")}}, indent=2))
    escrever(r / "version.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"}, indent=2))
    escrever(r / "report.json", json.dumps(report_json(), indent=2, ensure_ascii=False))
    ps = [pagina_inicio(d), pagina_clientes(d), pagina_recompra(d), pagina_demanda(d), pagina_metodo(d)]
    escrever(r / "pages" / "pages.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.pid for p in ps], "activePageName": ps[0].pid}, indent=2))
    for p in ps:
        p.gravar()
    rr = RP / "StaticResources" / "RegisteredResources"
    rr.mkdir(parents=True, exist_ok=True)
    shutil.copy(LOGO, rr / "logo-vasco-moda.png")
    shutil.copy(TEMA_ARQ, rr / TEMA)
    bt = RP / "StaticResources" / "SharedResources" / "BaseThemes"
    bt.mkdir(parents=True, exist_ok=True)
    shutil.copy(BASE_TEMA, bt / "Fluent2-CY26SU10.json")


def main():
    for pasta in (SM, RP):
        if pasta.exists():
            shutil.rmtree(pasta)
    d = preparar_dados()
    gerar_modelo()
    gerar_relatorio(d)
    print("PBIP gerado em", PBI)


if __name__ == "__main__":
    main()
