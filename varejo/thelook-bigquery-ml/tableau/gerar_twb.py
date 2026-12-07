"""Gera tableau/vasco-moda.twb: seis gráficos e cinco páginas 1400x800 com os fundos de tableau/fundos/.

Uso:  python tableau/desenhar_paginas.py   (fundos)
      python tableau/gerar_twb.py          (pasta de trabalho)
Ao abrir no Tableau Public, ele pede para recriar a extração de cada fonte: escolha "Gerar novamente a extração".
O .twb tem caminhos absolutos desta máquina, por isso fica fora do git.
"""
import sys
import uuid
from pathlib import Path

import pandas as pd
from xml.sax.saxutils import quoteattr, escape

from desenhar_paginas import LAYOUT, COR_SEG, PRETO, VERMELHO, W, H, DADOS_EN

AQUI = Path(__file__).resolve().parent
XLSX_PT = AQUI.parent / "resultados" / "tableau.xlsx"
XLSX = XLSX_PT.as_posix()
EN = False      # trocado por configurar()
PREFIXO = ""    # prefixo do nome das fontes, para a extração EN não sobrescrever a PT
EXTRACOES = Path.home() / "Documents" / "Meu Repositório do Tableau" / "Fontes de dados"
CINZA = "#C9C5C1"
CINZA_TXT = "#4A4745"


def uid():
    return "{" + str(uuid.uuid4()).upper() + "}"


# ---------- fontes de dados ----------
# (coluna, tipo, papel, legenda, formato)
FONTES = {
    "exp_receita_mensal": [("mes", "date", "dimension", "Mês", None),
                           ("receita_liquida", "real", "measure", "Receita líquida", "n#,##0")],
    "rfm_comparacao": [("segmento", "string", "dimension", "Segmento", None),
                       ("ordem", "integer", "measure", "Ordem", None),
                       ("medida", "string", "dimension", "Medida", None),
                       ("valor", "real", "measure", "Participação", "p0.0%"),
                       ("cor", "string", "dimension", "Cor", None)],
    "rfm_selecao_k": [("k", "integer", "dimension", "Número de grupos (k)", None),
                      ("davies_bouldin_index", "real", "measure", "Davies-Bouldin", "n#,##0.00"),
                      ("escolhido", "string", "dimension", "Escolhido", None)],
    "recompra_lift": [("decil", "integer", "dimension", "Decil de probabilidade (1 = mais provável)", None),
                      ("lift", "real", "measure", "Lift", "n#,##0.00"),
                      ("captura_acumulada", "real", "measure", "Recompras capturadas (acum.)", "p0%"),
                      ("grupo", "string", "dimension", "Grupo", None)],
    "recompra_importancia": [("variavel", "string", "dimension", "Variável", None),
                             ("ganho", "real", "measure", "Ganho", "n#,##0.0")],
    "previsao_longa": [("semana", "date", "dimension", "Semana", None),
                       ("categoria", "string", "dimension", "Categoria", None),
                       ("serie", "string", "dimension", "Série", None),
                       ("linha", "string", "dimension", "Linha", None),
                       ("valor", "real", "measure", "Receita (US$)", "n#,##0")],
}
CAP_EN = {"Mês": "Month", "Receita líquida": "Net revenue", "Segmento": "Segment", "Ordem": "Order",
          "Medida": "Measure", "Participação": "Share", "Cor": "Color", "Número de grupos (k)": "Number of groups (k)",
          "Escolhido": "Chosen", "Decil de probabilidade (1 = mais provável)": "Probability decile (1 = most likely)",
          "Recompras capturadas (acum.)": "Repurchases captured (cum.)", "Grupo": "Group", "Variável": "Feature",
          "Ganho": "Gain", "Semana": "Week", "Categoria": "Category", "Série": "Series", "Linha": "Line",
          "Receita (US$)": "Revenue (US$)"}
DADOS_EN_TWB = {**DADOS_EN, "outros": "others", "escolhido": "chosen", "clientes": "customers"}


def dado(v):
    return DADOS_EN_TWB.get(v, v) if EN else v


