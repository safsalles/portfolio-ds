"""Gera o painel Vasco Política no Power BI (PBIP): modelo em TMDL e telas em PBIR.

Tem as mesmas 6 páginas e os mesmos números da versão Tableau (tableau/gerar_tableau.py).
Os dados vêm de data/ (saída de src/rodar_tudo.py); este script prepara as tabelas em powerbi/dados/, que o Tableau
também usa. As peças genéricas (modelo, cartões, botões, moldura) vêm do gerador do Vasco Moda
(varejo/thelook-bigquery-ml/powerbi/gerar_pbip.py).

Uso: py powerbi/gerar_pbip.py              (com o Power BI Desktop fechado)
     py powerbi/gerar_pbip.py --publicar   (grava um caminho genérico em PastaDados, para versionar)
"""
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"
PBI = RAIZ / "powerbi"
DADOS = PBI / "dados"
NOME = "vasco-politica"
SM = PBI / f"{NOME}.SemanticModel"
RP = PBI / f"{NOME}.Report"
PORTFOLIO = RAIZ.parents[1]
TEMA_ARQ = PORTFOLIO / "auxiliar" / "padrao-paineis" / "powerbi" / "tema-vasco.json"
BASE_TEMA = PORTFOLIO / "varejo" / "pricing-olist" / "powerbi" / "pbip" / "pricing-olist.Report" / "StaticResources" \
    / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU10.json"
LOGO = PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "politica" / "logo-512.png"
LOGO_NOME = "logo-vasco-politica.png"
NS = uuid.UUID("5f1d2c80-0000-4000-8000-00000000a003")

PRETO, VERMELHO, CINZA_TXT, CINZA_MED, CINZA_CLARO, LINHA = "#111111", "#D62828", "#4A4745", "#8A8683", "#C9C5C1", "#E3DFDB"
TITULO, CORPO = "Georgia", "Trebuchet MS"   # padrão: auxiliar/padrao-paineis/PADRAO.md
RAIO = 20
RODAPE = ("Empresa fictícia. Dados públicos da Câmara dos Deputados, votações em plenário de 2016. "
          "Análise refeita do artigo do XXII ENMC (2019).")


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


T, I, N, D = "text", "int", "num", "date"
TIPO_TMDL = {T: ("string", None), I: ("int64", "0"), N: ("double", None), D: ("dateTime", "dd/mm/yyyy")}
TIPO_M = {T: "type text", I: "Int64.Type", N: "type number", D: "type date"}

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
    caminho = (r"C:\caminho\para\votacao-camara-kmeans\powerbi\dados" if "--publicar" in sys.argv else str(DADOS)) + "\\"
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
        self.imagem("logo_img", 32, 18, 60, 60, LOGO_NOME)
        self.texto("marca", 100, 14, 320, 44, "VASCO", 22, False, "#FFFFFF", fonte=TITULO)
        self.texto("marca2", 102, 52, 320, 30, "P   O   L   Í   T   I   C   A", 10, False, "#BBBBBB")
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
                   RODAPE, 11, False, CINZA_TXT)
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
                {"name": LOGO_NOME, "path": LOGO_NOME, "type": "Image"},
                {"name": TEMA, "path": TEMA, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True,
                     "useDefaultAggregateDisplayName": True}, "linguisticSchemaSyncVersion": 2}




# ================================================================ parte deste projeto
TEMAS = {"PEC Nº 241/2016": "teto de gastos", "PEC Nº 4/2015": "prorrogação da DRU",
         "PLP Nº 257/2016": "dívida dos estados", "PL Nº 4567/2016": "pré-sal",
         "MPV Nº 746/2016": "reforma do ensino médio"}


def proposicao(desc):
    return desc.split(" - ")[0].strip()


def curto(txt, n=64):
    return txt if len(txt) <= n else txt[:n - 1].rstrip() + "…"


