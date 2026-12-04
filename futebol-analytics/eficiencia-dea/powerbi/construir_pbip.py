"""Monta do zero o projeto Power BI (PBIP) do painel de eficiência: modelo (TMDL) e relatório (PBIR).

Rodar com o Power BI FECHADO:  py construir_pbip.py --local   (sem --local, grava um caminho genérico)
Lê os CSVs de dados/ (gerados por ../09_powerbi_dados.py). Regrava tudo a cada execução.
Depois, abrir eficiencia-dea.pbip no Power BI Desktop e clicar em Atualizar para carregar os dados.
"""
import json
import shutil
import sys
import uuid
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NOME = "eficiencia-dea"
MOD = AQUI / f"{NOME}.SemanticModel"
REP = AQUI / f"{NOME}.Report"
MARCA = AQUI.parents[2] / "auxiliar" / "marca-vasco" / "saida" / "scout"
BASE_TEMA = AQUI.parents[2] / "varejo" / "pricing-olist" / "powerbi" / "pbip" / "pricing-olist.Report" / "StaticResources" / "SharedResources"
# Caminho genérico no arquivo publicado; use --local para gravar o caminho desta máquina.
PASTA_DADOS = (str(AQUI / "dados") + "\\" if "--local" in sys.argv
               else "C:\\caminho\\para\\eficiencia-dea-brasileirao\\powerbi\\dados\\")
BANNER, TEMA = "banner-vasco-scout.png", "VascoScout.json"
SCHEMA_V = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
SCHEMA_P = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
PRETO, VERM, CINZA, CLARO, SEC = "#111111", "#D62828", "#6C757D", "#BDBDBD", "#495057"


def tag(semente):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{NOME}/{semente}"))


def gravar(p, conteudo):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(conteudo, str):
        conteudo = json.dumps(conteudo, ensure_ascii=False, indent=2)
    p.write_text(conteudo, encoding="utf-8")