# cores por valor de uma dimensão
PALETAS = {
    "rfm_comparacao": ("cor", {"clientes": "#C9C5C1", **COR_SEG}),
    "rfm_selecao_k": ("escolhido", {"escolhido": PRETO, "outros": CINZA}),
    "recompra_lift": ("grupo", {"3 primeiros decis": VERMELHO, "demais": CINZA}),
    "previsao_longa": ("serie", {"Real": PRETO, "Previsto": VERMELHO, "Faixa de 90%": "#F2A5A2"}),
}


def ds(nome):
    return f"federated.{nome.replace('_', '')}"


def col_xml(c, dep=False):
    nome, tipo, papel, cap, fmt = c
    cap = CAP_EN.get(cap, cap) if EN else cap
    t = "quantitative" if papel == "measure" else ("ordinal" if tipo in ("date", "integer") else "nominal")
    f = f" default-format={quoteattr(fmt)}" if fmt else ""
    return (f"<column caption={quoteattr(cap)} datatype='{tipo}'{f} name='[{nome}]' role='{papel}' "
            f"type='{t}' />")


def fonte_xml(nome):
    cols = FONTES[nome]
    rel_cols = "\n".join(f"            <column datatype='{c[1]}' name='{c[0]}' "
                         f"ordinal='{i}' />" for i, c in enumerate(cols))
    estilo, inst_cor = "", ""
    if nome in PALETAS:
        campo, mapa = PALETAS[nome]
        maps = "".join(f"<map to='{cor.lower()}'><bucket>&quot;{escape(dado(v))}&quot;</bucket></map>"
                       for v, cor in mapa.items())
        inst_cor = (f"\n      <column-instance column='[{campo}]' derivation='None' name='[none:{campo}:nk]' "
                    f"pivot='key' type='nominal' />")
        estilo = (f"      <style>\n        <style-rule element='mark'>\n          <encoding attr='color' "
                  f"field='[none:{campo}:nk]' type='palette'>{maps}</encoding>\n        </style-rule>\n"
                  f"      </style>\n")
    # reaproveita a extração já gravada pelo Tableau se ela for mais nova que a planilha; senão ele pede para recriar
    hyper = EXTRACOES / f"{PREFIXO}{nome}.hyper"
    dbname = hyper.as_posix() if hyper.exists() and hyper.stat().st_mtime > Path(XLSX).stat().st_mtime \
        else f"C:/extracao-a-recriar/{PREFIXO}{nome}.hyper"
    return f"""    <datasource caption='{PREFIXO}{nome}' inline='true' name='{ds(nome)}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='tableau' name='excel-direct.{nome.replace('_', '')}'>
            <connection class='excel-direct' cleaning='no' compat='no' dataRefreshTime='' filename={quoteattr(XLSX)} interpretationMode='0' password='' server='' validate='no' />
          </named-connection>
        </named-connections>
        <relation connection='excel-direct.{nome.replace('_', '')}' name='{nome}' table='[{nome}$]' type='table'>
          <columns header='yes' outcome='6'>
{rel_cols}
          </columns>
        </relation>
      </connection>
      <aliases enabled='yes' />
{chr(10).join('      ' + col_xml(c) for c in cols)}{inst_cor}
      <extract count='-1' enabled='true' object-id='' units='records' user-specific='false'>
        <connection access_mode='readonly' author-locale='{"en_US" if EN else "pt_BR"}' class='hyper' dbname={quoteattr(dbname)} default-settings='hyper' schema='Extract' sslmode='' tablename='Extract' update-time='12/05/2026 01:00:00 PM' username='tableau_internal_user'>
          <relation name='Extract' table='[Extract].[Extract]' type='table' />
        </connection>
      </extract>
      <layout dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />
{estilo}    </datasource>"""


# ---------- planilhas ----------
def planilha(nome, fonte, deps, linhas, colunas, panes, extra_view="", estilo=""):
    cols = {c[0]: c for c in FONTES[fonte]}
    usados = sorted({d[1] for d in deps})
    dep = "\n".join("            " + col_xml(cols[u]) for u in usados)
    dep += "\n" + "\n".join(f"            <column-instance column='[{c}]' derivation='{der}' name='[{n}]' pivot='key' "
                            f"type='{t}' />" for n, c, der, t in deps)
    return f"""    <worksheet name={quoteattr(nome)}>
      <table>
        <view>
          <datasources>
            <datasource caption='{PREFIXO}{fonte}' name='{ds(fonte)}' />
          </datasources>
          <datasource-dependencies datasource='{ds(fonte)}'>
{dep}
          </datasource-dependencies>
{extra_view}          <aggregation value='true' />
        </view>
        <style>
          <style-rule element='worksheet'>
            <format attr='display-field-labels' scope='rows' value='false' />
            <format attr='display-field-labels' scope='cols' value='false' />
          </style-rule>
          <style-rule element='gridline'>
            <format attr='line-visibility' scope='cols' value='off' />
          </style-rule>
{estilo}        </style>
        <panes>
{panes}
        </panes>
        <rows>{linhas}</rows>
        <cols>{colunas}</cols>
      </table>
      <simple-id uuid='{uid()}' />
    </worksheet>"""