def arvore_png(caminho, en=False):
    """Árvore de decisão desenhada nó a nó, nas cores da paleta: termina no G2 em preto, no G1 em cinza claro.
    en=True escreve os rótulos em inglês (versão EN do painel)."""
    nao, sim, sim_q, dep = ("no", "yes", "yes?", "dep.") if en else ("não", "sim", "sim?", "dep.")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sys.path.insert(0, str(RAIZ / "src"))
    import analise as an
    df, X = an.carregar(DATA)
    g = an.agrupar(X, 2)
    tr = an.arvore(X, g).tree_
    esq, dir_ = tr.children_left, tr.children_right
    pos, prox = {}, [0]

    def posiciona(i, prof):
        if esq[i] == -1:
            pos[i] = (prox[0], prof)
            prox[0] += 1
        else:
            posiciona(esq[i], prof + 1)
            posiciona(dir_[i], prof + 1)
            pos[i] = ((pos[esq[i]][0] + pos[dir_[i]][0]) / 2, prof)
    posiciona(0, 0)
    plt.rcParams["font.family"] = CORPO
    fig, ax = plt.subplots(figsize=(12.2, 5.9), dpi=150)
    for i, (x, y) in pos.items():
        n = tr.value[i][0] * tr.n_node_samples[i]
        n1, n2 = int(round(n[0])), int(round(n[1]))
        for filho, rot in ((esq[i], nao), (dir_[i], sim)):
            if filho != -1:
                fx, fy = pos[filho]
                ax.plot([x, fx], [-y, -fy], color=CINZA_MED, lw=1, zorder=1)
                ax.text((x + fx) / 2, -(y + fy) / 2, rot, fontsize=8.5, color=CINZA_TXT, ha="center", va="center",
                        bbox={"boxstyle": "round,pad=0.15", "facecolor": "white", "edgecolor": "none"}, zorder=2)
        if esq[i] == -1:
            classe = "G1" if n1 >= n2 else "G2"
            rot, escuro = f"{classe}\n{n1 + n2} {dep}", classe == "G2"
        else:
            rot, escuro = f"{an.V[tr.feature[i]]} {sim_q}\nG1 {n1} · G2 {n2}", False
            escuro = None
        fundo = PRETO if escuro else (LINHA if escuro is False else "white")
        borda = PRETO if escuro is None else fundo
        ax.text(x, -y, rot, fontsize=9, ha="center", va="center", color="white" if escuro else PRETO, zorder=3,
                bbox={"boxstyle": "round,pad=0.45", "facecolor": fundo, "edgecolor": borda, "linewidth": 1})
    xs = [v[0] for v in pos.values()]
    ys = [-v[1] for v in pos.values()]
    ax.set_xlim(min(xs) - 0.7, max(xs) + 0.7)
    ax.set_ylim(min(ys) - 0.5, 0.5)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(caminho, dpi=150, facecolor="white")
    plt.close(fig)


def preparar_dados() -> dict:
    """Escreve powerbi/dados/*.csv (usados também pelo Tableau) a partir de data/ e devolve resultados.json."""
    r = json.loads((DATA / "resultados.json").read_text(encoding="utf-8"))
    DADOS.mkdir(parents=True, exist_ok=True)
    sep = pd.read_csv(DATA / "votacoes_que_separam.csv")
    sep["proposicao"] = sep["descricao"].map(proposicao)
    top = sep.head(12)
    r["top12_pec241"] = int((top["proposicao"] == "PEC Nº 241/2016").sum())
    pd.DataFrame([{**{k: v for k, v in r.items() if not isinstance(v, str)},
                   "blocos": r["k_melhor_silhueta"]}]).to_csv(DADOS / "resumo.csv", index=False)

    ck = pd.read_csv(DATA / "cotovelo_silhueta.csv")
    ck.to_csv(DADOS / "grupos_k.csv", index=False)

    pp = pd.read_csv(DATA / "partidos_por_grupo.csv").sort_values(["total", "partido"], ascending=[False, True])
    pp["ordem"] = range(1, len(pp) + 1)
    pp["pct_maioria"] = pp[["G1", "G2"]].max(axis=1) / pp["total"]
    pp["dividido"] = ((pp["G1"] > 0) & (pp["G2"] > 0)).map({True: "Sim", False: "Não"})
    pp.to_csv(DADOS / "partidos.csv", index=False)
    longo = pp.melt(id_vars=["partido", "ordem"], value_vars=["G1", "G2"], var_name="bloco", value_name="deputados")
    longo.to_csv(DADOS / "partidos_bloco.csv", index=False)

    # proposições: diferença média entre os blocos, nas que tiveram 2 votações ou mais
    pr = sep.groupby("proposicao").agg(votacoes=("votacao", "count"), diferenca=("diferenca", "mean")).reset_index()
    pr = pr[pr["votacoes"] >= 2].sort_values("diferenca", ascending=False).head(10).reset_index(drop=True)
    pr["ordem"] = range(1, len(pr) + 1)
    pr["rotulo"] = [f"{p.replace('Nº ', '')} ({TEMAS[p]})" if p in TEMAS else p.replace("Nº ", "")
                    for p in pr["proposicao"]]
    pr.to_csv(DADOS / "proposicoes.csv", index=False)

    faixas = pd.cut(sep["diferenca"] * 100, bins=range(0, 101, 10), right=False, include_lowest=True)
    h = faixas.value_counts().sort_index()
    pd.DataFrame({"ordem": range(1, 11), "faixa": [f"{i}–{i + 10}" for i in range(0, 100, 10)],
                  "votacoes": h.values}).to_csv(DADOS / "faixas.csv", index=False)

    t10 = sep.head(10).copy()
    t10["ordem"] = range(1, 11)
    t10["descricao"] = t10["descricao"].map(lambda s: curto(s.replace("Nº ", ""), 58))
    t10[["ordem", "votacao", "descricao", "pct_sim_G1", "pct_sim_G2"]].to_csv(DADOS / "votacoes.csv", index=False)

    av = pd.read_csv(DATA / "arvore_votacoes_principais.csv")
    av["ordem"] = range(1, len(av) + 1)
    av["rotulo"] = [f"{v} · {proposicao(d).replace('Nº ', '')}" for v, d in zip(av["votacao"], av["descricao"])]
    av[["ordem", "votacao", "rotulo", "importancia_arvore"]].to_csv(DADOS / "arvore.csv", index=False)
    arvore_png(DADOS / "arvore.png")
    arvore_png(RAIZ / "powerbi" / "arvore-en.png", en=True)   # usada pelo traduzir_en.py e pelo Tableau EN
    return r


