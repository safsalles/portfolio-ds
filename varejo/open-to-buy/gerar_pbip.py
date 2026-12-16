"""Gera o projeto Power BI (PBIP) do open to buy: modelo em TMDL e páginas em PBIR, lendo os CSV de data/.

Uso: python gerar_pbip.py             (com o Power BI Desktop fechado)
     python gerar_pbip.py --publicar  (grava um caminho genérico em PastaDados, para versionar)
Rode antes `py src/rodar_tudo.py`, que cria as tabelas painel_*.csv.
"""
import json
import shutil
import sys
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PBI = RAIZ / "powerbi"
NOME = "open-to-buy"
SM = PBI / f"{NOME}.SemanticModel"
RP = PBI / f"{NOME}.Report"
PORTFOLIO = RAIZ.parents[1]
MARCA = PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "mercados" / "logo-512.png"
TEMA = "tema-vasco.json"
TEMA_ARQ = PORTFOLIO / "auxiliar" / "padrao-paineis" / "powerbi" / TEMA
BASE_TEMA = (PORTFOLIO / "varejo" / "gestao-estoque-varejo" / "powerbi" / "gestao-estoque-varejo.Report"
             / "StaticResources" / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU10.json")
NS = uuid.UUID("5f1d2c80-0000-4000-8000-00000000b002")
TITULO, CORPO = "Georgia", "Trebuchet MS"   # padrão: auxiliar/padrao-paineis/PADRAO.md
RAIO = 20


def uid(*partes) -> str:
    return str(uuid.uuid5(NS, "/".join(partes)))


# ---------------------------------------------------------------- modelo
T, I, N, D, B = "text", "int", "num", "date", "bool"
TIPO_TMDL = {T: ("string", None), I: ("int64", "0"), N: ("double", None), D: ("dateTime", "dd/mm/yyyy"),
             B: ("boolean", None)}
TIPO_M = {T: "type text", I: "Int64.Type", N: "type number", D: "type date", B: "type logical"}

ORC, COMP = "SUM ( fato_categoria[orcamento] )", "SUM ( fato_categoria[comprado] )"
# Formato que começa com "=" é dinâmico: o texto que aparece vem de uma expressão DAX.
TEXTO = lambda dax: f'= """" & {dax} & """"'
MI = lambda m: TEXTO(f'"US$ " & FORMAT ( {m} / 1000000, "0.00" ) & " mi"')

RES = json.loads((RAIZ / "data" / "resultados.json").read_text(encoding="utf-8"))
ESCOLHIDO = RES["previsao"]["modelo_escolhido"]
CELULAS = "SUMMARIZE ( fato_categoria, dim_departamento[dept_id], dim_mes[mes_chegada], dim_mes[nome] )"
DINHEIRO = lambda v: (f'"US$ " & IF ( ABS ( {v} ) >= 1000000, FORMAT ( ABS ( {v} ) / 1000000, "0.00" ) & " mi", '
                      f'FORMAT ( ABS ( {v} ) / 1000, "#,0" ) & " mil" )')


def cenario(col: str) -> str:
    """Soma de uma estimativa por vez: sem nada marcado vale a principal, senão as duas somariam em dobro."""
    return ('VAR e = SELECTEDVALUE ( fato_cenarios[estimativa], "Principal" ) '
            f'RETURN CALCULATE ( SUM ( fato_cenarios[{col}] ), fato_cenarios[estimativa] = e )')


SEM_PRECO = "REMOVEFILTERS ( fato_cenarios[preco], fato_cenarios[ordem] )"
PRECO_SEL = 'SELECTEDVALUE ( fato_cenarios[preco], "+10%" )'
NO_ATUAL = lambda m: f'CALCULATE ( [{m}], {SEM_PRECO}, fato_cenarios[preco] = "Atual" )'
NO_ESCOLHIDO = lambda m: f"CALCULATE ( [{m}], {SEM_PRECO}, fato_cenarios[preco] = p )"
MUDANCA = lambda m: f"VAR p = {PRECO_SEL} RETURN {NO_ESCOLHIDO(m)} - {NO_ATUAL(m)}"
# rótulo "2,36 (-33%)": valor em milhões e variação contra o preço atual
COM_VARIACAO = lambda m: TEXTO(f'FORMAT ( [{m}] / 1000000, "0.00" ) & IF ( SELECTEDVALUE ( fato_cenarios[preco] ) = "Atual", "", '
                               f'" (" & FORMAT ( DIVIDE ( [{m}], {NO_ATUAL(m)} ) - 1, "+0%;-0%;0%" ) & ")" )')
# o Power BI já põe o "-" no valor negativo, então o texto vai sem sinal
EM_MIL_COM_SINAL = lambda m: TEXTO(f'IF ( [{m}] > 0, "+", "" ) & FORMAT ( ABS ( [{m}] ) / 1000, "#,0" )')
METODO = lambda f, col, grupo: f'CALCULATE ( {f} ( dim_metodo[{col}] ), dim_metodo[grupo] = "{grupo}" )'

TABELAS = {
    "dim_departamento": dict(csv="painel_dim_departamento.csv", cols=[("dept_id", T), ("cat_id", T), ("categoria", T)],
                             medidas=[]),
    "dim_mes": dict(csv="painel_dim_mes.csv", cols=[("mes_chegada", T), ("rotulo", T), ("nome", T)],
                    sort={"rotulo": "mes_chegada", "nome": "mes_chegada"}, medidas=[]),
    "fato_categoria": dict(
        csv="painel_categoria.csv",
        cols=[("cat_id", T), ("dept_id", T), ("mes_chegada", T), ("vendas_previstas", N), ("orcamento", N),
              ("comprado", N), ("saldo", N), ("wape", N), ("alerta_ultimo_mes", B)],
        medidas=[
            ("Orçamento", ORC, MI("[Orçamento]"), "Orçamento de compra (OTB) a custo, do plano calculado."),
            ("Valor comprado", COMP, MI("[Valor comprado]"), "Já comprado, a custo. PEDIDOS FICTÍCIOS: a base não tem pedidos."),
            ("Saldo a comprar", "[Orçamento] - [Valor comprado]", TEXTO(DINHEIRO("[Saldo a comprar]")), "Quanto falta comprar. Negativo = passou do orçamento."),
            ("Pct usado", "DIVIDE ( [Valor comprado], [Orçamento] )", "0%", "Soma do comprado ÷ soma do orçamento."),
            ("Venda prevista", "SUM ( fato_categoria[vendas_previstas] )", TEXTO('FORMAT ( [Venda prevista] / 1000000, "0.00" ) & " mi un"'), "Vendas previstas, em unidades, no mês de chegada."),
            ("Erro histórico", "MAX ( fato_categoria[wape] )", "0.0%", "WAPE do modelo escolhido no departamento, no teste de origem móvel."),
            ("Comprado no orçamento", f"SUMX ( {CELULAS}, MIN ( [Valor comprado], [Orçamento] ) )", MI("[Comprado no orçamento]"),
             "Parte preta das barras: comprado até o limite do orçamento de cada departamento."),
            ("Falta comprar", f"SUMX ( {CELULAS}, MAX ( [Orçamento] - [Valor comprado], 0 ) )", MI("[Falta comprar]"), "Parte cinza das barras: o que falta em cada departamento."),
            ("Acima do orçamento", f"SUMX ( {CELULAS}, MAX ( [Valor comprado] - [Orçamento], 0 ) )", MI("[Acima do orçamento]"), "Parte vermelha das barras: comprado além do orçamento."),
            ("Rótulo do saldo", "IF ( NOT ISBLANK ( [Orçamento] ), 1 )", TEXTO('FORMAT ( [Saldo a comprar] / 1000, "#,0" )'),
             "Coluna de números ao lado das barras: saldo em US$ mil."),
            ("Rótulo do percentual", "IF ( NOT ISBLANK ( [Orçamento] ), 1 )", TEXTO('FORMAT ( [Pct usado], "0%" )'),
             "Coluna de números ao lado das barras: % do orçamento comprado."),
            ("Topo do mês", "[Orçamento]", TEXTO('FORMAT ( [Pct usado], "0%" ) & " de " & FORMAT ( [Orçamento] / 1000000, "0.00" )'),
             "Rótulo em cima das colunas: % comprado e orçamento em US$ mi."),
            ("Teto dos meses", "1.15 * MAXX ( VALUES ( dim_mes[mes_chegada] ), MAX ( [Orçamento], [Valor comprado] ) )", "#,0",
             "Fim do eixo: colunas e linha na mesma escala, com folga para o rótulo."),
            ("Cor do saldo", 'IF ( [Saldo a comprar] < 0, "#D62828", "#111111" )', None, "Vermelho quando passou do orçamento."),
            ("Texto do percentual", 'FORMAT ( [Pct usado], "0%" ) & " do orçamento já comprado"', None, "Legenda da barra de progresso."),
            ("Título da categoria",
             'VAR s = [Saldo a comprar] VAR quando = IF ( HASONEVALUE ( dim_mes[nome] ), VALUES ( dim_mes[nome] ), "os 3 meses" ) '
             f'VAR v = {DINHEIRO("s")} '
             'RETURN IF ( s >= 0, "Faltam " & v & " para fechar " & quando, "Compra passou " & v & " do orçamento de " & quando )',
             None, "Resposta da página, que acompanha os filtros."),
            ("Título do resumo",
             f'VAR s = [Saldo a comprar] VAR v = {DINHEIRO("s")} RETURN IF ( s >= 0, "Faltam " & v & " para comprar nos próximos 3 meses", '
             '"A compra passou " & v & " do orçamento dos 3 meses" )', None, "Resposta da página Resumo."),
            ("Aviso de estouro",
             f'VAR d = FILTER ( {CELULAS}, [Saldo a comprar] < 0 ) VAR n = COUNTROWS ( d ) '
             'VAR q = " em US$ " & FORMAT ( [Acima do orçamento] / 1000, "#,0" ) & " mil" RETURN SWITCH ( TRUE (), '
             'n = 1, MAXX ( d, dim_departamento[dept_id] & " passou do orçamento de " & dim_mes[nome] ) & q, '
             'n > 1, CONCATENATEX ( d, dim_departamento[dept_id] & " (" & dim_mes[nome] & ")", ", " ) & " passaram do orçamento" & q, '
             '"Nenhum departamento passou do orçamento" )',
             None, "Quem passou do orçamento e em quanto."),
            ("Cor do aviso", 'IF ( [Acima do orçamento] > 0, "#D62828", "#4A4745" )', None, "Vermelho só quando há estouro."),
        ]),
    "fato_serie": dict(
        csv="painel_serie.csv", cols=[("cat_id", T), ("dept_id", T), ("mes", D), ("rotulo", T), ("real", N), ("previsto", N), ("alerta", I)],
        sort={"rotulo": "mes"},
        medidas=[("Venda real", "SUM ( fato_serie[real] )", "#,0,", "Unidades vendidas de verdade, em milhares."),
                 ("Previsão do modelo", "SUM ( fato_serie[previsto] )", "#,0,", "Previsão feita com 1 mês de antecedência; "
                  "os 3 últimos meses são a previsão para frente."),
                 ("Previsão à frente", "IF ( ISBLANK ( [Venda real] ), [Previsão do modelo] )", "#,0,",
                  "Só os meses ainda sem venda real: serve para mostrar o rótulo deles."),
                 ("Teto da série", "1.15 * MAXX ( VALUES ( fato_serie[mes] ), MAX ( [Venda real], [Previsão do modelo] ) )", "#,0",
                  "Fim do eixo: barras e linha na mesma escala, com folga para o rótulo."),
                 ("Erro da previsão", "DIVIDE ( SUMX ( FILTER ( fato_serie, NOT ISBLANK ( fato_serie[real] ) ), "
                  "ABS ( fato_serie[real] - fato_serie[previsto] ) ), [Venda real] )", "0.0%",
                  "WAPE: soma dos erros, sem sinal, dividida pela venda real. Previsão feita 1 mês antes."),
                 ("Previsões conferidas", "COUNT ( fato_serie[real] )", "#,0", "Uma por departamento e mês já encerrado."),
                 ("Alertas de erro", "SUM ( fato_serie[alerta] ) + 0", "#,0", "Erro acima do dobro do erro normal do departamento."),
                 ("Meses com alerta", "COUNTROWS ( FILTER ( VALUES ( fato_serie[mes] ), [Alertas de erro] > 0 ) ) + 0", "#,0",
                  "Meses com pelo menos um alerta."),
                 ("Rótulo dos alertas", "IF ( NOT ISBLANK ( [Venda real] ), 1 )", TEXTO('FORMAT ( [Alertas de erro], "0" )'),
                  "Coluna de números ao lado das barras."),
                 ("Cor do erro", 'IF ( [Alertas de erro] > 0, "#D62828", "#C9C5C1" )', None, "Vermelho no mês com alerta."),
                 ("Título da confiança", '"A previsão de 1 mês erra em média " & FORMAT ( [Erro da previsão], "0.0%" )', None,
                  "Resposta da página Confiança."),
                 ("Aviso da confiança", 'VAR n = [Alertas de erro] RETURN IF ( n = 0, "Nenhum alerta", n & IF ( n = 1, " alerta", " alertas" ) ) '
                  '& " em " & [Previsões conferidas] & " previsões (alerta = erro acima do dobro do normal)"', None, "Resumo dos alertas."),
                 ]),
    "fato_cenarios": dict(
        csv="painel_cenarios.csv",
        cols=[("cat_id", T), ("dept_id", T), ("mes_chegada", T), ("estimativa", T), ("preco", T), ("ordem", I),
              ("vendas_previstas", N), ("receita", N), ("margem", N), ("orcamento", N)],
        sort={"preco": "ordem"},
        medidas=[
            ("Venda do cenário", cenario("vendas_previstas"), COM_VARIACAO("Venda do cenário"), "Unidades previstas no preço simulado."),
            ("Receita do cenário", cenario("receita"), COM_VARIACAO("Receita do cenário"), "Venda prevista x preço simulado."),
            ("Margem do cenário", cenario("margem"), COM_VARIACAO("Margem do cenário"), "Receita menos custo. A margem de cada categoria é premissa."),
            ("Compra do cenário", cenario("orcamento"), COM_VARIACAO("Compra do cenário"), "Orçamento de compra (OTB) a custo no preço simulado."),
            ("Margem prevista", NO_ATUAL("Margem do cenário"), MI("[Margem prevista]"), "Margem no preço atual."),
            ("Mudança na margem", MUDANCA("Margem do cenário"), EM_MIL_COM_SINAL("Mudança na margem"), "Contra o preço atual, em US$ mil."),
            ("Mudança na compra", MUDANCA("Compra do cenário"), EM_MIL_COM_SINAL("Mudança na compra"), "Contra o preço atual, em US$ mil."),
            ("Fim da margem", "1.2 * MAX ( 0, MAXX ( VALUES ( dim_departamento[dept_id] ), [Mudança na margem] ) )", "#,0", "Fim do eixo, com folga para o rótulo."),
            ("Início da margem", "1.2 * MIN ( 0, MINX ( VALUES ( dim_departamento[dept_id] ), [Mudança na margem] ) )", "#,0", "Início do eixo, com folga para o rótulo."),
            ("Fim da compra", "1.2 * MAX ( 0, MAXX ( VALUES ( dim_departamento[dept_id] ), [Mudança na compra] ) )", "#,0", "Fim do eixo, com folga para o rótulo."),
            ("Início da compra", "1.2 * MIN ( 0, MINX ( VALUES ( dim_departamento[dept_id] ), [Mudança na compra] ) )", "#,0", "Início do eixo, com folga para o rótulo."),
            ("Mudança na venda", f'VAR p = {PRECO_SEL} RETURN DIVIDE ( {NO_ESCOLHIDO("Venda do cenário")}, {NO_ATUAL("Venda do cenário")} ) - 1',
             "0.0%", "Variação das unidades contra o preço atual."),
            ("Cor do preço", 'IF ( SELECTEDVALUE ( fato_cenarios[preco] ) = "Atual", "#111111", "#C9C5C1" )', None, "Preço atual em preto."),
            ("Título dos cenários", f'VAR m = [Mudança na margem] RETURN "Preço " & {PRECO_SEL} & ": a margem " & IF ( m >= 0, "sobe ", "cai " ) '
             f'& {DINHEIRO("m")}', None, "Resposta da página Cenários."),
            ("Aviso dos cenários", 'VAR c = [Mudança na compra] VAR v = [Mudança na venda] RETURN "O orçamento de compra " '
             f'& IF ( c >= 0, "sobe ", "cai " ) & {DINHEIRO("c")} & " e a venda " & IF ( v >= 0, "sobe ", "cai " ) '
             '& FORMAT ( ABS ( v ), "0.0%" ) & " em unidades"', None, "Efeito na compra e na venda."),
        ]),
    "dim_metodo": dict(
        csv="painel_dim_metodo.csv",
        cols=[("modelo", T), ("nome", T), ("grupo", T), ("erro", N), ("capital", N), ("sem_atingir", I)],
        medidas=[
            ("Erro do método", "SUM ( dim_metodo[erro] )", "0.0%", "WAPE no teste inteiro (horizontes de 1 a 3 meses)."),
            ("Capital do método", "SUM ( dim_metodo[capital] )",
             TEXTO('FORMAT ( [Capital do método] / 1000, "#,0" ) & IF ( SUM ( dim_metodo[sem_atingir] ) > 0, " *", "" )'),
             "Capital médio em estoque para atender 98% da demanda. O asterisco marca quem não atinge em algum departamento."),
            ("Cor do método", 'SWITCH ( SELECTEDVALUE ( dim_metodo[grupo] ), "escolhido", "#111111", "ml", "#8A8683", "#C9C5C1" )', None,
             "Preto no escolhido, cinza escuro no ML."),
            ("Título dos métodos", f'IF ( {METODO("MIN", "erro", "ml")} > {METODO("MIN", "erro", "escolhido")}, '
             '"Testamos machine learning, e o método simples errou menos", "Machine learning errou menos que o método escolhido" )', None,
             "Resposta da página Métodos."),
            ("Aviso dos métodos", f'VAR c = {METODO("MIN", "capital", "escolhido")} RETURN "Os dois de machine learning erram " '
             f'& FORMAT ( {METODO("MIN", "erro", "ml")}, "0.0%" ) & " e " & FORMAT ( {METODO("MAX", "erro", "ml")}, "0.0%" ) & ", contra " '
             f'& FORMAT ( {METODO("MIN", "erro", "escolhido")}, "0.0%" ) & " do escolhido, e prendem de " '
             f'& FORMAT ( {METODO("MIN", "capital", "ml")} / c - 1, "0%" ) & " a " & FORMAT ( {METODO("MAX", "capital", "ml")} / c - 1, "0%" ) '
             '& " mais capital em estoque"', None, "Números da resposta."),
        ]),
    "fato_metodos": dict(
        csv="painel_metodos.csv",
        cols=[("modelo", T), ("tipo", T), ("dept_id", T), ("wape", N), ("capital_medio", N), ("cobertura", N), ("atingiu", B)],
        medidas=[("Erro do escolhido", f'CALCULATE ( MIN ( fato_metodos[wape] ), fato_metodos[modelo] = "{ESCOLHIDO}" )', "0.0%",
                  "WAPE do método escolhido."),
                 ("Erro do melhor ML", 'CALCULATE ( MIN ( fato_metodos[wape] ), fato_metodos[tipo] = "ml" )', "0.0%",
                  "Menor WAPE entre os dois modelos de ML.")]),
    "fato_horizonte": dict(
        csv="painel_horizonte.csv", cols=[("modelo", T), ("h", I), ("rotulo", T), ("wape", N)], sort={"rotulo": "h"},
        medidas=[("Erro por antecedência", f'CALCULATE ( MIN ( fato_horizonte[wape] ), fato_horizonte[modelo] = "{ESCOLHIDO}" )', "0.0%",
                  "WAPE do método escolhido, por meses de antecedência.")]),
}
RELACOES = [("fato_categoria", "dept_id", "dim_departamento", "dept_id"),
            ("fato_categoria", "mes_chegada", "dim_mes", "mes_chegada"),
            ("fato_serie", "dept_id", "dim_departamento", "dept_id"),
            ("fato_cenarios", "dept_id", "dim_departamento", "dept_id"),
            ("fato_cenarios", "mes_chegada", "dim_mes", "mes_chegada"),
            ("fato_metodos", "dept_id", "dim_departamento", "dept_id")]
CATEGORIAS = ["FOODS", "HOBBIES", "HOUSEHOLD"]   # uma função de acesso por responsável
TABELA_DA_MEDIDA = {m[0]: nome for nome, tab in TABELAS.items() for m in tab["medidas"]}


def texto_tmdl(v: str) -> str:
    """No TMDL, texto que começa e termina com aspas vai entre aspas, com as de dentro dobradas."""
    return '"' + v.replace('"', '""') + '"' if v[0] == v[-1] == '"' else v


def m_tabela(t: dict) -> str:
    tipos = ", ".join(f'{{"{c}", {TIPO_M[k]}}}' for c, k in t["cols"])
    linhas = ["let", f'    Fonte = Csv.Document(File.Contents(PastaDados & "{t["csv"]}"),',
              '        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
              "    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),",
              f'    Tipos = Table.TransformColumnTypes(Cabecalho, {{{tipos}}}, "en-US")', "in", "    Tipos"]
    return "\n".join("\t\t\t\t" + l for l in linhas)


def tmdl_tabela(nome: str, t: dict) -> str:
    out = [f"table {nome}", f"\tlineageTag: {uid(nome)}", ""]
    for c, k in t["cols"]:
        tipo, fmt = TIPO_TMDL[k]
        if c in ("orcamento", "comprado", "saldo"):
            fmt = '"US$ "#,0'
        elif c in ("vendas_previstas", "real", "previsto"):
            fmt = "#,0"
        elif c == "wape":
            fmt = "0.0%"
        out += [f"\tcolumn {c}", f"\t\tdataType: {tipo}"]
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out += [f"\t\tlineageTag: {uid(nome, c)}",
                f"\t\tsummarizeBy: {'sum' if k in (I, N) else 'none'}", f"\t\tsourceColumn: {c}"]
        if c in t.get("sort", {}):
            out.append(f"\t\tsortByColumn: {t['sort'][c]}")
        if k == D:
            out += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
        out.append("")
    for nm, dax, fmt, desc in t["medidas"]:
        out.append(f"\t/// {desc}")
        q = f"'{nm}'" if any(ch in nm for ch in " ()%×") else nm
        out.append(f"\tmeasure {q} = {dax}")
        if fmt and not fmt.startswith("="):
            out.append(f"\t\tformatString: {texto_tmdl(fmt)}")
        out += [f"\t\tlineageTag: {uid(nome, nm)}", ""]
        if fmt and fmt.startswith("="):
            out += [f"\t\tformatStringDefinition {fmt}", ""]
    out += [f"\tpartition {nome} = m", "\t\tmode: import", "\t\tsource =", m_tabela(t), "",
            "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(out)


def escrever(caminho: Path, texto: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8", newline="\n")


def gerar_modelo() -> None:
    d = SM / "definition"
    escrever(SM / "definition.pbism", json.dumps({"version": "4.2", "settings": {}}, indent=2))
    escrever(SM / ".platform", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NOME},
        "config": {"version": "2.0", "logicalId": uid("sm")}}, indent=2))
    escrever(d / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n")
    refs = "\n".join(f"ref table {n}" for n in TABELAS)
    escrever(d / "model.tmdl",
             "model Model\n\tculture: pt-BR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: pt-BR\n"
             "\tvalueFilterBehavior: independent\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
             'annotation PBI_QueryOrder = ["PastaDados",' + ",".join(f'"{n}"' for n in TABELAS) + "]\n\n"
             'annotation PBI_ProTooling = ["DevMode","MCP-PBIModeling"]\n\n' + refs + "\n\n"
             + "\n".join(f"ref role {c}" for c in CATEGORIAS) + "\n")
    pasta = (r"C:\caminho\para\open-to-buy\data" if "--publicar" in sys.argv else str(RAIZ / "data")) + "\\"
    escrever(d / "expressions.tmdl",
             f'expression PastaDados = "{pasta}"\n\tlineageTag: {uid("PastaDados")}\n\n'
             "\tannotation PBI_NavigationStepName = Navegação\n\n\tannotation PBI_ResultType = Text\n")
    rel = []
    for de, cde, para, cpara in RELACOES:
        rel += [f"relationship {uid(de, cde, para, cpara)}", f"\tfromColumn: {de}.{cde}", f"\ttoColumn: {para}.{cpara}", ""]
    escrever(d / "relationships.tmdl", "\n".join(rel))
    for c in CATEGORIAS:
        escrever(d / "roles" / f"{c}.tmdl", f'role {c}\n\tmodelPermission: read\n\n'
                 f'\ttablePermission dim_departamento = dim_departamento[cat_id] = "{c}"\n')
    for nome, t in TABELAS.items():
        escrever(d / "tables" / f"{nome}.tmdl", tmdl_tabela(nome, t))


# ---------------------------------------------------------------- relatório
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def cor(hexa):
    return {"solid": {"color": lit(f"'{hexa}'")}}


def campo(tipo, entidade, prop):
    return {tipo: {"Expression": {"SourceRef": {"Entity": entidade}}, "Property": prop}}


def proj(tipo, entidade, prop, nome=None, ativo=False):
    p = {"field": campo(tipo, entidade, prop), "queryRef": f"{entidade}.{prop}", "nativeQueryRef": nome or prop}
    if nome:
        p["displayName"] = nome
    if ativo:
        p["active"] = True
    return p


def C(e, p, n=None, a=False):
    return proj("Column", e, p, n, a)


def M(e, p, n=None):
    return proj("Measure", e, p, n)


def arredondado(cor_):
    """Fundo liso com canto arredondado: o Power BI só arredonda com a borda ligada, então ela tem a cor do fundo."""
    return {"background": [{"properties": {"show": lit("true"), "color": cor(cor_), "transparency": lit("0D")}}],
            "border": [{"properties": {"show": lit("true"), "color": cor(cor_), "radius": lit(f"{RAIO}D")}}]}


def titulo(texto):
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{texto}'"), "fontSize": lit("14D"),
                                      "bold": lit("false"), "fontColor": cor("#111111"),
                                      "fontFamily": lit(f"'{TITULO}'")}}],
            "subTitle": [{"properties": {"show": lit("false")}}],
            **arredondado("#FFFFFF"),
            "padding": [{"properties": {"top": lit("12D"), "bottom": lit("12D"), "left": lit("16D"),
                                        "right": lit("16D")}}]}