def pane(marca, cor=None, cor_campo=None, rotulo=None, detalhe=None, id_eixo=None, idx=None, tamanho=None,
         rot_cor=CINZA_TXT):
    enc = []
    if cor_campo:
        enc.append(f"<color column='{cor_campo}' />")
    if detalhe:
        enc.append(f"<lod column='{detalhe}' />")
    if rotulo:
        enc.append(f"<text column='{rotulo}' />")
    fmt = []
    if cor:
        fmt.append(f"<format attr='mark-color' value='{cor.lower()}' />")
    if tamanho:
        fmt.append(f"<format attr='size' value='{tamanho}' />")
    if rotulo:
        fmt.append("<format attr='mark-labels-show' value='true' />")
        fmt.append("<format attr='mark-labels-cull' value='true' />")
    a = f" id='{idx}'" if idx is not None else ""
    a += f" y-axis-name='{id_eixo}'" if id_eixo else ""
    enc_xml = f"<encodings>{''.join(enc)}</encodings>" if enc else ""
    estilo = (f"<style><style-rule element='mark'>{''.join(fmt)}</style-rule></style>" if fmt else "")
    return (f"          <pane{a} selection-relaxation-option='selection-relaxation-allow'>"
            f"<view><breakdown value='auto' /></view><mark class='{marca}' />{enc_xml}{estilo}</pane>")


def f(fonte, n):
    return f"[{ds(fonte)}].[{n}]"


def esconder_eixo(fonte, n, escopo):
    return (f"          <style-rule element='axis'><format attr='display' class='0' field='{f(fonte, n)}' "
            f"scope='{escopo}' value='false' /></style-rule>\n")


def sem_titulo(fonte, n, escopo):
    return (f"          <style-rule element='axis'><format attr='title' class='0' field='{f(fonte, n)}' "
            f"scope='{escopo}' value='' /></style-rule>\n")