T, I, N = "text", "int", "num"
P1, D2 = "0.0%", "0.00"


def _s(col, fmt="#,0"):
    return f"SUM ( resumo[{col}] )", fmt


TABELAS = {
    "resumo": dict(cols=[(c, N) for c in [
        "n_deputados", "n_votacoes", "n_partidos", "blocos", "silhueta_k2", "silhueta_k3", "g1", "g2", "pct_g1",
        "pct_g2", "pct_sim_g1", "pct_sim_g2", "partidos_em_um_so_grupo", "pct_deputados_no_grupo_majoritario_do_partido",
        "pt_g2", "pt_total", "partido_mais_dividido_pct", "votacoes_diferenca_maior_50pp", "votacoes_diferenca_menor_10pp",
        "votacoes_sim_menor_10pct", "top12_pec241", "arvore_acuracia", "arvore_acuracia_cv10", "pct_segue_regra_principal",
        "arvore25_acuracia", "v_principal_sim_g1", "v_principal_sim_g2"]],
        medidas=[("Deputados", *_s("n_deputados"), "Deputados com votos em 2016."),
                 ("Votações", *_s("n_votacoes"), "Votações nominais em plenário em 2016."),
                 ("Partidos", *_s("n_partidos"), "Partidos com deputados na base."),
                 ("Blocos de voto", *_s("blocos"), "Número de grupos com a maior silhueta média."),
                 ("Silhueta com 2 blocos", *_s("silhueta_k2", D2), "Silhueta média do k-means com k = 2."),
                 ("Deputados no G1", *_s("g1"), "Deputados no bloco maior."),
                 ("Deputados no G2", *_s("g2"), "Deputados no bloco menor."),
                 ("Sim no G1", *_s("pct_sim_g1", P1), "Percentual médio de votos sim no G1."),
                 ("Partidos inteiros em um bloco", *_s("partidos_em_um_so_grupo"),
                  "Partidos com todos os deputados no mesmo bloco."),
                 ("No bloco do partido", *_s("pct_deputados_no_grupo_majoritario_do_partido", P1),
                  "Deputados que estão no bloco onde está a maioria do seu partido."),
                 ("PT no G2", 'FORMAT ( SUM ( resumo[pt_g2] ), "0" ) & " de " & FORMAT ( SUM ( resumo[pt_total] ), "0" )',
                  None, "Deputados do PT no G2, do total do partido."),
                 ("Partido mais dividido", *_s("partido_mais_dividido_pct", P1),
                  "Parcela do AVANTE no seu bloco majoritário (o menor valor entre partidos com 5+ deputados)."),
                 ("Diferença acima de 50 pontos", *_s("votacoes_diferenca_maior_50pp"),
                  "Votações em que o percentual de sim difere mais de 50 pontos entre os blocos."),
                 ("Diferença abaixo de 10 pontos", *_s("votacoes_diferenca_menor_10pp"),
                  "Votações em que os blocos votam parecido (menos de 10 pontos)."),
                 ("Menos de 10% de sim", *_s("votacoes_sim_menor_10pct"), "Votações com menos de 10% de sim no total."),
                 ("Top 12 da PEC 241", 'FORMAT ( SUM ( resumo[top12_pec241] ), "0" ) & " de 12"', None,
                  "Quantas das 12 votações que mais separam os blocos são da PEC 241/2016."),
                 ("Acerto no treino", *_s("arvore_acuracia", P1), "Acerto da árvore nos dados em que foi treinada."),
                 ("Acerto na validação", *_s("arvore_acuracia_cv10", P1), "Acerto médio em validação cruzada de 10 partes."),
                 ("Acerto só com a PEC 241", *_s("pct_segue_regra_principal", P1),
                  "Acerto da regra: votou sim na PEC 241 = G1, senão G2."),
                 ("Acerto com 25 grupos", *_s("arvore25_acuracia", P1), "Acerto da árvore quando o k-means usa 25 grupos."),
                 ("PEC 241 sim no G1", *_s("v_principal_sim_g1", P1), "Sim do G1 no 2º turno da PEC 241."),
                 ]),
    "grupos_k": dict(cols=[("k", I), ("soma_variancia", N), ("silhueta", N)], medidas=[
        ("Soma da variância", "SUM ( grupos_k[soma_variancia] )", "#,0", "Soma da variância dentro dos grupos."),
        ("Silhueta média", "SUM ( grupos_k[silhueta] )", D2, "Silhueta média (de -1 a 1; maior é melhor)."),
        ("Cor do k", 'IF ( MAX ( grupos_k[k] ) = 2, "#D62828", "#C9C5C1" )', None, "Vermelho em k = 2.")]),
    "partidos": dict(cols=[("partido", T), ("G1", I), ("G2", I), ("total", I), ("ordem", I), ("pct_maioria", N),
                           ("dividido", T)], sort={"partido": "ordem"}, fmt={"pct_maioria": P1}, medidas=[]),
    "partidos_bloco": dict(cols=[("partido", T), ("ordem", I), ("bloco", T), ("deputados", I)],
                           sort={"partido": "ordem"},
                           medidas=[("Deputados do bloco", "SUM ( partidos_bloco[deputados] )", "#,0",
                                     "Deputados do partido no bloco.")]),
    "proposicoes": dict(cols=[("proposicao", T), ("votacoes", I), ("diferenca", N), ("ordem", I), ("rotulo", T)],
                        sort={"rotulo": "ordem"},
                        medidas=[("Diferença média", "SUM ( proposicoes[diferenca] )", P1,
                                  "Diferença média entre G1 e G2 no percentual de sim, nas votações da proposição."),
                                 ("Cor da proposição", 'IF ( MAX ( proposicoes[ordem] ) = 1, "#D62828", "#8A8683" )',
                                  None, "Vermelho na proposição que mais separa.")]),
    "faixas": dict(cols=[("ordem", I), ("faixa", T), ("votacoes", I)], sort={"faixa": "ordem"},
                   medidas=[("Votações na faixa", "SUM ( faixas[votacoes] )", "#,0",
                             "Votações por faixa de diferença entre os blocos (pontos percentuais).")]),
    "votacoes": dict(cols=[("ordem", I), ("votacao", T), ("descricao", T), ("pct_sim_G1", N), ("pct_sim_G2", N)],
                     sort={"votacao": "ordem"}, fmt={"pct_sim_G1": "0%", "pct_sim_G2": "0%"}, medidas=[]),
    "arvore": dict(cols=[("ordem", I), ("votacao", T), ("rotulo", T), ("importancia_arvore", N)],
                   sort={"rotulo": "ordem"},
                   medidas=[("Importância", "SUM ( arvore[importancia_arvore] )", P1,
                             "Parte da separação feita pela votação na árvore."),
                            ("Cor da votação", 'IF ( MAX ( arvore[ordem] ) = 1, "#D62828", "#8A8683" )', None,
                             "Vermelho na votação principal.")]),
}