# ---------------------------------------------------------------- modelo
TABELAS = {
    "jogadores": {
        "arquivo": "jogadores.csv",
        "colunas": [("id", "int64"), ("jogador", "string"), ("nome", "string"), ("time", "string"),
                    ("serie", "string"), ("posicao", "string"), ("ordem_posicao", "int64"), ("grupo", "string"),
                    ("nota", "double"), ("nota_sem_pesos", "double"), ("nota_leve", "double"), ("cruzada", "double"),
                    ("posicao_no_grupo", "int64"), ("tamanho_grupo", "int64"), ("eficiente", "boolean"),
                    ("eficiente_sem_pesos", "boolean"), ("barato", "boolean"), ("valor_pct_mediana", "double"),
                    ("alem_da_fronteira", "double"), ("eixo_fronteira", "double"), ("criterio_decisivo", "string"),
                    ("situacao", "string")],
        "formatos": {"nota": "0.00", "nota_sem_pesos": "0.00", "nota_leve": "0.00", "cruzada": "0.00",
                     "alem_da_fronteira": "0.00", "eixo_fronteira": "0.00", "valor_pct_mediana": '0"%"'},
        "ordenar": {"posicao": "ordem_posicao"},
        "ocultas": ["id", "ordem_posicao", "eixo_fronteira"],
        "medidas": [
            ("Jogadores", "COUNTROWS ( jogadores )", "#,0", "Jogadores avaliados (metade com mais minutos)."),
            ("Eficientes", "CALCULATE ( COUNTROWS ( jogadores ), jogadores[eficiente] = TRUE () )", "#,0",
             "Jogadores com nota 1 no modelo principal (CCR com pesos do AHP)."),
            ("% eficientes", "DIVIDE ( [Eficientes], [Jogadores] )", "0.0%",
             "Parte dos jogadores que é eficiente no modelo principal."),
            ("% eficientes sem pesos",
             "DIVIDE ( CALCULATE ( COUNTROWS ( jogadores ), jogadores[eficiente_sem_pesos] = TRUE () ), [Jogadores] )",
             "0.0%", "Parte que seria eficiente no CCR sem restrição de pesos, como no artigo de 2018."),
            ("Eficientes baratos", "CALCULATE ( COUNTROWS ( jogadores ), jogadores[barato] = TRUE () )", "#,0",
             "Eficientes com valor de mercado abaixo da mediana do grupo. Quem não tem valor na fonte fica fora."),
            ("Nota do jogador", "AVERAGE ( jogadores[nota] )", "0.00", "Nota no modelo principal (1 = eficiente)."),
            ("Além da fronteira", "AVERAGE ( jogadores[alem_da_fronteira] )", "0.00",
             "Supereficiência com os mesmos pesos: 1,60 é ir 60% além da fronteira formada pelo resto do grupo."),
            ("Posição no grupo",
             'IF ( HASONEVALUE ( jogadores[id] ), SELECTEDVALUE ( jogadores[posicao_no_grupo] ) & "º de " & SELECTEDVALUE ( jogadores[tamanho_grupo] ), BLANK () )',
             None, "Posição do jogador no ranking do grupo, pela nota."),
            ("Valor em relação à mediana",
             'IF ( HASONEVALUE ( jogadores[id] ), IF ( ISBLANK ( SELECTEDVALUE ( jogadores[valor_pct_mediana] ) ), "Sem valor na fonte", FORMAT ( SELECTEDVALUE ( jogadores[valor_pct_mediana] ), "0" ) & "% da mediana" ), BLANK () )',
             None, "Valor de mercado do jogador como percentual da mediana do grupo."),
            ("Situação", 'IF ( HASONEVALUE ( jogadores[id] ), SELECTEDVALUE ( jogadores[situacao] ), "Escolha um jogador" )',
             None, "Eficiente e barato, eficiente ou não eficiente."),
            ("Cor da situação",
             'SWITCH ( SELECTEDVALUE ( jogadores[situacao] ), "Eficiente e barato", "#D62828", "Eficiente", "#111111", "#BDBDBD" )',
             None, "Vermelho para eficiente e barato, preto para eficiente e cinza claro para o resto.", "Formatação"),
        ],
    },
    "categorias": {
        "arquivo": "categorias.csv",
        "colunas": [("id", "int64"), ("categoria", "string"), ("ordem", "int64"), ("peso", "double"),
                    ("percentil", "int64")],
        "formatos": {"peso": "0%"},
        "ordenar": {"categoria": "ordem"},
        "ocultas": ["id", "ordem"],
        "medidas": [
            ("Posição relativa", "AVERAGE ( categorias[percentil] )", "0",
             "Posição do jogador no grupo, de 0 a 100, por 90 minutos (média dos itens da categoria)."),
            ("Peso da categoria", "AVERAGE ( categorias[peso] )", "0%", "Fatia da nota dada à categoria pelo AHP."),
        ],
    },
    "clubes": {
        "arquivo": "clubes.csv",
        "colunas": [("clube", "string"), ("serie", "string"), ("colocacao", "int64"), ("pontos_por_jogo", "double"),
                    ("nota_media", "double"), ("avaliados", "int64"), ("eficientes", "int64"),
                    ("pct_eficientes", "double"), ("receita_2025_mi", "double"), ("eficiencia_clube", "double"),
                    ("eficiencia_sem_receita", "double"), ("eficiencia_modelo_artigo", "double"), ("acima_esperado", "double")],
        "formatos": {"pontos_por_jogo": "0.00", "nota_media": "0.00", "pct_eficientes": "0%",
                     "receita_2025_mi": "#,0", "eficiencia_clube": "0.00", "eficiencia_sem_receita": "0.00", "eficiencia_modelo_artigo": "0.00", "acima_esperado": "+0.00;-0.00"},
        "ordenar": {},
        "ocultas": [],
        "medidas": [
            ("Nota média do clube", "AVERAGE ( clubes[nota_media] )", "0.00",
             "Média das notas dos jogadores avaliados do clube."),
            ("Pontos por jogo", "AVERAGE ( clubes[pontos_por_jogo] )", "0.00",
             "Pontos por jogo na tabela final da liga."),
            ("Correlação nota x pontos",
             "VAR t = ADDCOLUMNS ( VALUES ( clubes[clube] ), \"x\", [Nota média do clube], \"y\", [Pontos por jogo] ) "
             "VAR mx = AVERAGEX ( t, [x] ) VAR my = AVERAGEX ( t, [y] ) "
             "RETURN DIVIDE ( SUMX ( t, ( [x] - mx ) * ( [y] - my ) ), SQRT ( SUMX ( t, ( [x] - mx ) ^ 2 ) * SUMX ( t, ( [y] - my ) ^ 2 ) ) )",
             "0.00", "Correlação de Pearson entre nota média e pontos por jogo dos clubes filtrados."),
            ("Eficiência do clube", "AVERAGE ( clubes[eficiencia_clube] )", "0.00",
             "Nota DEA do clube (artigo de 2016 ajustado): valor do elenco e receita 2025 em log contra pontos, gols "
             "pró e gols sofridos invertidos por jogo, com pesos 50/25/25. Uma fronteira por série."),
            ("Clubes na fronteira", "COUNTROWS ( FILTER ( clubes, clubes[eficiencia_clube] >= 0.9999 ) )", "0",
             "Clubes com eficiência 1 no modelo com receita."),
            ("Clubes com receita", "COUNTROWS ( FILTER ( clubes, NOT ISBLANK ( clubes[eficiencia_clube] ) ) )", "0",
             "Clubes com receita 2025 encontrada (entram no modelo)."),
            ("Cor da série", 'IF ( SELECTEDVALUE ( clubes[serie] ) = "Série A", "#111111", "#D62828" )', None,
             "Preto para a Série A, vermelho para a Série B.", "Formatação"),
        ],
    },
}
M_TIPO = {"int64": "Int64.Type", "double": "type number", "string": "type text", "boolean": "type logical"}


def m_tabela(nome, t):
    conv = []
    for c, tipo in t["colunas"]:
        if tipo in ("int64", "double"):
            conv.append(f'{{"{c}", each if _ = "" then null else Number.From(_, "en-US"), {M_TIPO[tipo]}}}')
        elif tipo == "boolean":
            conv.append(f'{{"{c}", each Text.Lower(_) = "true", type logical}}')
        else:
            conv.append(f'{{"{c}", each if _ = "" then null else _, type text}}')
    linhas = [
        "let",
        f'    Fonte = Csv.Document(File.Contents(PastaDados & "{t["arquivo"]}"),',
        "        [Delimiter = \",\", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),",
        "    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),",
        "    Tipos = Table.TransformColumns(Cabecalho, {",
        ",\n".join("        " + x for x in conv),
        "    })",
        "in",
        "    Tipos",
    ]
    return "\n".join(linhas).split("\n")