def planilhas():
    out = []
    # 1. receita mensal
    F = "exp_receita_mensal"
    out.append(planilha(GRAFICO["receita_mensal"], F,
                        [("tmn:mes:qk", "mes", "Month-Trunc", "quantitative"),
                         ("sum:receita_liquida:qk", "receita_liquida", "Sum", "quantitative")],
                        f(F, "sum:receita_liquida:qk"), f(F, "tmn:mes:qk"),
                        pane("Line", cor=PRETO),
                        estilo=sem_titulo(F, "sum:receita_liquida:qk", "rows") + sem_titulo(F, "tmn:mes:qk", "cols")))
    # 2. clientes x receita
    F = "rfm_comparacao"
    sort = (f"          <shelf-sorts><shelf-sort-v2 dimension-to-sort='{f(F, 'none:segmento:nk')}' direction='ASC' "
            f"is-on-innermost-dimension='false' measure-to-sort-by='{f(F, 'sum:ordem:qk')}' shelf='rows' />"
            f"</shelf-sorts>\n")
    out.append(planilha(GRAFICO["clientes_vs_receita"], F,
                        [("none:segmento:nk", "segmento", "None", "nominal"),
                         ("none:medida:nk", "medida", "None", "nominal"),
                         ("none:cor:nk", "cor", "None", "nominal"),
                         ("sum:valor:qk", "valor", "Sum", "quantitative"),
                         ("sum:ordem:qk", "ordem", "Sum", "quantitative")],
                        f"({f(F, 'none:segmento:nk')} / {f(F, 'none:medida:nk')})", f(F, "sum:valor:qk"),
                        pane("Bar", cor_campo=f(F, "none:cor:nk"), rotulo=f(F, "sum:valor:qk")),
                        extra_view=sort, estilo=esconder_eixo(F, "sum:valor:qk", "cols")))
    # 3. escolha de k
    F = "rfm_selecao_k"
    out.append(planilha(GRAFICO["escolha_k"], F,
                        [("none:k:ok", "k", "None", "ordinal"),
                         ("none:escolhido:nk", "escolhido", "None", "nominal"),
                         ("sum:davies_bouldin_index:qk", "davies_bouldin_index", "Sum", "quantitative")],
                        f(F, "sum:davies_bouldin_index:qk"), f(F, "none:k:ok"),
                        pane("Bar", cor_campo=f(F, "none:escolhido:nk"),
                             rotulo=f(F, "sum:davies_bouldin_index:qk"), tamanho="0.5"),
                        estilo=esconder_eixo(F, "sum:davies_bouldin_index:qk", "rows")))
    # 4. lift por decil (eixo duplo: barras de lift e linha de captura)
    F = "recompra_lift"
    a, b = f(F, "sum:lift:qk"), f(F, "sum:captura_acumulada:qk")
    out.append(planilha(GRAFICO["lift"], F,
                        [("none:decil:ok", "decil", "None", "ordinal"),
                         ("none:grupo:nk", "grupo", "None", "nominal"),
                         ("sum:lift:qk", "lift", "Sum", "quantitative"),
                         ("sum:captura_acumulada:qk", "captura_acumulada", "Sum", "quantitative")],
                        f"({a} + {b})", f(F, "none:decil:ok"),
                        "\n".join([pane("Automatic", idx=0),
                                   pane("Bar", cor_campo=f(F, "none:grupo:nk"), rotulo=a, id_eixo=a, idx=1),
                                   pane("Line", cor=PRETO, rotulo=b, id_eixo=b, idx=2)]),
                        estilo=sem_titulo(F, "sum:lift:qk", "rows") + sem_titulo(F, "sum:captura_acumulada:qk", "rows")
                        + f"          <style-rule element='axis'><encoding attr='space' class='0' field='{b}' "
                          f"field-type='quantitative' fold='true' scope='rows' type='space' /></style-rule>\n"))
    # 5. importância
    F = "recompra_importancia"
    sort = (f"          <shelf-sorts><shelf-sort-v2 dimension-to-sort='{f(F, 'none:variavel:nk')}' direction='DESC' "
            f"is-on-innermost-dimension='true' measure-to-sort-by='{f(F, 'sum:ganho:qk')}' shelf='rows' />"
            f"</shelf-sorts>\n")
    out.append(planilha(GRAFICO["importancia"], F,
                        [("none:variavel:nk", "variavel", "None", "nominal"),
                         ("sum:ganho:qk", "ganho", "Sum", "quantitative")],
                        f(F, "none:variavel:nk"), f(F, "sum:ganho:qk"),
                        pane("Bar", cor=PRETO, rotulo=f(F, "sum:ganho:qk")),
                        extra_view=sort, estilo=esconder_eixo(F, "sum:ganho:qk", "cols")))
    # 6. previsão semanal com filtro de categoria
    F = "previsao_longa"
    filtro = (f"          <filter class='categorical' column='{f(F, 'none:categoria:nk')}'>\n"
              f"            <groupfilter function='member' level='[none:categoria:nk]' member='&quot;{dado("Total da loja")}&quot;' "
              f"user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />\n"
              f"          </filter>\n          <slices><column>{f(F, 'none:categoria:nk')}</column></slices>\n")
    out.append(planilha(GRAFICO["previsao"], F,
                        [("twk:semana:qk", "semana", "Week-Trunc", "quantitative"),
                         ("none:categoria:nk", "categoria", "None", "nominal"),
                         ("none:serie:nk", "serie", "None", "nominal"),
                         ("none:linha:nk", "linha", "None", "nominal"),
                         ("sum:valor:qk", "valor", "Sum", "quantitative")],
                        f(F, "sum:valor:qk"), f(F, "twk:semana:qk"),
                        pane("Line", cor_campo=f(F, "none:serie:nk"), detalhe=f(F, "none:linha:nk")),
                        extra_view=filtro,
                        estilo=sem_titulo(F, "sum:valor:qk", "rows") + sem_titulo(F, "twk:semana:qk", "cols")))
    return "\n".join(out)