def colunas(nome, x, y, w, h, p, cat, med, titulo_, cor_med=None, cor_fixa=PRETO, horizontal=False, mostrar_eixo=True):
    ordem = cat
    fill = ({"properties": {"fill": cor_medida(*cor_med)},
             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}} if cor_med
            else {"properties": {"fill": cor(cor_fixa)}})
    objs = {**eixos(), "dataPoint": [fill],
            "labels": [{"properties": {"show": lit("true"), "fontSize": lit("11D"), "color": cor(CINZA_TXT)}}]}
    objs["categoryAxis"][0]["properties"]["axisType"] = lit("'Categorical'")
    if not mostrar_eixo:
        objs["valueAxis"] = [{"properties": {"show": lit("false")}}]
    return p.add(nome, x, y, w, h, {"visualType": "clusteredBarChart" if horizontal else "clusteredColumnChart",
                                    "query": {"queryState": {"Category": {"projections": [cat]},
                                                             "Y": {"projections": [med]}},
                                              "sortDefinition": {"sort": [{"field": ordem["field"],
                                                                           "direction": "Ascending"}]}},
                                    "objects": objs, "visualContainerObjects": titulo(titulo_),
                                    "drillFilterOtherVisuals": True})


def tabela(p, nome, x, y, w, h, cols, larg, titulo_, ordem, pt=13, pad=12):
    util = w - 50
    return p.add(nome, x, y, w, h, {"visualType": "tableEx", "query": {"queryState": {"Values": {"projections": cols}},
        "sortDefinition": {"sort": [{"field": ordem["field"], "direction": "Ascending"}]}},
        "objects": {"total": [{"properties": {"totals": lit("false")}}],
                    "columnHeaders": [{"properties": {"fontSize": lit(f"{pt}D"), "autoSizeColumnWidth": lit("false"),
                                                      "wordWrap": lit("true"), "fontFamily": lit(f"'{CORPO}'")}}],
                    "values": [{"properties": {"fontSize": lit(f"{pt}D"), "wordWrap": lit("true"),
                                               "fontFamily": lit(f"'{CORPO}'")}}],
                    "grid": [{"properties": {"rowPadding": lit(f"{pad}D")}}],
                    "columnWidth": [{"properties": {"value": lit(f"{util * lw / sum(larg):.0f}D")},
                                     "selector": {"metadata": c["queryRef"]}} for c, lw in zip(cols, larg)]},
        "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True})


def linha_k(p, nome, x, y, w, h, med, titulo_, rotulos=False):
    k = C("grupos_k", "k", "Número de grupos (k)", True)
    return p.add(nome, x, y, w, h, {"visualType": "lineChart", "query": {"queryState": {
        "Category": {"projections": [k]}, "Y": {"projections": [med]}},
        "sortDefinition": {"sort": [{"field": k["field"], "direction": "Ascending"}]}},
        "objects": {**eixos(), "categoryAxis": [{"properties": {"axisType": lit("'Categorical'"), "fontSize": lit("11D"),
                                                                "labelColor": cor(CINZA_TXT), "showAxisTitle": lit("true"),
                                                                "fontFamily": lit(f"'{CORPO}'")}}],
                    "dataPoint": [{"properties": {"fill": cor(PRETO)}}],
                    "lineStyles": [{"properties": {"lineChartType": lit("'linear'"), "showMarker": lit("true"),
                                                   "markerSize": lit("5D"), "strokeWidth": lit("2D")}}],
                    "labels": [{"properties": {"show": lit(str(rotulos).lower()), "fontSize": lit("10D"),
                                               "color": cor(CINZA_TXT)}}]},
        "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True})


def como_ler(p, nome, x, y, w, h, texto, titulo_="Como ler"):
    p.bloco(nome, x, y, w, h)
    p.texto(f"t{nome}", x + 24, y + 10, w - 48, 40, titulo_, 16, False, fonte=TITULO)
    p.texto(f"x{nome}", x + 24, y + 54, w - 40, h - 64, texto, 12.5, False, CINZA_TXT)


PAGINAS = [("p0inicio", "Início"), ("p1blocos", "Blocos"), ("p2partidos", "Partidos"),
           ("p3votacoes", "Votações"), ("p4arvore", "Árvore"), ("p5metodo", "Método e limites")]


def _nova(i, pergunta, resposta):
    pid, nome = PAGINAS[i]
    p = Pagina(pid, nome)
    prox = (PAGINAS[i + 1][0], f"Próximo: {PAGINAS[i + 1][1]} »") if i + 1 < len(PAGINAS) else \
        (PAGINAS[0][0], "Voltar ao início »")
    p.moldura(pergunta, resposta, prox)
    return p


def pagina_inicio(r):
    p = _nova(0, "Os 25 partidos votam como 25 grupos?",
              f"Não. Os votos de {r['n_deputados']} deputados em {r['n_votacoes']} votações de 2016 formam "
              f"{r['k_melhor_silhueta']} blocos, separados sobretudo pela PEC 241 (teto de gastos).")
    p.numeros(32, 208, 1856, 150, [("resumo", "Deputados", "Deputados"), ("resumo", "Votações", "Votações em plenário"),
                                   ("resumo", "Partidos", "Partidos"), ("resumo", "Blocos de voto", "Blocos de voto")])
    colunas("sil", 32, 382, 1220, 638, p, C("grupos_k", "k", "Número de grupos (k)", True),
            M("grupos_k", "Silhueta média", "Silhueta média"),
            "Silhueta média do k-means por número de grupos (maior é melhor): o pico está em 2 blocos",
            cor_med=("grupos_k", "Cor do k"))
    p.bloco("nav", 1276, 382, 612, 336)
    p.texto("tnav", 1300, 392, 560, 40, "Por onde começar", 18, False, fonte=TITULO)
    itens = ["1. Blocos: quantos grupos o voto sustenta", "2. Partidos: quem fica em cada bloco",
             "3. Votações: o que separa os blocos", "4. Árvore: as votações-chave", "5. Método e limites"]
    for k, t in enumerate(itens):
        y = 440 + k * 54
        p.botao(f"b{k}", 1300, y, 564, 42, PAGINAS[k + 1][0], f"{t}  »", PRETO, 14, alinhar="left")
        if k < len(itens) - 1:
            p.fio(f"n{k}", 1308, y + 47, 556)
    p.texto("tlin", 1292, 736, 560, 40, "Em uma linha", 18, False, fonte=TITULO)
    frases = [("resumo", "No bloco do partido", "dos deputados estão no bloco da maioria do seu partido"),
              ("resumo", "PEC 241 sim no G1", f"do G1 votou sim na PEC 241, contra {f_pct(r['v_principal_sim_g2'])} do G2"),
              ("resumo", "Acerto na validação", "de acerto da árvore de decisão em validação cruzada")]
    for k, (ent, med, txt) in enumerate(frases):
        y = 782 + k * 80
        p.bloco(f"f{k}", 1276, y, 612, 70)
        p.cartao(f"fv{k}", 1292, y + 4, 170, 62, ent, med, "", cor_valor=PRETO, pt=24, com_rotulo=False)
        p.texto(f"ft{k}", 1466, y + 16, 414, 44, txt, 12.5, False, CINZA_TXT)
    return p


def pagina_blocos(r):
    p = _nova(1, "Quantos blocos de voto existem?",
              f"Dois. A silhueta média é máxima com 2 grupos ({f_dec(r['silhueta_k2'])}) e cai para "
              f"{f_dec(r['silhueta_k3'])} com 3; a soma da variância também para de cair rápido depois de 2.")
    p.numeros(32, 208, 1856, 150, [
        ("resumo", "Silhueta com 2 blocos", f"Silhueta com 2 blocos (com 3: {f_dec(r['silhueta_k3'])})"),
        ("resumo", "Deputados no G1", f"Deputados no G1 ({f_pct(r['pct_g1'])})"),
        ("resumo", "Deputados no G2", f"Deputados no G2 ({f_pct(r['pct_g2'])})"),
        ("resumo", "Sim no G1", f"Votos sim no G1 (G2: {f_pct(r['pct_sim_g2'])})")])
    linha_k(p, "cot", 32, 382, 900, 638, M("grupos_k", "Soma da variância", "Soma da variância"),
            "Cotovelo: soma da variância dentro dos grupos, de 1 a 25 grupos")
    linha_k(p, "sil", 956, 382, 932, 380, M("grupos_k", "Silhueta média", "Silhueta média"),
            "Silhueta média por número de grupos", rotulos=False)
    como_ler(p, "ler", 956, 786, 932, 234,
             "Cada deputado é uma linha com 195 votos (sim = 1; não ou ausente = 0). O k-means junta quem vota parecido. "
             "No cotovelo, a curva despenca de 1 para 2 grupos e depois desce devagar: grupos extras quase não "
             "explicam nada. Na silhueta, perto de 1 é grupo bem separado; o maior valor aparece com 2.")
    return p


def pagina_partidos(r):
    p = _nova(2, "Os partidos se dividem entre os blocos?",
              f"Pouco. {r['partidos_em_um_so_grupo']} dos {r['n_partidos']} partidos ficam inteiros em um bloco. "
              f"O G2 reúne PT, PCdoB, PSOL, REDE e quase todo o PDT; o G1 reúne o resto.")
    p.numeros(32, 208, 1856, 150, [
        ("resumo", "Partidos inteiros em um bloco", "Partidos inteiros em um bloco"),
        ("resumo", "No bloco do partido", "Deputados no bloco da maioria do partido"),
        ("resumo", "PT no G2", "Deputados do PT no G2"),
        ("resumo", "Partido mais dividido", "AVANTE no seu bloco maior (o mais dividido)")])
    part = C("partidos_bloco", "partido", "Partido", True)
    blo = C("partidos_bloco", "bloco", "Bloco")
    med = M("partidos_bloco", "Deputados do bloco", "Deputados")
    p.add("emp", 32, 382, 1220, 638, {"visualType": "barChart", "query": {"queryState": {
        "Category": {"projections": [part]}, "Series": {"projections": [blo]}, "Y": {"projections": [med]}},
        "sortDefinition": {"sort": [{"field": part["field"], "direction": "Ascending"}]}},
        "objects": {**eixos(fonte_pt=10),
                    "categoryAxis": [{"properties": {"fontSize": lit("10D"), "labelColor": cor(CINZA_TXT),
                                                     "fontFamily": lit(f"'{CORPO}'"), "showAxisTitle": lit("false"),
                                                     "minCategoryWidth": lit("8D"), "innerPadding": lit("20D")}}],
                    "legend": [{"properties": {"show": lit("false"), "position": lit("'Top'"), "fontSize": lit("11D"),
                                               "fontFamily": lit(f"'{CORPO}'")}}],
                    "dataPoint": [{"properties": {"fill": cor(c)}, "selector": {"data": [{"scopeId": igual(
                        "partidos_bloco", "bloco", b)}]}} for b, c in (("G1", CINZA_CLARO), ("G2", VERMELHO))],
                    "labels": [{"properties": {"show": lit("true"), "fontSize": lit("9D"), "color": cor(PRETO)}}]},
        "visualContainerObjects": titulo("Deputados de cada partido por bloco (G1 em cinza, G2 em vermelho)"),
        "drillFilterOtherVisuals": True})
    P = "partidos"
    cols = [C(P, "partido", "Partido"), C(P, "G1", "G1"), C(P, "G2", "G2"), C(P, "pct_maioria", "No bloco maior")]
    t = tabela(p, "tab", 1276, 382, 612, 638, cols, [1.2, 0.7, 0.7, 1.3],
               "Partidos que se dividem entre os blocos", C(P, "partido"), pt=13, pad=8)
    # só os divididos
    p.visuais[-1]["filterConfig"] = {"filters": [{"name": "fdiv", "field": {"Column": {
        "Expression": {"SourceRef": {"Entity": P}}, "Property": "dividido"}}, "type": "Categorical", "filter": {
        "Version": 2, "From": [{"Name": "p", "Entity": P, "Type": 0}],
        "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}},
                                                                   "Property": "dividido"}}],
                                        "Values": [[{"Literal": {"Value": "'Sim'"}}]]}}}]}}]}
    return p