SEM_CAIXA = {"title": [{"properties": {"show": lit("false")}}], "background": [{"properties": {"show": lit("false")}}],
             "border": [{"properties": {"show": lit("false")}}]}


class Pagina:
    def __init__(self, pid, nome):
        self.pid, self.nome, self.visuais, self.z, self.z_fundo = pid, nome, [], 1000, 0
        self.sem_filtro = []   # pares (origem, destino) sem filtro cruzado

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

    def texto(self, nome, x, y, w, h, texto, pt=14, negrito=False, cor_="#111111", fonte=CORPO):
        estilo = {"fontSize": f"{pt}pt", "color": cor_, "fontFamily": fonte}
        if negrito:
            estilo["fontWeight"] = "bold"
        self.add(nome, x, y, w, h, {"visualType": "textbox", "objects": {"general": [{"properties": {
            "paragraphs": [{"textRuns": [{"value": texto, "textStyle": estilo}]}]}}]},
            "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def numero(self, nome, x, y, w, h, entidade, medida, pt, rotulo=None, cor_="#FFFFFF", fonte=CORPO, negrito=False,
               cor_medida=None, cor_rotulo="#C9C5C1"):
        """Número ou frase alinhado à esquerda, sem caixa, com rótulo em cima (cartão novo do Power BI)."""
        sel = {"selector": {"id": "default"}}
        cor_v = {"solid": {"color": {"expr": campo("Measure", entidade, cor_medida)}}} if cor_medida else cor(cor_)
        some = lambda: [{"properties": {"show": lit("false")}}, {"properties": {"show": lit("false"), "transparency": lit("100D")}, **sel}]
        zero = {"paddingUniform": lit("0L"), "paddingSelection": lit("'Custom'"), **{f"{k}Margin": lit("0L") for k in ("left", "right", "top", "bottom")}}
        return self.add(nome, x, y, w, h, {"visualType": "cardVisual", "query": {"queryState": {"Data": {"projections": [
            M(entidade, medida, rotulo or medida)]}}},
            "objects": {"value": [{"properties": {"fontSize": lit(f"{pt}D"), "fontColor": cor_v, "fontFamily": lit(f"'{fonte}'"),
                                                  "bold": lit(str(negrito).lower()), "horizontalAlignment": lit("'left'"),
                                                  "labelDisplayUnits": lit("1D")}, **sel}],
                        "label": [{"properties": {"show": lit(str(bool(rotulo)).lower()), "fontSize": lit("18D"),
                                                  "fontColor": cor(cor_rotulo), "fontFamily": lit(f"'{CORPO}'"),
                                                  "horizontalAlignment": lit("'left'"), "position": lit("'aboveValue'")}, **sel}],
                        "fillCustom": some(), "outline": some(), "borderCustom": some(), "shadowCustom": some(),
                        "padding": [{"properties": zero, **sel}]},
            "visualContainerObjects": {**SEM_CAIXA, "padding": [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]},
            "drillFilterOtherVisuals": True})

    def legenda(self, nome, x, y, w, itens, pt=15):
        """Legenda em texto: quadradinho colorido e nome, na ordem dada."""
        runs = []
        for hexa, txt in itens:
            runs += [{"value": "■ ", "textStyle": {"fontSize": f"{pt}pt", "color": hexa, "fontFamily": CORPO}},
                     {"value": txt + "     ", "textStyle": {"fontSize": f"{pt}pt", "color": "#4A4745", "fontFamily": CORPO}}]
        self.add(nome, x, y, w, 40, {"visualType": "textbox", "objects": {"general": [{"properties": {
            "paragraphs": [{"textRuns": runs}]}}]}, "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def barras(self, nome, tipo, x, y, w, h, categoria, medidas, cores, rotulos=None, ordem=None, eixo="#111111", pt=16,
               folga=25, fim=None, linhas=(), cores_linha=(), linha_visivel=True, cor_ponto=None, limites=None, crescente=False):
        """Barras empilhadas ou combinação com linhas, sem eixo de valor, sem legenda e sem caixa.

        rotulos = {medida: (posição, cor ou medida de cor, pt)}; o que não está ali fica sem rótulo.
        """
        rotulos = rotulos or {}
        todas = list(medidas) + list(linhas)
        lab = [{"properties": {"show": lit(str(bool(rotulos)).lower()), "labelDisplayUnits": lit("1D"),
                               "fontFamily": lit(f"'{CORPO}'"), "fontSize": lit(f"{pt}D")}}]
        if len(todas) == 1 and rotulos:   # série única: a cor do rótulo só vale no item sem seletor
            unica = next(iter(rotulos.values()))[1]
            if unica.startswith("#"):
                lab[0]["properties"]["color"] = cor(unica)
        for m in todas:
            sel = {"selector": {"metadata": m["queryRef"]}}
            r = rotulos.get(m["queryRef"].split(".", 1)[1])
            if not r:
                lab.append({"properties": {"showSeries": lit("false")}, **sel})
                continue
            pos, cor_r, tam = r
            props = {"showSeries": lit("true"), "labelPosition": lit(f"'{pos}'"), "fontSize": lit(f"{tam}D"), "labelOverflow": lit("true"), "enableBackground": lit("false")}
            if cor_r.startswith("#"):
                props["color"] = cor(cor_r)
            lab.append({"properties": props, **sel})
            if not cor_r.startswith("#"):
                lab.append({"properties": {**props, "color": {"solid": {"color": {"expr": campo("Measure", TABELA_DA_MEDIDA[cor_r], cor_r)}}}},
                            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": m["queryRef"]}})
        eixo_v = {"show": lit("false"), "showAxisTitle": lit("false"), "gridlineShow": lit("false"), "start": lit("0D")}
        if limites:   # medidas com o início e o fim do eixo, para barras que podem ser negativas
            eixo_v["start"], eixo_v["end"] = ({"expr": campo("Measure", TABELA_DA_MEDIDA[m], m)} for m in limites)
        if linhas:
            eixo_v |= {"secShow": lit("false"), "secStart": lit("0D")}
        if isinstance(fim, tuple):   # (tabela, medida): os dois eixos terminam no mesmo valor
            eixo_v["end"] = eixo_v["secEnd"] = {"expr": campo("Measure", *fim)}
        elif fim:
            eixo_v["end"] = lit(f"{fim}D")
        objs = {"labels": lab, "legend": [{"properties": {"show": lit("false")}}], "valueAxis": [{"properties": eixo_v}],
                "categoryAxis": [{"properties": {"show": lit(str(bool(eixo)).lower()), "showAxisTitle": lit("false"),
                                                 "fontSize": lit(f"{pt}D"), "labelColor": cor(eixo or "#111111"),
                                                 "fontFamily": lit(f"'{CORPO}'"), "innerPadding": lit(f"{folga}L"), "preferredCategoryWidth": lit("20D"),
                                                 "gridlineShow": lit("false")}}],
                "general": [{"properties": {"responsive": lit("false")}}],
                "dataPoint": [{"properties": {"defaultColor": cor(cores[0]), "showAllDataPoints": lit("false")}}] +
                             [{"properties": {"fill": cor(c)}, "selector": {"metadata": m["queryRef"]}}
                              for m, c in zip(todas, list(cores) + list(cores_linha))]}
        if cor_ponto:   # cor de cada barra vem de uma medida
            objs["dataPoint"].append({"properties": {"fill": {"solid": {"color": {"expr": campo("Measure", TABELA_DA_MEDIDA[cor_ponto], cor_ponto)}}}},
                                      "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}})
        if linhas:
            objs["lineStyles"] = [{"properties": {"lineChartType": lit("'smooth'"), "strokeWidth": lit("4L"), "strokeShow": lit(str(linha_visivel).lower()), "showMarker": lit("false")}}]
        qs = {"Y": {"projections": list(medidas)}}
        if categoria:
            qs["Category"] = {"projections": [categoria]}
        if linhas:
            qs["Y2"] = {"projections": list(linhas)}
        q = {"queryState": qs}
        if ordem:
            if ordem["queryRef"] not in [m["queryRef"] for m in todas] + [categoria["queryRef"]]:
                qs["Tooltips"] = {"projections": [ordem]}
            q["sortDefinition"] = {"sort": [{"field": ordem["field"], "direction": "Descending" if "Measure" in ordem["field"] and not crescente else "Ascending"}]}
        return self.add(nome, x, y, w, h, {"visualType": tipo, "query": q, "objects": objs,
                                           "visualContainerObjects": {**SEM_CAIXA, "padding": [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]},
                                           "drillFilterOtherVisuals": True})

    def botoes(self, nome, x, y, w, h, entidade, coluna, n, marcado=None, sinc=None, sem=None):
        """Filtro em botões arredondados: preto quando marcado.

        sinc = grupo que leva a escolha de uma página para a outra; sem = valor que não vira botão.
        """
        extra = None
        if sem:
            extra = {"filterConfig": {"filters": [{"name": uid(self.pid, nome).replace("-", "")[:20], "field": campo("Column", entidade, coluna),
                "type": "Categorical", "filter": {"Version": 2, "From": [{"Name": "d", "Entity": entidade, "Type": 0}],
                "Where": [{"Condition": {"Not": {"Expression": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}},
                           "Property": coluna}}], "Values": [[{"Literal": {"Value": f"'{sem}'"}}]]}}}}}]}}]}}
        est = lambda k, **pr: {"properties": pr, "selector": {"id": k}}
        geral = {}
        if marcado:
            geral = {"general": [{"properties": {"filter": {"filter": {"Version": 2, "From": [{"Name": "d", "Entity": entidade, "Type": 0}],
                "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": coluna}}],
                                               "Values": [[{"Literal": {"Value": f"'{marcado}'"}}]]}}}]}}}}]}
        fundo = lambda c: {"show": lit("true"), "fillColor": cor(c), "transparency": lit("0D")}
        fonte_ = lambda c: {"fontColor": cor(c), "fontSize": lit("16D"), "fontFamily": lit(f"'{CORPO}'"), "horizontalAlignment": lit("'center'")}
        return self.add(nome, x, y, w, h, {"visualType": "advancedSlicerVisual", "query": {"queryState": {"Values": {"projections": [
            C(entidade, coluna, None, True)]}}},
            "objects": {**geral,
                        "layout": [{"properties": {"columnCount": lit(f"{n}L"), "rowCount": lit("1L"), "maxTiles": lit(f"{n}L"), "cellPadding": lit("8L")}}],
                        "shapeCustomRectangle": [est("default", tileShape=lit("'rectangleRoundedByPixel'"), rectangleRoundedCurve=lit("24L"))],
                        "fillCustom": [est("default", **fundo("#FFFFFF")), est("selection:selected", **fundo("#111111"))],
                        "outline": [est("default", show=lit("false")), est("selection:selected", show=lit("false"))],
                        "selectionIcon": [est("default", show=lit("false"))],
                        "value": [est("default", **fonte_("#111111")), est("selection:selected", **fonte_("#FFFFFF"))],
                        "label": [est("default", show=lit("false"))]},
            "visualContainerObjects": {**SEM_CAIXA, "padding": [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]},
            "drillFilterOtherVisuals": True,
            **({"syncGroup": {"groupName": sinc, "fieldChanges": True, "filterChanges": True}} if sinc else {})}, extra)

    def paragrafos(self, nome, x, y, w, h, itens, pt=16):
        estilo = {"fontSize": f"{pt}pt", "color": "#111111", "fontFamily": CORPO}
        vazio = {"textRuns": [{"value": " ", "textStyle": {**estilo, "fontSize": "12pt"}}]}
        ps = []
        for i in itens:
            ps += [{"textRuns": [{"value": i, "textStyle": estilo}]}, vazio]
        self.add(nome, x, y, w, h, {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": ps[:-1]}}]},
                                    "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def cabecalho(self, medida_titulo, medida_aviso, w=1120, cor_aviso=None):
        self.numero("titulo", 32, 112, w, 60, TABELA_DA_MEDIDA[medida_titulo], medida_titulo, 30, cor_="#111111", fonte=TITULO)
        self.numero("aviso", 32, 172, w, 44, TABELA_DA_MEDIDA[medida_aviso], medida_aviso, 19, cor_="#4A4745", cor_medida=cor_aviso)

    def cartao(self, nome, x, y, w, h, titulo_):
        self.bloco(nome, x, y, w, h)
        self.texto(f"t_{nome}", x + 20, y + 12, w - 32, 48, titulo_, 20, fonte=TITULO)

    def coluna(self, destaque, rotulo, itens, legenda=None, barra=None, texto=None):
        """Coluna da esquerda: cartão branco com o número principal e cartão preto com os demais."""
        self.bloco("dest", 32, 232, 400, 256)
        self.numero("dest", 64, 256, 352, 124, TABELA_DA_MEDIDA[destaque], destaque, 44, rotulo, cor_="#111111", negrito=True,
                    cor_rotulo="#4A4745")
        if barra:
            self.barras("progr", "hundredPercentStackedBarChart", 64, 362, 336, 100, None,
                        [M(TABELA_DA_MEDIDA[m], m) for m in barra], ["#111111", "#C9C5C1"], folga=10, eixo=None)
            self.numero("leg", 64, 440, 352, 40, TABELA_DA_MEDIDA[legenda], legenda, 16, cor_="#4A4745")
        if texto:
            self.texto("leg", 56, 384, 360, 96, texto, 15, cor_="#4A4745")
        self.bloco("num", 32, 512, 400, 504, "#111111")
        for k, (m, rot) in enumerate(itens):
            y = 512 + 168 * k
            if k:
                self.fio(f"fio{k}", 64, y, 336, 2, "#4A4745")
            self.numero(f"k{k}", 64, y + 28, 352, 110, TABELA_DA_MEDIDA[m], m, 34, rot)

    def numeros_ao_lado(self, nome, x, y, h, eixo, medida, ordem, princ, cor_="#111111"):
        """Barra branca com rótulo: coluna de números alinhada às barras do gráfico vizinho."""
        col = self.barras(nome, "barChart", x, y, 180, h, eixo, [M(TABELA_DA_MEDIDA[medida], medida)], ["#FFFFFF"],
                          {medida: ("InsideEnd", cor_, 17)}, ordem=ordem, eixo="#FFFFFF", fim=1)
        self.sem_filtro.append((princ, col))

    def comprado_e_falta(self, y, h, titulo_, coluna_):
        """Barras comprado x falta x acima, com o saldo e o % em colunas ao lado."""
        f = "fato_categoria"
        self.bloco("dept", 456, y, 1432, h)
        self.texto("t_dept", 476, y + 12, 760, 48, titulo_, 20, fonte=TITULO)
        self.legenda("l_dept", 1230, y + 18, 650, [("#111111", "Comprado"), ("#C9C5C1", "Falta comprar"), ("#D62828", "Acima do orçamento")])
        self.texto("h_saldo", 1524, y + 58, 190, 36, "Falta (US$ mil)", 14, cor_="#4A4745")
        self.texto("h_pct", 1750, y + 58, 130, 36, "% comprado", 14, cor_="#4A4745")
        eixo, orc = C("dim_departamento", coluna_), M(f, "Orçamento")
        princ = self.barras("dept", "barChart", 480, y + 92, 1010, h - 104, eixo,
                            [M(f, "Comprado no orçamento", "Comprado"), M(f, "Falta comprar"), M(f, "Acima do orçamento")],
                            ["#111111", "#C9C5C1", "#D62828"], ordem=orc)
        for nome, x, med in (("n_saldo", 1480, "Rótulo do saldo"), ("n_pct", 1680, "Rótulo do percentual")):
            self.numeros_ao_lado(nome, x, y + 92, h - 104, eixo, med, orc, princ, "Cor do saldo")

    def por_mes(self, x, y, w, h):
        f, mes = "fato_categoria", C("dim_mes", "rotulo", "Mês")
        self.cartao("meses", x, y, w, h, "Comprado por mês (US$ mi)")
        return self.barras("meses", "lineStackedColumnComboChart", x + 20, y + 68, w - 40, h - 76, mes,
                           [M(f, "Comprado no orçamento", "Comprado"), M(f, "Falta comprar"), M(f, "Acima do orçamento")],
                           ["#111111", "#C9C5C1", "#D62828"], {"Topo do mês": ("Above", "#111111", 14)}, ordem=mes,
                           linhas=[M(f, "Topo do mês", "Orçamento")], cores_linha=["#FFFFFF"], linha_visivel=False,
                           fim=(f, "Teto dos meses"))

    def fio(self, nome, x, y, w, h, hexa):
        self.add(nome, x, y, w, h, {"visualType": "shape", "objects": {
            "shape": [{"properties": {"tileShape": lit("'rectangle'")}}],
            "fill": [{"properties": {"show": lit("true")}}, {"properties": {"fillColor": cor(hexa), "transparency": lit("0D")}, "selector": {"id": "default"}}],
            "outline": [{"properties": {"show": lit("false")}}]}, "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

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
        self.faixa(f"bloco{nome}", x, y, w, h, cor_, atras=True, redondo=True)

    def imagem(self, nome, x, y, w, h, arquivo):
        self.add(nome, x, y, w, h, {"visualType": "image", "objects": {"image": [{"properties": {"sourceFile": {
            "image": {"name": lit(f"'{arquivo}'"), "url": {"expr": {"ResourcePackageItem": {
                "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": arquivo}}},
                "scaling": lit("'Fit'")}}}}]}, "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def moldura(self, nota=""):
        """Topo escuro do padrão (visual A): faixa #111111, logo, nome em Georgia e menu claro."""
        self.faixa("topo", 0, 0, 1920, 96, "#111111", atras=True)
        self.imagem("logo_img", 32, 18, 60, 60, "logo-vasco-mercados.png")
        self.texto("marca", 100, 28, 320, 52, "Vasco Mercados", 22, False, "#FFFFFF", fonte=TITULO)
        txt = lambda c, extra=None: {"properties": {"fontColor": cor(c), **(extra or {})}}
        larg = 184 * len(PAGINAS)
        letra = {"fontFamily": lit(f"'{CORPO}'"), "fontSize": lit("17D")}
        self.add("nav", 1888 - larg, 22, larg, 56, {"visualType": "pageNavigator", "objects": {
            "text": [{"properties": {"fontFamily": lit(f"'{CORPO}'"), "fontSize": lit("17D"), "fontColor": cor("#C9C5C1")},
                      "selector": {"id": "default"}},
                     {**txt("#FFFFFF", letra), "selector": {"id": "hover"}},
                     {**txt("#FFFFFF", {**letra, "bold": lit("true")}), "selector": {"id": "selected"}}],
            "fill": [{"properties": {"show": lit("false")}}], "outline": [{"properties": {"show": lit("false")}}],
            "accentBar": [{"properties": {"show": lit("true"), "position": lit("'Bottom'"), "color": cor("#D62828"),
                                          "width": lit("3D")}, "selector": {"id": "selected"}}]},
            "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})
        self.texto("rod", 32, 1040, 1700, 32,
                   "Empresa fictícia. Vendas e preços reais do M5 (Walmart, CC BY 4.0). Estoque, custo, margens e pedidos "
                   "são simulados (pedidos fictícios)." + nota, 13, False, "#4A4745")

    def gravar(self):
        pasta = RP / "definition" / "pages" / self.pid
        escrever(pasta / "page.json", json.dumps({
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
            "name": self.pid, "displayName": self.nome, "displayOption": "FitToPage", "height": 1080, "width": 1920,
            "visualInteractions": [{"source": a, "target": b, "type": "NoFilter"} for a, b in self.sem_filtro]},
            indent=2, ensure_ascii=False))
        for v in self.visuais:
            escrever(pasta / "visuals" / v["name"] / "visual.json", json.dumps(v, indent=2, ensure_ascii=False))


def periodo_da_serie() -> tuple[str, str]:
    import csv
    meses = sorted({r["mes"] for r in csv.DictReader(open(RAIZ / "data" / "painel_serie.csv", encoding="utf-8"))})
    nomes = "jan fev mar abr mai jun jul ago set out nov dez".split()
    return tuple(f"{nomes[int(m[5:7]) - 1]}/{m[2:4]}" for m in (meses[0], meses[-1]))


PRETO, CINZA, MEDIO = "#111111", "#C9C5C1", "#8A8683"
BARRA_COMPRA = ("Comprado no orçamento", "Falta comprar")


def br(v: float, casas: int = 1) -> str:
    return f"{v:.{casas}f}".replace(".", ",")


def pagina_resumo() -> Pagina:
    p = Pagina("p1resumo", "Resumo")
    p.moldura()
    p.cabecalho("Título do resumo", "Aviso de estouro", cor_aviso="Cor do aviso")
    p.botoes("f_cat", 1448, 136, 440, 52, "dim_departamento", "categoria", 3, sinc="categoria")
    p.coluna("Saldo a comprar", "Falta comprar", [("Orçamento", "Orçamento dos 3 meses"), ("Valor comprado", "Comprado (fictício)"),
                                                  ("Margem prevista", "Margem prevista")], "Texto do percentual", BARRA_COMPRA)
    p.comprado_e_falta(232, 330, "Quanto já comprei e quanto falta, por categoria", "categoria")
    p.por_mes(456, 586, 620, 430)
    p.cartao("falta", 1100, 586, 788, 430, "Onde falta comprar, por departamento")
    falta = M("fato_categoria", "Falta comprar")
    p.barras("falta", "barChart", 1120, 650, 740, 354, C("dim_departamento", "dept_id", "Departamento"), [falta], [CINZA],
             {"Falta comprar": ("OutsideEnd", PRETO, 16)}, ordem=falta)
    return p


def pagina_categoria() -> Pagina:
    """Versão A, escolhida (barras em US$, número principal em cartão branco)."""
    p = Pagina("p2categoria", "Categoria")
    p.moldura()
    s = "fato_serie"
    p.cabecalho("Título da categoria", "Aviso de estouro", cor_aviso="Cor do aviso")
    p.botoes("f_cat", 1180, 136, 440, 52, "dim_departamento", "categoria", 3, sinc="categoria")
    mes = p.botoes("f_mes", 1652, 136, 236, 52, "dim_mes", "rotulo", 3, marcado="jun")
    p.coluna("Saldo a comprar", "Falta comprar", [("Orçamento", "Orçamento"), ("Valor comprado", "Comprado (fictício)"),
                                                  ("Venda prevista", "Venda prevista")], "Texto do percentual", BARRA_COMPRA)
    p.comprado_e_falta(232, 400, "Quanto já comprei e quanto falta, por departamento", "dept_id")

    ini, fim = periodo_da_serie()
    p.cartao("serie", 456, 656, 936, 360, f"Venda de {ini} a {fim}, em mil unidades")
    p.legenda("l_serie", 1100, 674, 280, [(CINZA, "Real"), (PRETO, "Previsto")])
    p.barras("serie", "lineClusteredColumnComboChart", 476, 724, 896, 284, C(s, "rotulo", "Mês"), [M(s, "Venda real", "Real")],
             [CINZA], {"Venda real": ("InsideBase", PRETO, 12), "Previsão à frente": ("Above", PRETO, 13)},
             ordem=C(s, "rotulo", "Mês"), pt=13, linhas=[M(s, "Previsão do modelo", "Previsto"), M(s, "Previsão à frente")],
             cores_linha=[PRETO, PRETO], folga=8, fim=(s, "Teto da série"))
    # o gráfico dos 3 meses não obedece ao filtro de mês, senão sobraria uma coluna só
    p.sem_filtro.append((mes, p.por_mes(1416, 656, 472, 360)))
    return p


def pagina_cenarios() -> Pagina:
    p = Pagina("p3cenarios", "Cenários")
    p.moldura(" O cenário supõe que a concorrência não reage.")
    c, dep = "fato_cenarios", C("dim_departamento", "dept_id", "Departamento")
    p.cabecalho("Título dos cenários", "Aviso dos cenários", w=1080)
    p.botoes("f_cat", 1148, 136, 440, 52, "dim_departamento", "categoria", 3, sinc="categoria")
    p.botoes("f_est", 1620, 136, 268, 52, c, "estimativa", 2, marcado="Principal")
    de_cima = []
    for k, (m, tit) in enumerate((("Venda do cenário", "Venda (mi de unidades)"), ("Receita do cenário", "Receita (US$ mi)"),
                                  ("Margem do cenário", "Margem (US$ mi)"), ("Compra do cenário", "Orçamento de compra (US$ mi)"))):
        x = 32 + 470 * k
        p.cartao(f"c{k}", x, 232, 446, 360, tit)
        de_cima.append(p.barras(f"c{k}", "clusteredColumnChart", x + 16, 300, 414, 284, C(c, "preco", "Preço"), [M(c, m)], [CINZA],
                                {m: ("OutsideEnd", PRETO, 15)}, ordem=C(c, "preco", "Preço"), cor_ponto="Cor do preço"))
    p.texto("t_baixo", 24, 614, 640, 48, "O que muda em cada departamento com o preço", 20, fonte=TITULO)
    p.texto("t_rob", 1000, 618, 880, 40, "Robustez: elasticidade medida só nas semanas com 5 unidades ou mais.", 14, cor_="#4A4745")
    preco = p.botoes("f_preco", 680, 608, 240, 52, c, "preco", 2, marcado="+10%", sem="Atual")
    p.sem_filtro += [(preco, g) for g in de_cima]
    for k, (m, tit) in enumerate((("Mudança na margem", "Margem, contra o preço atual (US$ mil)"),
                                  ("Mudança na compra", "Orçamento de compra, contra o preço atual (US$ mil)"))):
        x = 32 + 940 * k
        p.cartao(f"b{k}", x, 676, 916, 340, tit)
        p.barras(f"b{k}", "barChart", x + 20, 736, 876, 272, dep, [M(c, m)], [PRETO], {m: ("OutsideEnd", PRETO, 16)},
                 ordem=dep, limites=(m.replace("Mudança na", "Início da"), m.replace("Mudança na", "Fim da")))
    return p


def pagina_confianca() -> Pagina:
    p = Pagina("p4confianca", "Confiança")
    p.moldura()
    s, h = "fato_serie", "fato_horizonte"
    p.cabecalho("Título da confiança", "Aviso da confiança")
    p.botoes("f_cat", 1448, 136, 440, 52, "dim_departamento", "categoria", 3, sinc="categoria")
    p.coluna("Erro da previsão", "Erro médio", [("Previsões conferidas", "Previsões conferidas"), ("Alertas de erro", "Alertas de erro alto"),
                                                ("Meses com alerta", "Meses com alerta")],
             texto="Previsão feita 1 mês antes, comparada com a venda dos últimos 12 meses.")
    p.cartao("dept", 456, 232, 1432, 400, "Quanto a previsão erra em cada departamento")
    p.texto("h_al", 1788, 290, 92, 36, "Alertas", 14, cor_="#4A4745")
    dep, erro = C("dim_departamento", "dept_id", "Departamento"), M(s, "Erro da previsão")
    g = p.barras("dept", "barChart", 480, 324, 1200, 296, dep, [erro], [PRETO], {"Erro da previsão": ("OutsideEnd", PRETO, 16)}, ordem=erro)
    p.numeros_ao_lado("n_al", 1680, 324, 296, dep, "Rótulo dos alertas", erro, g)

    p.cartao("mes", 456, 656, 640, 360, "Erro por mês (vermelho: mês com alerta)")
    p.barras("mes", "clusteredColumnChart", 476, 724, 604, 284, C(s, "rotulo", "Mês"), [erro], [CINZA],
             {"Erro da previsão": ("OutsideEnd", PRETO, 13)}, ordem=C(s, "rotulo", "Mês"), pt=13, folga=10, cor_ponto="Cor do erro")
    p.cartao("hor", 1120, 656, 400, 360, "Erro por antecedência")
    p.barras("hor", "clusteredColumnChart", 1136, 724, 368, 284, C(h, "rotulo", "Antecedência"), [M(h, "Erro por antecedência")], [PRETO],
             {"Erro por antecedência": ("OutsideEnd", PRETO, 15)}, ordem=C(h, "rotulo", "Antecedência"), pt=15)
    p.cartao("prem", 1544, 656, 344, 360, "Premissas")
    otb = RES["otb"]
    p.paragrafos("prem", 1564, 720, 312, 286, [
        "Margem: " + ", ".join(f"{k.capitalize()} {v:.0%}" for k, v in otb["margem"].items()) + ".",
        f"Atender {otb['nivel_servico']:.0%} da demanda.", f"Entrega em {otb['prazo_meses']} mês.", "Estoque e pedidos simulados."], 15)
    return p


def pagina_metodos() -> Pagina:
    p = Pagina("p5metodos", "Métodos")
    p.moldura()
    d, f = "dim_metodo", "fato_metodos"
    p.cabecalho("Título dos métodos", "Aviso dos métodos", w=1856)
    for k, (m, tit) in enumerate((("Erro do método", "Erro da previsão"), ("Capital do método", "Capital médio em estoque (US$ mil)"))):
        x = 32 + 940 * k
        p.cartao(f"m{k}", x, 232, 916, 420, tit)
        p.barras(f"m{k}", "barChart", x + 20, 340, 876, 300, C(d, "nome", "Método"), [M(d, m)], [CINZA],
                 {m: ("OutsideEnd", PRETO, 16)}, ordem=M(d, "Erro do método"), crescente=True, cor_ponto="Cor do método")
    p.legenda("l_met", 52, 294, 880, [(PRETO, "Escolhido"), (MEDIO, "Machine learning"), (CINZA, "Outros métodos estatísticos")])
    p.texto("n_met", 992, 294, 880, 40, "* Não atende 98% da demanda em 1 departamento", 15, cor_="#4A4745")

    dep = C("dim_departamento", "dept_id", "Departamento")
    p.cartao("dep", 32, 676, 1100, 340, "Erro em cada departamento")
    p.legenda("l_dep", 744, 694, 380, [(PRETO, "Escolhido"), (MEDIO, "Melhor ML")])
    p.barras("dep", "clusteredColumnChart", 52, 740, 1060, 268, dep, [M(f, "Erro do escolhido"), M(f, "Erro do melhor ML")], [PRETO, MEDIO],
             {"Erro do escolhido": ("OutsideEnd", PRETO, 12), "Erro do melhor ML": ("OutsideEnd", PRETO, 12)}, ordem=dep, pt=13, folga=15)

    ml = list(RES["ml"]["modelos"].values())
    dif = sorted(m["diferenca_pp"] for m in ml)
    antes = max(m["diferenca_pp_por_metade"]["primeira"] for m in ml)
    depois = sorted(m["diferenca_pp_por_metade"]["segunda"] for m in ml)
    p.cartao("pq", 1156, 676, 732, 340, "Por que ficamos com o método simples")
    p.paragrafos("pq", 1176, 738, 696, 270, [
        f"A regra foi fixada antes do teste: machine learning só entraria se errasse pelo menos 1 ponto a menos. Errou {br(dif[0])} e {br(dif[1])} ponto a mais.",
        f"Cada modelo de machine learning vence em {max(m['departamentos_em_que_vence'] for m in ml)} dos {RES['base']['departamentos']} "
        "departamentos, mas perde na soma.",
        f"Com mais histórico, a desvantagem caiu de {br(antes)} para {br(depois[0])} a {br(depois[-1])} ponto. Vale repetir o teste quando houver mais meses."], 15)
    return p


PAGINAS = [pagina_resumo, pagina_categoria, pagina_cenarios, pagina_confianca, pagina_metodos]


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
                {"name": "logo-vasco-mercados.png", "path": "logo-vasco-mercados.png", "type": "Image"},
                {"name": TEMA, "path": TEMA, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True,
                     "useDefaultAggregateDisplayName": True}, "linguisticSchemaSyncVersion": 2}


def gerar_relatorio() -> None:
    d = RP / "definition"
    escrever(PBI / f"{NOME}.pbip", json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{NOME}.Report"}}],
                                                "settings": {"enableAutoRecovery": True}}, indent=2))
    escrever(RP / "definition.pbir", json.dumps({"version": "4.0", "datasetReference": {
        "byPath": {"path": f"../{NOME}.SemanticModel"}}}, indent=2))
    escrever(RP / ".platform", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NOME}, "config": {"version": "2.0", "logicalId": uid("rp")}}, indent=2))
    escrever(d / "version.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"}, indent=2))
    escrever(d / "report.json", json.dumps(report_json(), indent=2, ensure_ascii=False))
    ps = [f() for f in PAGINAS]
    escrever(d / "pages" / "pages.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.pid for p in ps], "activePageName": ps[0].pid}, indent=2))
    for p in ps:
        p.gravar()
    rr = RP / "StaticResources" / "RegisteredResources"
    rr.mkdir(parents=True, exist_ok=True)
    shutil.copy(MARCA, rr / "logo-vasco-mercados.png")
    shutil.copy(TEMA_ARQ, rr / TEMA)
    bt = RP / "StaticResources" / "SharedResources" / "BaseThemes"
    bt.mkdir(parents=True, exist_ok=True)
    shutil.copy(BASE_TEMA, bt / "Fluent2-CY26SU10.json")


def main():
    for pasta in (SM, RP):
        if pasta.exists():
            shutil.rmtree(pasta)
    gerar_modelo()
    gerar_relatorio()
    print("PBIP gerado em", PBI)


if __name__ == "__main__":
    main()