def tmdl_tabela(nome, t):
    s = [f"table {nome}", f"\tlineageTag: {tag(nome)}", ""]
    for med in t["medidas"]:
        mnome, expr, fmt, desc = med[:4]
        pasta = med[4] if len(med) > 4 else None
        s.append(f"\t/// {desc}")
        s.append(f"\tmeasure '{mnome}' = {expr}")
        if fmt:
            s.append(f"\t\tformatString: {fmt}")
        if pasta:
            s.append(f"\t\tdisplayFolder: {pasta}")
        s.append(f"\t\tlineageTag: {tag(nome + '/m/' + mnome)}")
        s.append("")
    for c, tipo in t["colunas"]:
        s.append(f"\tcolumn {c}")
        s.append(f"\t\tdataType: {tipo}")
        if c in t["formatos"]:
            s.append(f"\t\tformatString: {t['formatos'][c]}")
        if c in t["ocultas"]:
            s.append("\t\tisHidden")
        s.append(f"\t\tlineageTag: {tag(nome + '/c/' + c)}")
        s.append("\t\tsummarizeBy: none")
        s.append(f"\t\tsourceColumn: {c}")
        if c in t["ordenar"]:
            s.append(f"\t\tsortByColumn: {t['ordenar'][c]}")
        s.append("")
        s.append("\t\tannotation SummarizationSetBy = User")
        s.append("")
    s.append(f"\tpartition {nome} = m")
    s.append("\t\tmode: import")
    s.append("\t\tsource =")
    s += ["\t\t\t\t" + linha for linha in m_tabela(nome, t)]
    s.append("")
    s.append("\tannotation PBI_ResultType = Table")
    s.append("")
    return "\n".join(s)


def construir_modelo():
    if MOD.exists():
        shutil.rmtree(MOD)
    d = MOD / "definition"
    gravar(MOD / "definition.pbism", {"version": "4.2", "settings": {}})
    gravar(MOD / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NOME},
        "config": {"version": "2.0", "logicalId": tag("modelo")}})
    gravar(d / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n\n")
    ordem = ["PastaDados"] + list(TABELAS)
    gravar(d / "model.tmdl", "\n".join([
        "model Model", "\tculture: pt-BR", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: pt-BR", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
        "annotation __PBI_TimeIntelligenceEnabled = 0", "",
        f"annotation PBI_QueryOrder = {json.dumps(ordem)}", "",
        'annotation PBI_ProTooling = ["DevMode"]', "",
        *[f"ref table {t}" for t in TABELAS], ""]))
    gravar(d / "expressions.tmdl", "\n".join([
        f'expression PastaDados = "{PASTA_DADOS}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        f"\tlineageTag: {tag('PastaDados')}", "", "\tannotation PBI_ResultType = Text", ""]))
    gravar(d / "relationships.tmdl", "\n".join([
        f"relationship {tag('rel-categorias')}", "\tfromColumn: categorias.id", "\ttoColumn: jogadores.id", ""]))
    for nome, t in TABELAS.items():
        gravar(d / "tables" / f"{nome}.tmdl", tmdl_tabela(nome, t))


# ---------------------------------------------------------------- relatório: ajudantes
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def num(x): return lit(f"{x}D")
def txt(s): return lit("'" + str(s).replace("'", "''") + "'")
def cor(h): return {"solid": {"color": txt(h)}}
def coluna(t, c): return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}
def medida(t, m): return {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": m}}
def media(t, c): return {"Aggregation": {"Expression": coluna(t, c), "Function": 1}}


def proj(campo, nome=None, ativo=False):
    if "Measure" in campo:
        ref = f'{campo["Measure"]["Expression"]["SourceRef"]["Entity"]}.{campo["Measure"]["Property"]}'
        nat = campo["Measure"]["Property"]
    elif "Column" in campo:
        ref = f'{campo["Column"]["Expression"]["SourceRef"]["Entity"]}.{campo["Column"]["Property"]}'
        nat = campo["Column"]["Property"]
    else:
        c = campo["Aggregation"]["Expression"]["Column"]
        ref = f'Avg({c["Expression"]["SourceRef"]["Entity"]}.{c["Property"]})'
        nat = "Média de " + c["Property"]
    p = {"field": campo, "queryRef": ref, "nativeQueryRef": nat}
    if nome:
        p["displayName"] = nome
    if ativo:
        p["active"] = True
    return p


def titulo(texto, tam=14):
    if not texto:
        return {"title": [{"properties": {"show": lit("false")}}]}
    return {"title": [{"properties": {"show": lit("true"), "text": txt(texto), "fontSize": num(tam),
                                      "bold": lit("true"), "fontColor": cor(PRETO)}}]}


def filtro_igual(nome, t, c, valor):
    v = "true" if valor is True else txt(valor)["expr"]["Literal"]["Value"]
    return {"name": nome, "field": coluna(t, c), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "x", "Entity": t, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [
                           {"Column": {"Expression": {"SourceRef": {"Source": "x"}}, "Property": c}}],
                           "Values": [[{"Literal": {"Value": v}}]]}}}]}}