def pagina_votacoes(r):
    p = _nova(3, "Que votações separam os blocos?",
              f"As do ajuste fiscal de 2016: as {r['top12_pec241']} votações que mais separam os blocos são da PEC 241. "
              f"Em {r['votacoes_diferenca_menor_10pp']} das {r['n_votacoes']}, porém, os blocos votam parecido.")
    p.numeros(32, 208, 1856, 150, [
        ("resumo", "Top 12 da PEC 241", "Das 12 que mais separam são da PEC 241"),
        ("resumo", "Diferença acima de 50 pontos", "Votações com mais de 50 pontos de diferença"),
        ("resumo", "Diferença abaixo de 10 pontos", "Votações com menos de 10 pontos de diferença"),
        ("resumo", "Menos de 10% de sim", "Votações com menos de 10% de sim")])
    colunas("prop", 32, 382, 900, 400, p, C("proposicoes", "rotulo", "Proposição", True),
            M("proposicoes", "Diferença média", "Diferença média"),
            "Proposições que mais separam: diferença média no % de sim entre G1 e G2", cor_med=("proposicoes",
            "Cor da proposição"), horizontal=True, mostrar_eixo=False)
    colunas("fx", 32, 806, 900, 214, p, C("faixas", "faixa", "Diferença (pontos)", True),
            M("faixas", "Votações na faixa", "Votações"),
            "Votações por diferença entre os blocos (pontos percentuais)", cor_fixa=CINZA_MED, mostrar_eixo=False)
    V = "votacoes"
    cols = [C(V, "votacao", "Votação"), C(V, "descricao", "Descrição"), C(V, "pct_sim_G1", "Sim no G1"),
            C(V, "pct_sim_G2", "Sim no G2")]
    tabela(p, "tab", 956, 382, 932, 638, cols, [0.6, 2.6, 0.7, 0.7],
           "As 10 votações que mais separam os blocos", C(V, "votacao"), pt=12, pad=8)
    return p