# ---------- painéis ----------
PAGINAS = [("inicio", "Início"), ("clientes", "Clientes"), ("recompra", "Recompra"), ("demanda", "Demanda"),
           ("metodo", "Método e limites")]
GRAFICO = {"receita_mensal": "Receita mensal", "clientes_vs_receita": "Clientes x receita",
           "escolha_k": "Escolha de k", "lift": "Lift por decil", "importancia": "Importância",
           "previsao": "Previsão semanal"}


def u(v, total):
    return round(v * 100000 / total)


def zona_ret(x0, y0, x1, y1):
    return f"h='{u(y1 - y0, H)}' w='{u(x1 - x0, W)}' x='{u(x0, W)}' y='{u(y0, H)}'"


SEM_BORDA = ("<zone-style><format attr='border-color' value='#000000' /><format attr='border-style' value='none' />"
             "<format attr='border-width' value='0' /><format attr='margin' value='0' /></zone-style>")


JANELA = {chave: uid() for chave, _ in PAGINAS}  # o botão de navegação aponta para a janela do painel


def botao(ids, ret, destino):
    """Botão transparente sobre o desenho do fundo (aba, atalho ou 'Próximo')."""
    return (f"<zone {zona_ret(*ret)} id='{next(ids)}' type-v2='dashboard-object'>"
            f"<button action='tabdoc:goto-sheet window-id=&quot;{JANELA[destino]}&quot;' button-type='text'>"
            f"<button-visual-state><button-caption-font-style fontcolor='#ffffff00' fontname='Tableau Bold' "
            f"fontsize='1' /><format attr='background-color' value='#ffffff00' /></button-visual-state>"
            f"</button></zone>")


def painel(chave, titulo):
    ids = iter(range(3, 200))
    img = (AQUI / ("fundos-en" if EN else "fundos") / f"{chave}.png").as_posix()
    soltas = []  # zonas flutuantes: a ordem é a ordem de empilhamento
    for k, (x0, y0, x1, y1) in LAYOUT[chave].items():
        if k == "filtro_categoria":
            soltas.append(f"<zone {zona_ret(x0 + 14, y0 + 34, x1 - 14, y1 - 14)} id='{next(ids)}' "
                          f"mode='dropdown' name={quoteattr(GRAFICO['previsao'])} "
                          f"param='{f('previsao_longa', 'none:categoria:nk')}' show-title='false' type-v2='filter' "
                          f"values='database'>{SEM_BORDA}</zone>")
        elif k in GRAFICO:
            soltas.append(f"<zone {zona_ret(x0 + 10, y0 + 62, x1 - 10, y1 - 8)} id='{next(ids)}' "
                          f"name={quoteattr(GRAFICO[k])} show-title='false'>{SEM_BORDA}</zone>")
    chaves = [c for c, _ in PAGINAS]
    for i, destino in enumerate(chaves):  # abas do cabeçalho
        if destino != chave:
            soltas.append(botao(ids, (560 + i * 164, 0, 560 + (i + 1) * 164, 72), destino))
    proxima = chaves[(chaves.index(chave) + 1) % len(chaves)]
    soltas.append(botao(ids, (1160, 760, 1380, 792), proxima))
    if chave == "inicio":  # atalhos de "Por onde começar"
        for i, destino in enumerate(chaves[1:]):
            soltas.append(botao(ids, (940, 292 + i * 50, 1380, 332 + i * 50), destino))
    corpo = "\n        ".join(soltas)
    return f"""    <dashboard name={quoteattr(titulo)}>
      <style />
      <size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed' />
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
          <zone h='100000' id='2' is-scaled='1' param={quoteattr(img)} type-v2='bitmap' w='100000' x='0' y='0'>{SEM_BORDA}</zone>
        </zone>
        {corpo}
      </zones>
      <simple-id uuid='{uid()}' />
    </dashboard>"""