class Pagina:
    def __init__(self, pid, nome):
        self.pid, self.nome, self.vis, self.n = pid, nome, [], 0
        self.interacoes = []

    def add(self, x, y, w, h, corpo, filtros=None, z=None):
        self.n += 1
        nome = f"{self.pid[:12]}v{self.n:07d}"
        zz = z if z is not None else 1000 + self.n
        v = {"$schema": SCHEMA_V, "name": nome,
             "position": {"x": x, "y": y, "z": zz, "height": h, "width": w, "tabOrder": zz}, "visual": corpo}
        if filtros:
            v["filterConfig"] = {"filters": filtros}
        self.vis.append(v)
        return nome

    def texto(self, x, y, w, h, paragrafos, fundo=None, borda=None, z=None):
        ps = []
        for item in paragrafos:
            t, tam, c, neg = (list(item) + [False])[:4]
            st = {"fontSize": f"{tam}pt", "color": c, "fontFamily": "Segoe UI"}
            if neg:
                st["fontWeight"] = "bold"
            ps.append({"textRuns": [{"value": t, "textStyle": st}]})
        vco = {**titulo(None), "dropShadow": [{"properties": {"show": lit("false")}}]}
        vco["background"] = [{"properties": {"show": lit("true"), "color": cor(fundo), "transparency": num(0)}}] \
            if fundo else [{"properties": {"show": lit("false")}}]
        vco["border"] = [{"properties": {"show": lit("true"), "color": cor(borda), "radius": num(10), "width": num(1)}}] \
            if borda else [{"properties": {"show": lit("false")}}]
        return self.add(x, y, w, h, {"visualType": "textbox",
                                     "objects": {"general": [{"properties": {"paragraphs": ps}}]},
                                     "visualContainerObjects": vco, "drillFilterOtherVisuals": True}, z=z)

    def cabecalho(self, pergunta, resposta):
        self.texto(32, 124, 1856, 96, [(pergunta, 22, PRETO, True), (resposta, 14, SEC)])

    def cartao(self, x, y, w, h, campo, rotulo, tam=30):
        return self.add(x, y, w, h, {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj(campo, rotulo)]}}},
            "objects": {"labels": [{"properties": {"fontSize": num(tam), "color": cor(PRETO),
                                                   "labelDisplayUnits": num(1)}}],
                        "categoryLabels": [{"properties": {"show": lit("true"), "fontSize": num(12),
                                                           "color": cor(SEC)}}]},
            "visualContainerObjects": titulo(None), "drillFilterOtherVisuals": True})

    def segmentador(self, x, y, w, h, campo, rotulo, lista=False, unico=False):
        obj = {"data": [{"properties": {"mode": txt("Dropdown" if lista else "Basic")}}],
               "header": [{"properties": {"show": lit("false")}}]}
        if not lista:
            obj["general"] = [{"properties": {"orientation": num(1)}}]
        if unico:
            obj["selection"] = [{"properties": {"singleSelect": lit("true"), "strictSingleSelect": lit("true")}}]
        return self.add(x, y, w, h, {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [proj(campo, rotulo, True)]}}},
            "objects": obj, "visualContainerObjects": titulo(rotulo), "drillFilterOtherVisuals": True})

    def json(self):
        p = {"$schema": SCHEMA_P, "name": self.pid, "displayName": self.nome, "displayOption": "FitToPage",
             "height": 1080, "width": 1920}
        if self.interacoes:
            p["visualInteractions"] = self.interacoes
        return p