def pagina_arvore(r):
    p = _nova(4, "Quais votações bastam para dizer o bloco de um deputado?",
              f"Uma só já acerta {f_pct(r['pct_segue_regra_principal'])}: quem votou sim na PEC 241 está no G1. "
              f"A árvore completa usa {r['arvore_n_votacoes_usadas']} votações e acerta "
              f"{f_pct(r['arvore_acuracia_cv10'])} em validação cruzada.")
    p.numeros(32, 208, 1856, 150, [
        ("resumo", "Acerto só com a PEC 241", "Acerto só com a PEC 241"),
        ("resumo", "Acerto no treino", f"Acerto da árvore no treino ({r['arvore_erros']} erros)"),
        ("resumo", "Acerto na validação", "Acerto em validação cruzada (10 partes)"),
        ("resumo", "Acerto com 25 grupos", f"Acerto com 25 grupos ({r['arvore25_erros']} erros)")])
    p.bloco("arv", 32, 382, 1220, 638)
    p.texto("tarv", 56, 392, 1160, 40, "Árvore de decisão: cada pergunta é um voto sim ou não", 14, False, fonte=TITULO)
    p.imagem("img", 48, 436, 1188, 576, "arvore.png")
    colunas("imp", 1276, 382, 612, 400, p, C("arvore", "rotulo", "Votação", True), M("arvore", "Importância", "Importância"),
            "Peso de cada votação na árvore", cor_med=("arvore", "Cor da votação"), horizontal=True, mostrar_eixo=False)
    como_ler(p, "ler", 1276, 806, 612, 214,
             "Caixas com borda perguntam se o deputado votou sim. Pretas terminam no G2; cinza, no G1. "
             "V85 é o 2º turno da PEC 241, V100 o da PEC 4/2015 (DRU), V105 e V107 o PL do pré-sal.")
    return p