def janelas():
    cards = ("<cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' />"
             "<card type='marks' /></strip></edge><edge name='top'><strip size='2147483647'><card type='columns' />"
             "</strip><strip size='2147483647'><card type='rows' /></strip><strip size='31'><card type='title' />"
             "</strip></edge></cards>")
    out = [f"    <window class='worksheet' hidden='true' name={quoteattr(n)}>{cards}<simple-id uuid='{uid()}' />"
           f"</window>" for n in GRAFICO.values()]
    for chave, titulo in PAGINAS:
        vps = "".join(f"<viewpoint name={quoteattr(GRAFICO[k])}><zoom type='entire-view' /></viewpoint>"
                      for k in LAYOUT[chave] if k in GRAFICO)
        vps_xml = f"<viewpoints>{vps}</viewpoints>" if vps else "<viewpoints />"
        maxi = " maximized='true'" if chave == "inicio" else ""
        out.append(f"    <window class='dashboard'{maxi} name={quoteattr(titulo)}>{vps_xml}<active id='-1' />"
                   f"<simple-id uuid='{JANELA[chave]}' /></window>")
    return "\n".join(out)


MANIFESTO = "".join(f"<{t} />" for t in [
    "AccessibleZoneTabOrder", "AnimationOnByDefault", "AutoCreateAndUpdateDSDPhoneLayouts", "BasicButtonObject",
    "BasicButtonObjectTextSupport", "IntuitiveSorting",
    "IntuitiveSorting_SP2", "MarkAnimation", "ObjectModelEncapsulateLegacy", "ObjectModelExtractV2",
    "ObjectModelTableType", "SchemaViewerObjectModel", "SetMembershipControl", "SheetIdentifierTracking",
    "VConnDownstreamExtractsWithWarnings", "WindowsPersistSimpleIdentifiers"])


PAGINAS_PT, GRAFICO_PT = list(PAGINAS), dict(GRAFICO)
PAGINAS_EN = [("inicio", "Home"), ("clientes", "Customers"), ("recompra", "Repurchase"), ("demanda", "Demand"),
              ("metodo", "Method and limits")]
GRAFICO_EN = {"receita_mensal": "Monthly revenue", "clientes_vs_receita": "Customers x revenue",
              "escolha_k": "Choice of k", "lift": "Lift by decile", "importancia": "Feature importance",
              "previsao": "Weekly forecast"}


def planilha_en():
    """Copia resultados/tableau.xlsx trocando os textos dos dados pelo inglês."""
    destino = AQUI.parent / "resultados" / "tableau-en.xlsx"
    abas = pd.read_excel(XLSX_PT, sheet_name=None)
    with pd.ExcelWriter(destino) as w:
        for nome, df in abas.items():
            for c in df.columns:
                if not pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_datetime64_any_dtype(df[c]):
                    df[c] = df[c].map(lambda v: DADOS_EN_TWB.get(v, v) if isinstance(v, str) else v)
            df.to_excel(w, sheet_name=nome, index=False)
    return destino


def configurar(cod):
    global EN, PREFIXO, XLSX, PAGINAS, GRAFICO, JANELA
    EN = cod == "en"
    PREFIXO = "modaen_" if EN else ""
    XLSX = (planilha_en() if EN else XLSX_PT).as_posix()
    PAGINAS, GRAFICO = (PAGINAS_EN, GRAFICO_EN) if EN else (PAGINAS_PT, GRAFICO_PT)
    JANELA = {chave: uid() for chave, _ in PAGINAS}


def gerar():
    fontes = "\n".join(fonte_xml(n) for n in FONTES)
    paineis = "\n".join(painel(c, t) for c, t in PAGINAS)
    xml = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook locale='{"en_US" if EN else "pt_BR"}' original-version='18.1' source-build='2026.3.2 (20263.26.1120.1648)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <document-format-change-manifest>{MANIFESTO}</document-format-change-manifest>
  <preferences />
  <style>
    <style-rule element='all'>
      <format attr='font-family' value='Trebuchet MS' />
    </style-rule>
  </style>
  <datasources>
{fontes}
  </datasources>
  <worksheets>
{planilhas()}
  </worksheets>
  <dashboards>
{paineis}
  </dashboards>
  <windows>
{janelas()}
  </windows>
</workbook>
"""
    saida = AQUI / ("vasco-fashion-en.twb" if EN else "vasco-moda.twb")
    saida.write_text(xml, encoding="utf-8")
    print(f"gravado: {saida}")


if __name__ == "__main__":
    for cod in (sys.argv[1:] or ["pt", "en"]):
        configurar(cod)
        gerar()