def barras(campo_cat, campos_val, titulo_txt, cores=None, cor_medida=None, rotulos=True, filtros=None,
           ordenar=None, desc=True, tipo="clusteredBarChart"):
    q = {"queryState": {"Category": {"projections": [proj(campo_cat[0], campo_cat[1], True)]},
                        "Y": {"projections": [proj(c, n) for c, n in campos_val]}}}
    if ordenar is not None:
        q["sortDefinition"] = {"sort": [{"field": ordenar, "direction": "Descending" if desc else "Ascending"}],
                               "isDefaultSort": True}
    obj = {"labels": [{"properties": {"show": lit("true" if rotulos else "false"), "fontSize": num(11),
                                      "color": cor(SEC)}}],
           "legend": [{"properties": {"show": lit("true" if len(campos_val) > 1 else "false"),
                                      "position": txt("Top")}}]}
    if cores:
        obj["dataPoint"] = [{"properties": {"fill": cor(h)}, "selector": {"metadata": m}} for m, h in cores]
    if cor_medida:
        obj["dataPoint"] = [{"properties": {"fill": {"solid": {"color": {"expr": cor_medida}}}},
                             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]
    corpo = {"visualType": tipo, "query": q, "objects": obj, "visualContainerObjects": titulo(titulo_txt),
             "drillFilterOtherVisuals": True}
    return corpo, filtros


def dispersao(cat, x, y, titulo_txt, cor_medida=None, serie=None, cores_serie=None, rotulos=False,
              eixo_x=None, eixo_y=None, log_x=False, linha_y=None):
    q = {"Category": {"projections": [proj(cat[0], cat[1], True)]},
         "X": {"projections": [proj(x[0], x[1], True)]}, "Y": {"projections": [proj(y[0], y[1])]}}
    if serie:
        q["Series"] = {"projections": [proj(serie[0], serie[1])]}
    obj = {"categoryLabels": [{"properties": {"show": lit("true" if rotulos else "false"), "fontSize": num(10),
                                              "color": cor(SEC)}}],
           "bubbles": [{"properties": {"bubbleSize": num(-8)}}],
           "categoryAxis": [{"properties": {"showAxisTitle": lit("true"), **({"logAxisScale": lit("true")} if log_x else {}),
                                            **({"start": num(eixo_x[0]), "end": num(eixo_x[1])} if eixo_x else {})}}],
           "valueAxis": [{"properties": {"showAxisTitle": lit("true"),
                                         **({"start": num(eixo_y[0]), "end": num(eixo_y[1])} if eixo_y else {})}}],
           "legend": [{"properties": {"show": lit("true" if serie else "false"), "position": txt("Top")}}]}
    if cor_medida:
        obj["dataPoint"] = [{"properties": {"fill": {"solid": {"color": {"expr": cor_medida}}}},
                             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]
    if cores_serie:
        obj["dataPoint"] = [{"properties": {"fill": cor(h)}, "selector": {"data": [{"scopeId": {"Comparison": {
            "ComparisonKind": 0, "Left": serie[0], "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}}
            for v, h in cores_serie]
    if linha_y is not None:
        obj["y1AxisReferenceLine"] = [{"properties": {
            "show": lit("true"), "value": num(linha_y[0]), "displayName": txt(linha_y[1]), "lineColor": cor(CINZA),
            "style": txt("dashed"), "position": txt("back"), "dataLabelShow": lit("true"),
            "dataLabelColor": cor(CINZA), "dataLabelText": txt("Name")}, "selector": {"id": "1"}}]
    return {"visualType": "scatterChart", "query": {"queryState": q}, "objects": obj,
            "visualContainerObjects": titulo(titulo_txt), "drillFilterOtherVisuals": True}


def tabela(campos, titulo_txt, ordenar=None, desc=True, fonte=13):
    q = {"queryState": {"Values": {"projections": [proj(c, n) for c, n in campos]}}}
    if ordenar is not None:
        q["sortDefinition"] = {"sort": [{"field": ordenar, "direction": "Descending" if desc else "Ascending"}]}
    return {"visualType": "tableEx", "query": q,
            "objects": {"total": [{"properties": {"totals": lit("false")}}],
                        "columnHeaders": [{"properties": {"fontSize": num(fonte)}}],
                        "values": [{"properties": {"fontSize": num(fonte)}}],
                        "grid": [{"properties": {"rowPadding": num(6)}}]},
            "visualContainerObjects": titulo(titulo_txt), "drillFilterOtherVisuals": True}


# ---------------------------------------------------------------- moldura (banner, menu, botões, rodapé)
def sem_moldura():
    return {**titulo(None), "background": [{"properties": {"show": lit("false")}}],
            "border": [{"properties": {"show": lit("false")}}]}


def link(pid):
    return {"visualLink": [{"properties": {"show": lit("true"), "type": txt("PageNavigation"),
                                           "navigationSection": txt(pid)}}]}


def moldura(pag, inicio, proximo):
    pag.add(0, 0, 1920, 108, {"visualType": "image", "objects": {"image": [{"properties": {"sourceFile": {"image": {
        "name": txt(BANNER), "url": {"expr": {"ResourcePackageItem": {
            "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": BANNER}}},
        "scaling": txt("Fit")}}}}]}, "visualContainerObjects": sem_moldura(), "drillFilterOtherVisuals": True}, z=20000)
    fonte = {"fontFamily": txt("Segoe UI"), "fontSize": num(13)}
    pag.add(760, 30, 1130, 50, {"visualType": "pageNavigator", "objects": {
        "text": [{"properties": {**fonte, "fontColor": cor(CLARO)}, "selector": {"id": "default"}},
                 {"properties": {"fontColor": cor("#FFFFFF")}, "selector": {"id": "hover"}},
                 {"properties": {"fontColor": cor("#FFFFFF"), "bold": lit("true")}, "selector": {"id": "selected"}}],
        "fill": [{"properties": {"show": lit("false")}}], "outline": [{"properties": {"show": lit("false")}}],
        "accentBar": [{"properties": {"show": lit("true"), "position": txt("Bottom"), "color": cor(VERM),
                                      "width": num(4)}, "selector": {"id": "selected"}}]},
        "visualContainerObjects": sem_moldura(), "drillFilterOtherVisuals": True}, z=20002)
    pag.add(30, 6, 240, 92, {"visualType": "actionButton", "objects": {
        "icon": [{"properties": {"shapeType": txt("blank")}, "selector": {"id": "default"}}],
        "fill": [{"properties": {"show": lit("false")}}], "outline": [{"properties": {"show": lit("false")}}]},
        "visualContainerObjects": {**link(inicio), **sem_moldura()}, "drillFilterOtherVisuals": True}, z=20001)
    pag.texto(32, 1040, 1300, 32, [("Empresa fictícia. Dados públicos do FotMob, Séries A e B de 2026 e copas, "
                                    "jogadores coletados em 22/11/2026 (temporada parcial); tabela dos clubes de 02/12/2026.", 11, SEC)], z=20003)
    rotulo, destino = proximo
    pag.add(1568, 1036, 320, 40, {"visualType": "actionButton", "objects": {
        "icon": [{"properties": {"shapeType": txt("blank")}, "selector": {"id": "default"}}],
        "text": [{"properties": {"show": lit("true"), "text": txt(rotulo), "fontColor": cor("#FFFFFF"),
                                 "fontFamily": txt("Segoe UI Semibold"), "fontSize": num(12)},
                  "selector": {"id": "default"}},
                 {"properties": {"show": lit("true")}}],
        "fill": [{"properties": {"show": lit("true"), "fillColor": cor(PRETO), "transparency": num(0)},
                  "selector": {"id": "default"}},
                 {"properties": {"fillColor": cor(VERM)}, "selector": {"id": "hover"}}],
        "outline": [{"properties": {"show": lit("false")}}]},
        "visualContainerObjects": {**link(destino), **sem_moldura()}, "drillFilterOtherVisuals": True}, z=20004)


# ---------------------------------------------------------------- páginas
J, C, K = "jogadores", "clubes", "categorias"
PAGS = [("dea0000000000000p000", "Início"), ("dea0000000000000p001", "Fronteira"),
        ("dea0000000000000p002", "Baratos"), ("dea0000000000000p003", "Jogador"),
        ("dea0000000000000p004", "Clubes"), ("dea0000000000000p006", "Clube eficiente"),
        ("dea0000000000000p005", "Método e limites")]


def pagina_inicio(p):
    p.cabecalho("Quem entrega mais do que os minutos e o tamanho do clube fariam esperar?",
                "Com pesos por posição, 13,8% dos 739 jogadores são eficientes; sem eles, seriam 52,5%. "
                "Há 33 eficientes que valem menos que a mediana da posição.")
    cards = [(medida(J, "Jogadores"), "Jogadores avaliados"), (medida(J, "% eficientes"), "Eficientes com os pesos"),
             (medida(J, "% eficientes sem pesos"), "Seriam eficientes sem os pesos"),
             (medida(J, "Eficientes baratos"), "Eficientes abaixo da mediana de valor")]
    for i, (campo, rot) in enumerate(cards):
        x = 32 + i * 470
        p.texto(x, 240, 446, 128, [], fundo="#FFFFFF", borda="#E0E0E0", z=500)
        p.cartao(x + 8, 248, 430, 112, campo, rot, 34)
    corpo, _ = barras((coluna(J, "posicao"), "Posição"),
                      [(medida(J, "% eficientes"), "Com pesos do AHP"),
                       (medida(J, "% eficientes sem pesos"), "Sem pesos (como em 2018)")],
                      "Percentual de eficientes por posição",
                      cores=[("jogadores.% eficientes", PRETO), ("jogadores.% eficientes sem pesos", CLARO)])
    p.add(32, 392, 1200, 636, corpo)
    p.texto(1264, 392, 624, 636, [
        ("Como ler", 16, PRETO, True),
        ("DEA compara o que cada jogador produz com o que recebe (minutos e tamanho do clube; no ataque, também "
         "xG + xA), só entre quem joga na mesma posição. Nota 1 = eficiente.", 13, SEC),
        ("", 8, SEC),
        ("Sem pesos, cada jogador escolhe as estatísticas que mais o favorecem e metade do grupo vira eficiente. "
         "Os pesos do AHP fixam quanto gols, assistências, defesa e erros valem em cada posição.", 13, SEC),
        ("", 8, SEC),
        ("Nas próximas páginas: quanto cada eficiente passa da fronteira, os eficientes baratos, a ficha de cada "
         "jogador e a relação com os pontos dos clubes.", 13, SEC),
    ], fundo="#FFFFFF", borda="#E0E0E0")


def pagina_fronteira(p):
    p.cabecalho("Quem são os eficientes e quanto passam da fronteira?",
                "1,00 é a fronteira formada pelos demais jogadores do grupo; 1,60 é ir 60% além dela. "
                "Escolha a posição.")
    p.segmentador(1296, 230, 592, 90, coluna(J, "posicao"), "Posição")
    f = [filtro_igual("fEficiente01", J, "eficiente", True)]
    corpo, _ = barras((coluna(J, "jogador"), "Jogador"), [(medida(J, "Além da fronteira"), "Além da fronteira")],
                      "Eficientes, do que mais passa da fronteira ao que menos passa",
                      ordenar=medida(J, "Além da fronteira"))
    corpo["objects"]["dataPoint"] = [{"properties": {"fill": cor(PRETO)}}]
    corpo["objects"]["valueAxis"] = [{"properties": {"start": num(1)}}]
    p.add(32, 340, 1100, 688, corpo, filtros=f)
    p.add(1160, 340, 728, 688, tabela([(coluna(J, "jogador"), "Jogador"), (coluna(J, "grupo"), "Grupo"),
                                       (coluna(J, "criterio_decisivo"), "Critério decisivo"),
                                       (media(J, "alem_da_fronteira"), "Além")],
                                      "Critério decisivo de cada eficiente", ordenar=media(J, "alem_da_fronteira")),
          filtros=[filtro_igual("fEficiente02", J, "eficiente", True)])


def pagina_baratos(p):
    p.cabecalho("Quem é eficiente e vale menos que a mediana da posição?",
                "33 eficientes valem menos que a mediana do grupo. Em vermelho no gráfico; 72 jogadores sem valor "
                "de mercado na fonte ficam de fora.")
    p.segmentador(1296, 230, 592, 90, coluna(J, "posicao"), "Posição")
    disp = dispersao((coluna(J, "jogador"), "Jogador"), (media(J, "valor_pct_mediana"), "Valor (% da mediana)"),
                     (media(J, "eixo_fronteira"), "Nota (abaixo de 1) ou além da fronteira (acima)"),
                     "Valor de mercado x eficiência", cor_medida=medida(J, "Cor da situação"), log_x=True,
                     linha_y=(1, "Fronteira"))
    p.add(32, 340, 1100, 688, disp)
    p.add(1160, 340, 728, 688, tabela([(coluna(J, "jogador"), "Jogador"), (coluna(J, "grupo"), "Grupo"),
                                       (media(J, "valor_pct_mediana"), "% da mediana"),
                                       (media(J, "cruzada"), "Cruzada")],
                                      "Eficientes abaixo da mediana, pela eficiência cruzada",
                                      ordenar=media(J, "cruzada")),
          filtros=[filtro_igual("fBarato01", J, "barato", True)])
    p.texto(32, 300, 1100, 36, [("Vermelho: eficiente e barato. Preto: eficiente. Cinza: não eficiente. "
                                 "Eixo de valor em escala logarítmica.", 11, SEC)])


def pagina_jogador(p):
    p.cabecalho("Onde cada jogador se destaca no grupo?",
                "Escolha um jogador. As barras mostram a posição relativa por 90 minutos, de 0 a 100, em cada "
                "categoria do modelo; 50 é o meio do grupo.")
    p.segmentador(32, 230, 600, 90, coluna(J, "jogador"), "Jogador", lista=True, unico=True)
    cards = [(medida(J, "Situação"), "Situação"), (medida(J, "Nota do jogador"), "Nota"),
             (medida(J, "Posição no grupo"), "Posição no grupo"),
             (medida(J, "Valor em relação à mediana"), "Valor de mercado")]
    for i, (campo, rot) in enumerate(cards):
        x = 32 + i * 470
        p.texto(x, 340, 446, 120, [], fundo="#FFFFFF", borda="#E0E0E0", z=500)
        p.cartao(x + 8, 348, 430, 104, campo, rot, 24)
    corpo, _ = barras((coluna(K, "categoria"), "Categoria"), [(medida(K, "Posição relativa"), "Posição relativa")],
                      "Posição relativa no grupo, por categoria", ordenar=None)
    corpo["objects"]["dataPoint"] = [{"properties": {"fill": cor(PRETO)}}]
    corpo["objects"]["valueAxis"] = [{"properties": {"start": num(0), "end": num(100)}}]
    corpo["objects"]["y1AxisReferenceLine"] = [{"properties": {
        "show": lit("true"), "value": num(50), "displayName": txt("Meio do grupo"), "lineColor": cor(CINZA),
        "style": txt("dashed"), "position": txt("front"), "dataLabelShow": lit("true"), "dataLabelColor": cor(CINZA),
        "dataLabelText": txt("Name")}, "selector": {"id": "1"}}]
    corpo["query"]["queryState"]["Tooltips"] = {"projections": [proj(medida(K, "Peso da categoria"), "Peso no modelo")]}
    p.add(32, 484, 1200, 544, corpo)
    p.texto(1264, 484, 624, 544, [
        ("Como ler", 16, PRETO, True),
        ("O DEA não usa essas barras diretamente: ele trabalha com totais da temporada e considera minutos, valor "
         "do elenco e, no ataque, xG + xA. Por isso um jogador pode ser eficiente sem estar acima de 50 em tudo.",
         13, SEC),
        ("", 8, SEC),
        ("Passe o mouse numa barra para ver o peso da categoria na nota.", 13, SEC),
    ], fundo="#FFFFFF", borda="#E0E0E0")


def pagina_clubes(p):
    p.cabecalho("Clubes que pontuam mais têm jogadores mais eficientes?",
                "Sim, em parte: a correlação entre a nota média do clube e os pontos por jogo é de 0,46 "
                "(mais forte na Série A).")
    p.segmentador(1296, 230, 592, 90, coluna(C, "serie"), "Série")
    p.texto(32, 240, 446, 100, [], fundo="#FFFFFF", borda="#E0E0E0", z=500)
    p.cartao(40, 244, 430, 92, medida(C, "Correlação nota x pontos"), "Correlação nota x pontos", 26)
    disp = dispersao((coluna(C, "clube"), "Clube"), (medida(C, "Nota média do clube"), "Nota média dos jogadores"),
                     (medida(C, "Pontos por jogo"), "Pontos por jogo"), "Nota média x pontos por jogo",
                     serie=(coluna(C, "serie"), "Série"), cores_serie=[("Série A", PRETO), ("Série B", VERM)],
                     rotulos=True)
    p.add(32, 360, 1100, 668, disp)
    p.add(1160, 360, 728, 668, tabela([(coluna(C, "clube"), "Clube"), (coluna(C, "serie"), "Série"),
                                       (media(C, "pct_eficientes"), "% eficientes"),
                                       (media(C, "nota_media"), "Nota média"),
                                       (media(C, "pontos_por_jogo"), "Pontos/jogo")],
                                      "Clubes pelo percentual de eficientes", ordenar=media(C, "pct_eficientes")))


def pagina_clube_eficiente(p):
    p.cabecalho("Que clubes fazem mais com o dinheiro que têm?",
                "Flamengo e Palmeiras lideram a Série A. O Botafogo, 3ª maior receita e 17º lugar, tem a 2ª menor nota "
                "(0,50). O modelo do artigo de 2016 deixava 14 de 20 na fronteira; o ajustado deixa 1 por série.")
    p.segmentador(1296, 230, 592, 90, coluna(C, "serie"), "Série")
    for i, (campo, rot) in enumerate([(medida(C, "Clubes com receita"), "Clubes no modelo"),
                                      (medida(C, "Clubes na fronteira"), "Clubes na fronteira")]):
        x = 32 + i * 470
        p.texto(x, 240, 446, 100, [], fundo="#FFFFFF", borda="#E0E0E0", z=500)
        p.cartao(x + 8, 244, 430, 92, campo, rot, 26)
    corpo, _ = barras((coluna(C, "clube"), "Clube"), [(medida(C, "Eficiência do clube"), "Eficiência do clube")],
                      "Nota do clube (1 = na fronteira)", cor_medida=medida(C, "Cor da série"),
                      ordenar=medida(C, "Eficiência do clube"))
    corpo["objects"]["valueAxis"] = [{"properties": {"start": num(0.4)}}]
    p.add(32, 360, 1100, 668, corpo)
    p.add(1160, 360, 728, 668, tabela([(coluna(C, "clube"), "Clube"), (coluna(C, "colocacao"), "Col."),
                                       (media(C, "receita_2025_mi"), "Receita (R$ mi)"),
                                       (media(C, "eficiencia_clube"), "Nota"),
                                       (media(C, "acima_esperado"), "Acima do esperado")],
                                      "Receita e eficiência por clube", ordenar=media(C, "receita_2025_mi")))


def pagina_metodo(p):
    p.cabecalho("Como foi feito e o que a análise não diz",
                "Da pergunta do artigo de 2018 às análises, com o motivo de cada escolha.")
    col = [
        [("Etapas", 16, PRETO, True),
         ("1. Pergunta e método do artigo de 2018 (DEA em sete ligas europeias).", 12, SEC),
         ("2. Dados do FotMob por partida: Séries A e B, Copa do Brasil, Libertadores e Sul-Americana.", 12, SEC),
         ("3. Filtro: metade com mais minutos (a partir de 899), 739 de 1.477 jogadores.", 12, SEC),
         ("4. Dez grupos de posição, com lados separados.", 12, SEC),
         ("5. Entradas: minutos e valor do elenco (log); no ataque, xG + xA. Saídas por posição, sem as "
          "redundantes (|r| ≥ 0,60), com erros num índice.", 12, SEC),
         ("6. Pesos por categoria com AHP (julgamentos do autor).", 12, SEC),
         ("7. DEA CCR com restrição de pesos, comparado a CCR livre, BCC, supereficiência, cruzada e TOPSIS.",
          12, SEC),
         ("8. Explicação (além da fronteira, critério decisivo) e testes (outros cortes de minutos, xG, "
          "valor, idade, clubes).", 12, SEC),
         ("9. Clubes: o DEA do artigo de 2016 refeito para 2026 com a receita de 2025 (Sports Value e balanços), "
          "ajustado (log, saídas por jogo, pesos 50/25/25) porque o original deixa quase todos na fronteira.", 12, SEC)],
        [("Limites", 16, PRETO, True),
         ("Eficiente não é o mesmo que melhor: a nota compara cada um só com o próprio grupo, com as variáveis e "
          "os pesos escolhidos.", 12, SEC),
         ("Competições misturadas: gols na Série B ou nas fases iniciais das copas contam como os da Série A.",
          12, SEC),
         ("Pesos de um único respondente, sem teste de consistência.", 12, SEC),
         ("Temporada parcial: Série A com 353 de 380 partidas; Série B sem os playoffs; copas sem as finais.",
          12, SEC),
         ("72 jogadores sem valor de mercado na fonte; o valor do elenco soma só os que têm.", 12, SEC),
         ("Clubes: receita de 2025 contra campeonato de 2026; 6 clubes da Série B sem receita encontrada.", 12, SEC),
         ("Projeto e artigo: github.com/safsalles/portfolio-ds", 12, PRETO, True)],
    ]
    for i, ps in enumerate(col):
        p.texto(32 + i * 944, 240, 912, 788, ps, fundo="#FFFFFF", borda="#E0E0E0")


def construir_relatorio():
    if REP.exists():
        shutil.rmtree(REP)
    gravar(REP / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NOME}.SemanticModel"}}})
    gravar(REP / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NOME}, "config": {"version": "2.0", "logicalId": tag("relatorio")}})
    d = REP / "definition"
    gravar(d / "version.json", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
                                "version": "2.0.0"})
    shutil.copytree(BASE_TEMA, REP / "StaticResources" / "SharedResources")
    res = REP / "StaticResources" / "RegisteredResources"
    res.mkdir(parents=True)
    shutil.copy(MARCA / "banner-1920.png", res / BANNER)
    shutil.copy(MARCA / TEMA, res / TEMA)
    base = sorted((REP / "StaticResources" / "SharedResources" / "BaseThemes").glob("*.json"))[0].stem
    versao = {"visual": "2.14.0", "report": "3.4.0", "page": "2.3.1"}
    gravar(d / "report.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json",
        "themeCollection": {"baseTheme": {"name": base, "reportVersionAtImport": versao, "type": "SharedResources"},
                            "customTheme": {"name": TEMA, "reportVersionAtImport": versao, "type": "RegisteredResources"}},
        "objects": {"section": [{"properties": {"verticalAlignment": txt("Top")}}],
                    "outspacePane": [{"properties": {"expanded": lit("false")}}]},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": base, "path": f"BaseThemes/{base}.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": BANNER, "path": BANNER, "type": "Image"},
                       {"name": TEMA, "path": TEMA, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})
    funcoes = [pagina_inicio, pagina_fronteira, pagina_baratos, pagina_jogador, pagina_clubes, pagina_clube_eficiente,
               pagina_metodo]
    for i, ((pid, nome), f) in enumerate(zip(PAGS, funcoes)):
        p = Pagina(pid, nome)
        f(p)
        prox = (f"Próximo passo: {PAGS[i + 1][1]} →", PAGS[i + 1][0]) if i + 1 < len(PAGS) else \
            ("Voltar ao início", PAGS[0][0])
        moldura(p, PAGS[0][0], prox)
        gravar(d / "pages" / pid / "page.json", p.json())
        for v in p.vis:
            gravar(d / "pages" / pid / "visuals" / v["name"] / "visual.json", v)
    gravar(d / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p for p, _ in PAGS], "activePageName": PAGS[0][0]})
    gravar(AQUI / f"{NOME}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": f"{NOME}.Report"}}],
                                   "settings": {"enableAutoRecovery": True}})


if __name__ == "__main__":
    construir_modelo()
    construir_relatorio()
    print("ok:", AQUI / f"{NOME}.pbip")