def pagina_metodo(r):
    p = _nova(5, "Como o projeto foi feito e o que ele não permite dizer",
              "Análise refeita do zero a partir do artigo do XXII ENMC (2019); um script refaz tudo e um teste confere "
              "cada número do README.")
    p.bloco("pas", 32, 208, 920, 812)
    p.texto("tpas", 56, 218, 860, 40, "Do dado bruto ao painel", 18, False, fonte=TITULO)
    passos = [("01", "Coleta", "Relatório de votações em plenário por deputado, site da Câmara, só 2016 (2015 fica de "
                               "fora por causa do impeachment)."),
              ("02", "Matriz de votos", f"{r['n_deputados']} deputados × {r['n_votacoes']} votações; sim = 1, não ou "
                                        "ausente = 0; sem nomes, só id e partido."),
              ("03", "Quantos grupos", "K-means de 1 a 25 grupos; cotovelo e silhueta média escolhem k = 2."),
              ("04", "Blocos × partidos", "Quantos deputados de cada partido caem em cada bloco."),
              ("05", "Árvore de decisão", "Quais votações separam os blocos; acerto medido também em validação "
                                         "cruzada."),
              ("06", "Conferência", "Um script refaz tabelas e figuras; um teste confere cada número do README.")]
    for i, (n, t, desc) in enumerate(passos):
        y = 272 + i * 122
        p.texto(f"n{i}", 56, y + 8, 90, 60, n, 26, False, fonte=TITULO)
        p.texto(f"t{i}", 150, y, 780, 36, t, 16, False, fonte=TITULO)
        p.texto(f"d{i}", 150, y + 38, 780, 70, desc, 13, False, CINZA_TXT)
        if i < len(passos) - 1:
            p.fio(f"p{i}", 56, y + 108, 872)
    p.bloco("lim", 976, 208, 912, 420)
    p.texto("tlim", 1000, 218, 860, 40, "Limites", 18, False, fonte=TITULO)
    limites = ["Ausência vale \"não\": a matriz não separa votar contra de faltar.",
               "O voto mede semelhança de comportamento, não ideologia. Ler o G2 como oposição ao governo é "
               "interpretação, apoiada nos partidos que o formam.",
               "Só 2016, uma legislatura.",
               "A árvore acerta mais no treino do que em validação cruzada; vale o segundo número.",
               "Votos repetidos somados na planilha original foram contados como 1 (sim)."]
    p.texto("lim", 1000, 266, 864, 350, "\n\n".join(f"•  {li}" for li in limites), 14, False, PRETO)
    p.bloco("rep", 976, 652, 912, 368)
    p.texto("trep", 1000, 662, 860, 40, "Como reproduzir", 18, False, fonte=TITULO)
    p.texto("rep", 1000, 708, 470, 200, "pip install -r requirements.txt\npy src/rodar_tudo.py\n"
            "py -m pytest -q\npy powerbi/gerar_pbip.py\npy tableau/gerar_tableau.py", 13.5, False, PRETO)
    p.texto("rep2", 1490, 708, 380, 300,
            "Código no GitHub: pasta setor-publico/votacao-camara-kmeans do portfolio-ds. No Power BI, aponte o "
            "parâmetro PastaDados para a pasta powerbi/dados. Há uma versão igual deste painel no Tableau.\n\n"
            "Artigo: Salles, Almeida, Gualhano, Erthal Junior e da Hora, XXII ENMC (2019).", 12, False, CINZA_TXT)
    return p


def gerar_relatorio(r) -> None:
    rel = RP / "definition"
    escrever(PBI / f"{NOME}.pbip", json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{NOME}.Report"}}],
                                               "settings": {"enableAutoRecovery": True}}, indent=2))
    escrever(RP / "definition.pbir", json.dumps({"version": "4.0", "datasetReference": {
        "byPath": {"path": f"../{NOME}.SemanticModel"}}}, indent=2))
    escrever(RP / ".platform", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NOME}, "config": {"version": "2.0", "logicalId": uid("rp")}}, indent=2))
    escrever(rel / "version.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"}, indent=2))
    rj = report_json()
    rj["resourcePackages"][1]["items"].append({"name": "arvore.png", "path": "arvore.png", "type": "Image"})
    escrever(rel / "report.json", json.dumps(rj, indent=2, ensure_ascii=False))
    ps = [pagina_inicio(r), pagina_blocos(r), pagina_partidos(r), pagina_votacoes(r), pagina_arvore(r),
          pagina_metodo(r)]
    escrever(rel / "pages" / "pages.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.pid for p in ps], "activePageName": ps[0].pid}, indent=2))
    for p in ps:
        p.gravar()
    rr = RP / "StaticResources" / "RegisteredResources"
    rr.mkdir(parents=True, exist_ok=True)
    shutil.copy(LOGO, rr / LOGO_NOME)
    shutil.copy(DADOS / "arvore.png", rr / "arvore.png")
    shutil.copy(TEMA_ARQ, rr / TEMA)
    bt = RP / "StaticResources" / "SharedResources" / "BaseThemes"
    bt.mkdir(parents=True, exist_ok=True)
    shutil.copy(BASE_TEMA, bt / "Fluent2-CY26SU10.json")


def main():
    for pasta in (SM, RP):
        if pasta.exists():
            shutil.rmtree(pasta)
    r = preparar_dados()
    gerar_modelo()
    gerar_relatorio(r)
    print("PBIP gerado em", PBI)


if __name__ == "__main__":
    main()
