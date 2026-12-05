"""Gera o projeto Power BI (PBIP): modelo em TMDL e telas em PBIR, a partir dos CSV de powerbi/dados/.

Uso: python gerar_pbip.py   (com o Power BI Desktop fechado)
     python gerar_pbip.py --publicar   (grava um caminho genérico em PastaDados, para versionar)
"""
import json
import shutil
import sys
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PBI = RAIZ / "powerbi"
NOME = "gestao-estoque-varejo"
SM = PBI / f"{NOME}.SemanticModel"
RP = PBI / f"{NOME}.Report"
MARCA = RAIZ.parents[1] / "auxiliar" / "marca-vasco" / "saida" / "mercados"
PADRAO = RAIZ.parents[1] / "auxiliar" / "padrao-paineis"
EXEMPLO = RAIZ.parent / "pricing-olist" / "powerbi" / "pbip" / "pricing-olist.Report" / "StaticResources"
IMAGENS = ["fluxograma.png"]
NS = uuid.UUID("5f1d2c80-0000-4000-8000-00000000a001")


def uid(*partes) -> str:
    return str(uuid.uuid5(NS, "/".join(partes)))


# ---------------------------------------------------------------- modelo
T, I, N, D = "text", "int", "num", "date"
TIPO_TMDL = {T: ("string", None), I: ("int64", "0"), N: ("double", None), D: ("dateTime", "dd/mm/yyyy")}
TIPO_M = {T: "type text", I: "Int64.Type", N: "type number", D: "type date"}

US = '"US$ "#,0'
COLS_ESTOQUE = [("loja", T), ("produto", T), ("ativo", I), ("curva", T), ("estoque_loja_un", I), ("estoque_loja_cx", I),
                ("ideal_cx", I), ("excedente_cx", I), ("em_transito", I), ("transito_idade_dias", I),
                ("reposicao_aberta", I), ("ruptura", I), ("causa_id", I), ("subtipo", T), ("dias_zerado", I),
                ("volta_prevista", D), ("venda_media_un", N), ("preco", N), ("custo_un", N), ("perda_ate_hoje", N),
                ("perda_projetada", N), ("dias_sem_venda", I), ("ruptura_venda", I), ("faixa_ideal", T),
                ("valor_custo_loja", N), ("curva_grupo", T), ("valor_acima_ideal", N),
                ("ddv_produto", N)]


def _faixa(nome, faixa):
    return (f"Itens {nome}", f'CALCULATE ( COUNTROWS ( fato_estoque_hoje ), fato_estoque_hoje[faixa_ideal] = "{faixa}" )',
            "#,0", f"Itens ativos com estoque na faixa '{faixa}' em relação ao estoque ideal.")


def _faixa_pct(nome):
    return (f"Itens {nome} %", f"DIVIDE ( [Itens {nome}], [Itens com estoque] )", "0.0%",
            f"Parte dos itens ativos com estoque que está {nome} do ideal (zerados ficam de fora: são ruptura).")


TABELAS = {
    "dim_data": dict(csv="dim_data.csv", cols=[("data", D), ("dia_semana_num", I), ("dia_semana", T), ("eh_hoje", I)],
                     sort={"dia_semana": "dia_semana_num"}, medidas=[]),
    "dim_loja": dict(csv="dim_loja.csv", cols=[("loja", T), ("regiao", T), ("regiao_nome", T), ("estado_mapa", T), ("cd", T), ("prazo_cd_loja_dias", I)],
                     categoria_dados={"estado_mapa": "StateOrProvince"},
                     medidas=[("Cor da região", "VAR r = [Ruptura loja x produto %] RETURN IF ( r >= 0.05, \"#D62828\", IF ( r >= 0.04, \"#E5605F\", \"#4A4745\" ) )", None, "Cor do mapa: vermelho acima de 5%, rosa de 4% a 5%, cinza escuro abaixo de 4%.")]),
    "dim_fornecedor": dict(csv="dim_fornecedor.csv", cols=[("fornecedor_id", I), ("fornecedor", T), ("prazo_medio_dias", N),
                                                           ("entregas_no_historico", I), ("prazo_pagamento_dias", I),
                                                           ("curva_fornecedor", T)],
                           medidas=[("Prazo médio (dias)", "AVERAGE ( dim_fornecedor[prazo_medio_dias] )", "0.0",
                                     "Prazo médio de entrega do fornecedor, calculado dos pedidos já entregues no histórico."),
                                    ("Prazo de pagamento (dias)", "AVERAGE ( dim_fornecedor[prazo_pagamento_dias] )", "0",
                                     "Prazo de pagamento do fornecedor (simulado: 28, 45, 60 ou 90 dias).")]),
    "dim_comprador": dict(csv="dim_comprador.csv", cols=[("comprador_id", I), ("comprador", T), ("departamentos", T)],
                          medidas=[]),
    "dim_produto": dict(csv="dim_produto.csv", cols=[("produto", T), ("departamento", T), ("categoria", T),
                                                     ("fornecedor_id", I), ("un_caixa", I), ("comprador_id", I),
                                                     ("entrega_direta", I), ("curva_grupo", T), ("margem", N)],
                        medidas=[]),
    "dim_causa": dict(csv="dim_causa.csv", cols=[("causa_id", I), ("causa", T), ("dono", T)],
                      medidas=[("Cor da causa",
                                'VAR r = RANKX ( ALLSELECTED ( dim_causa[causa] ), [Itens zerados] ) '
                                'RETURN IF ( r = 1, "#D62828", "#8A8683" )',
                                None, "Destaque: a causa com mais itens zerados em vermelho, as outras em cinza.")]),
    "fato_estoque_hoje": dict(
        csv="fato_estoque_hoje.csv", cols=COLS_ESTOQUE,
        medidas=[
            ("Itens ativos", "CALCULATE ( COUNTROWS ( fato_estoque_hoje ), fato_estoque_hoje[ativo] = 1 )", "#,0",
             "Combinações loja x produto ativas (situação de compra simulada)."),
            ("Itens zerados", "CALCULATE ( COUNTROWS ( fato_estoque_hoje ), fato_estoque_hoje[ruptura] = 1 )", "#,0",
             "Combinações loja x produto ativas com estoque zero na loja hoje."),
            ("Ruptura loja x produto %", "DIVIDE ( [Itens zerados], [Itens ativos] )", "0.0%",
             "Itens zerados dividido pelos itens ativos. Num produto: lojas zeradas / lojas onde ele está ativo."),
            ("Produtos ativos", "CALCULATE ( DISTINCTCOUNT ( fato_estoque_hoje[produto] ), fato_estoque_hoje[ativo] = 1 )",
             "#,0", "Produtos ativos em pelo menos uma loja."),
            ("Produtos com ruptura",
             "CALCULATE ( DISTINCTCOUNT ( fato_estoque_hoje[produto] ), fato_estoque_hoje[ruptura] = 1 )", "#,0",
             "Produtos zerados em pelo menos uma loja."),
            ("Ruptura total %", "DIVIDE ( [Produtos com ruptura], [Produtos ativos] )", "0.0%",
             "Produtos zerados em alguma loja dividido pelos produtos ativos."),
            ("Zerados por fornecedor", 'CALCULATE ( [Itens zerados], dim_causa[causa] = "Fornecedor" )', "#,0",
             "Itens zerados cuja causa é atraso do fornecedor."),
            ("Zerados por Compras", 'CALCULATE ( [Itens zerados], dim_causa[dono] = "Compras" )', "#,0",
             "Itens zerados cuja área responsável é Compras."),
            ("Curva A zerados", 'CALCULATE ( [Itens zerados], fato_estoque_hoje[curva] = "A" )', "#,0",
             "Itens zerados que são curva A na loja."),
            ("Ruptura da área (p.p.)",
             "DIVIDE ( [Itens zerados], CALCULATE ( [Itens ativos], REMOVEFILTERS ( dim_causa ), REMOVEFILTERS ( dim_produto ) ) )", "0.00%",
             "Parte da ruptura loja x produto que vem de cada causa, área ou departamento; as partes somam a ruptura total."),
            ("Ruptura Compras", 'CALCULATE ( [Ruptura da área (p.p.)], dim_causa[dono] = "Compras" )', "0.0%",
             "Pontos de ruptura cuja área responsável é Compras."),
            ("Ruptura Supply", 'CALCULATE ( [Ruptura da área (p.p.)], dim_causa[dono] = "Supply" )', "0.0%",
             "Pontos de ruptura cuja área responsável é Supply (inclui desbalanceamento)."),
            ("Ruptura Logística", 'CALCULATE ( [Ruptura da área (p.p.)], dim_causa[dono] = "Logística" )', "0.0%",
             "Pontos de ruptura cuja área responsável é Logística."),
            ("Ruptura Fornecedor", 'CALCULATE ( [Ruptura da área (p.p.)], dim_causa[dono] = "Fornecedor" )', "0.0%",
             "Pontos de ruptura cuja área responsável é o fornecedor."),
            ("Excedente transferível (caixas)",
             "SUMX ( fato_estoque_hoje, MAX ( fato_estoque_hoje[excedente_cx], 0 ) )", "#,0",
             "Caixas acima do estoque ideal, que poderiam ser transferidas entre lojas."),
            # perda de venda
            ("Perda até hoje", "SUM ( fato_estoque_hoje[perda_ate_hoje] )", US,
             "Venda perdida desde que o item zerou: dias zerado × venda média diária (90 dias) × preço de hoje."),
            ("Perda projetada", "SUM ( fato_estoque_hoje[perda_projetada] )", US,
             "Venda que ainda vai se perder até a volta prevista do produto: dias até voltar × venda média × preço."),
            ("Perda total", "[Perda até hoje] + [Perda projetada]", US, "Perda até hoje mais a projetada."),
            ("Venda diária (US$)", "SUMX ( FILTER ( fato_estoque_hoje, fato_estoque_hoje[ativo] = 1 ), "
             "fato_estoque_hoje[venda_media_un] * fato_estoque_hoje[preco] )",
             US, "Venda média diária dos últimos 90 dias a preço de hoje, só dos itens ativos."),
            ("% da venda", "DIVIDE ( [Venda diária (US$)], CALCULATE ( [Venda diária (US$)], REMOVEFILTERS ( fato_estoque_hoje[curva] ) ) )",
             "0.0%", "Parte da venda diária de cada curva da loja."),
            ("% dos zerados", "DIVIDE ( [Itens zerados], CALCULATE ( [Itens zerados], REMOVEFILTERS ( fato_estoque_hoje[curva] ) ) )",
             "0.0%", "Parte dos itens zerados de cada curva da loja."),
            # ruptura de venda
            ("Itens com estoque", "CALCULATE ( COUNTROWS ( fato_estoque_hoje ), fato_estoque_hoje[ativo] = 1, fato_estoque_hoje[estoque_loja_un] > 0 )",
             "#,0", "Itens ativos com estoque na loja."),
            ("Ruptura de venda (itens)", "CALCULATE ( COUNTROWS ( fato_estoque_hoje ), fato_estoque_hoje[ruptura_venda] = 1 )",
             "#,0", "Itens com estoque no sistema e sem venda há mais de 3 (A), 7 (B) ou 14 (C) dias, com venda esperada de 3 unidades ou mais."),
            ("Ruptura de venda %", "DIVIDE ( [Ruptura de venda (itens)], [Itens com estoque] )", "0.0%",
             "Itens com ruptura de venda sobre os itens ativos com estoque. Dono: Loja."),
            ("Venda perdida na gôndola",
             "SUMX ( FILTER ( fato_estoque_hoje, fato_estoque_hoje[ruptura_venda] = 1 ), fato_estoque_hoje[dias_sem_venda] * fato_estoque_hoje[venda_media_un] * fato_estoque_hoje[preco] )",
             US, "Venda esperada e não feita nos itens com ruptura de venda: dias sem venda × venda média × preço."),
            # estoque nas lojas
            ("Valor do estoque nas lojas", "SUM ( fato_estoque_hoje[valor_custo_loja] )", US, "Estoque das lojas a custo."),
            _faixa("abaixo", "abaixo"), _faixa("ok", "ok"), _faixa("acima", "acima"),
            _faixa_pct("abaixo"), _faixa_pct("ok"), _faixa_pct("acima"),
            ("Valor acima do ideal", "SUM ( fato_estoque_hoje[valor_acima_ideal] )", US,
             "Dinheiro parado: unidades acima do ideal, a custo, nos itens com mais de 1,5× o ideal e 1 caixa de sobra."),
        ]),
    "fato_rupturas_hoje": dict(csv="fato_estoque_hoje.csv", filtro="[ruptura] = 1", cols=COLS_ESTOQUE, medidas=[]),
    "fato_ruptura_venda": dict(csv="fato_estoque_hoje.csv", filtro="[ruptura_venda] = 1", cols=COLS_ESTOQUE, medidas=[
        ("Venda perdida (item)", "SUMX ( fato_ruptura_venda, fato_ruptura_venda[dias_sem_venda] * "
         "fato_ruptura_venda[venda_media_un] * fato_ruptura_venda[preco] )", US,
         "Venda esperada e não feita no item com ruptura de venda: dias sem venda × venda média × preço.")]),
    "fato_estoque_cd": dict(csv="fato_estoque_cd.csv", cols=[("regiao", T), ("produto", T), ("estoque_cd_un", I),
                                                            ("estoque_cd_cx", I)],
                            medidas=[("Estoque CD (caixas)", "SUM ( fato_estoque_cd[estoque_cd_cx] )", "#,0",
                                      "Caixas em estoque nos centros de distribuição.")]),
    "fato_pedido_compra_aberto": dict(
        csv="fato_pedido_compra_aberto.csv",
        cols=[("regiao", T), ("produto", T), ("fornecedor_id", I), ("data_pedido", D), ("idade_dias", I), ("caixas", I),
              ("prazo_medio_dias", N), ("atrasado", I), ("tipo", T), ("loja", T)],
        medidas=[("Pedidos em aberto", "COUNTROWS ( fato_pedido_compra_aberto )", "#,0",
                  "Pedidos ao fornecedor ainda não entregues (do CD e de entrega direta na loja)."),
                 ("Pedidos atrasados", "CALCULATE ( COUNTROWS ( fato_pedido_compra_aberto ), "
                  "fato_pedido_compra_aberto[atrasado] = 1 )", "#,0",
                  "Pedidos abertos há mais dias que o prazo médio do fornecedor.")]),
    "fato_ruptura_diaria": dict(
        csv="fato_ruptura_diaria.csv",
        cols=[("data", D), ("loja", T), ("categoria", T), ("causa_id", I), ("itens_zerados", I)],
        medidas=[("Zerados no dia", "SUM ( fato_ruptura_diaria[itens_zerados] )", "#,0",
                  "Itens zerados somados no período em contexto."),
                 ("Ruptura diária %",
                  "DIVIDE ( [Zerados no dia], SUM ( fato_ativos[itens_ativos] ) * DISTINCTCOUNT ( dim_data[data] ) )",
                  "0.0%", "Média diária de itens zerados sobre itens ativos (loja x produto), últimos 90 dias.")]),
    "fato_ativos": dict(csv="fato_ativos.csv", cols=[("loja", T), ("categoria", T), ("itens_ativos", I)], medidas=[]),
    "fato_transferencia": dict(
        csv="fato_transferencia.csv",
        cols=[("prioridade", I), ("regiao", T), ("produto", T), ("loja_origem", T), ("loja_destino", T), ("caixas", I),
              ("unidades", I), ("tipo", T), ("perda_evitada", N)],
        medidas=[("Transferências", "COUNTROWS ( fato_transferencia )", "#,0", "Transferências sugeridas entre lojas."),
                 ("Caixas a transferir", "SUM ( fato_transferencia[caixas] )", "#,0",
                  "Caixas das transferências sugeridas."),
                 ("Perda evitada", "SUM ( fato_transferencia[perda_evitada] )", US,
                  "Venda que deixa de se perder se o item zerado receber a transferência amanhã em vez de esperar o "
                  "abastecimento normal (pedido de compra + prazo do fornecedor + prazo CD→loja).")]),
    "fato_estoque_produto": dict(
        csv="fato_estoque_produto.csv",
        cols=[("produto", T), ("estoque_lojas_un", I), ("estoque_cd_un", I), ("venda_media_grupo", N), ("ddv", N),
              ("valor_custo", N), ("prazo_pagamento_dias", I), ("vende_antes_de_pagar", I), ("venda_90d_usd", N)],
        medidas=[("Valor do estoque (custo)", "SUM ( fato_estoque_produto[valor_custo] )", US,
                  "Estoque das lojas e dos CDs a custo (preço × (1 − margem da categoria))."),
                 ("% do valor do estoque", "DIVIDE ( [Valor do estoque (custo)], CALCULATE ( [Valor do estoque (custo)], "
                  "REMOVEFILTERS ( dim_produto[curva_grupo] ) ) )", "0.0%", "Parte do valor do estoque de cada curva do grupo."),
                 ("% da venda do grupo", "DIVIDE ( SUM ( fato_estoque_produto[venda_90d_usd] ), CALCULATE ( "
                  "SUM ( fato_estoque_produto[venda_90d_usd] ), REMOVEFILTERS ( dim_produto[curva_grupo] ) ) )", "0.0%",
                  "Parte da venda dos últimos 90 dias de cada curva do grupo."),
                 ("% do valor em curva A", 'CALCULATE ( [% do valor do estoque], dim_produto[curva_grupo] = "A" )', "0.0%",
                  "Parte do valor do estoque que é de produtos curva A do grupo."),
                 ("DDV (dias)", "DIVIDE ( CALCULATE ( SUM ( fato_estoque_produto[estoque_lojas_un] ) + SUM ( fato_estoque_produto[estoque_cd_un] ), "
                  "fato_estoque_produto[venda_media_grupo] > 0 ), SUM ( fato_estoque_produto[venda_media_grupo] ) )", "0",
                  "Dias de venda: estoque (lojas + CD) ÷ venda média diária do grupo. Produtos sem venda ficam de fora."),
                 ("Prazo de pagamento ponderado (dias)", "DIVIDE ( SUMX ( fato_estoque_produto, fato_estoque_produto[valor_custo] * "
                  "fato_estoque_produto[prazo_pagamento_dias] ), [Valor do estoque (custo)] )", "0",
                  "Prazo de pagamento médio dos fornecedores, ponderado pelo valor do estoque."),
                 ("Valor que vende antes de pagar", "CALCULATE ( [Valor do estoque (custo)], fato_estoque_produto[vende_antes_de_pagar] = 1 )",
                  US, "Valor do estoque de produtos com DDV menor que o prazo de pagamento."),
                 ("Valor que paga antes de vender", "[Valor do estoque (custo)] - [Valor que vende antes de pagar]", US,
                  "Valor do estoque de produtos com DDV maior ou igual ao prazo de pagamento, ou sem venda."),
                 ("% vende antes de pagar", "DIVIDE ( [Valor que vende antes de pagar], [Valor do estoque (custo)] )", "0.0%",
                  "Parte do valor do estoque que vende antes de o fornecedor ser pago.")]),
}

# muitos -> um (lado muitos primeiro)
RELACOES = [
    ("fato_estoque_hoje", "loja", "dim_loja", "loja"), ("fato_estoque_hoje", "produto", "dim_produto", "produto"),
    ("fato_estoque_hoje", "causa_id", "dim_causa", "causa_id"),
    ("fato_rupturas_hoje", "loja", "dim_loja", "loja"), ("fato_rupturas_hoje", "produto", "dim_produto", "produto"),
    ("fato_rupturas_hoje", "causa_id", "dim_causa", "causa_id"),
    ("fato_ruptura_venda", "loja", "dim_loja", "loja"), ("fato_ruptura_venda", "produto", "dim_produto", "produto"),
    ("fato_ruptura_diaria", "loja", "dim_loja", "loja"), ("fato_ruptura_diaria", "data", "dim_data", "data"),
    ("fato_ruptura_diaria", "causa_id", "dim_causa", "causa_id"),
    ("fato_ativos", "loja", "dim_loja", "loja"),
    ("fato_estoque_cd", "produto", "dim_produto", "produto"),
    ("fato_pedido_compra_aberto", "produto", "dim_produto", "produto"),
    ("fato_transferencia", "produto", "dim_produto", "produto"),
    ("fato_transferencia", "loja_destino", "dim_loja", "loja"),
    ("fato_estoque_produto", "produto", "dim_produto", "produto"),
    ("dim_produto", "fornecedor_id", "dim_fornecedor", "fornecedor_id"),
    ("dim_produto", "comprador_id", "dim_comprador", "comprador_id"),
]


def m_tabela(t: dict) -> str:
    tipos = ", ".join(f'{{"{c}", {TIPO_M[k]}}}' for c, k in t["cols"])
    linhas = [
        "let",
        f'    Fonte = Csv.Document(File.Contents(PastaDados & "{t["csv"]}"),',
        '        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),",
        f'    Tipos = Table.TransformColumnTypes(Cabecalho, {{{tipos}}}, "en-US")',
    ]
    if t.get("filtro"):
        linhas[-1] += ","
        linhas.append(f'    Filtrado = Table.SelectRows(Tipos, each {t["filtro"].replace("[", "[")})')
        linhas += ["in", "    Filtrado"]
    else:
        linhas += ["in", "    Tipos"]
    return "\n".join("\t\t\t\t" + l for l in linhas)


def tmdl_tabela(nome: str, t: dict) -> str:
    out = [f"table {nome}", f"\tlineageTag: {uid(nome)}", ""]
    for c, k in t["cols"]:
        tipo, fmt = TIPO_TMDL[k]
        if c.startswith(("perda", "valor", "preco", "custo", "venda_90d")):
            fmt = '"US$ "#,0.00'
        elif c in ("venda_media_un", "venda_media_grupo"):
            fmt = "0.00"
        elif c == "ddv_produto":
            fmt = "0"
        elif c == "entrega_direta":
            fmt = r"\S\i\m;\S\i\m;\N\ã\o"   # sem aspas: o TMDL não aceita aspas no meio
        out.append(f"\tcolumn {c}")
        out.append(f"\t\tdataType: {tipo}")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out.append(f"\t\tlineageTag: {uid(nome, c)}")
        out.append(f"\t\tsummarizeBy: {'sum' if k in (I, N) and not c.endswith('_id') and c not in ('eh_hoje', 'dia_semana_num', 'ativo', 'ruptura') else 'none'}")
        out.append(f"\t\tsourceColumn: {c}")
        if c in t.get("categoria_dados", {}):
            out.append(f"		dataCategory: {t['categoria_dados'][c]}")
        if c in t.get("sort", {}):
            out.append(f"\t\tsortByColumn: {t['sort'][c]}")
        if k == D:
            out.append("")
            out.append("\t\tannotation UnderlyingDateTimeDataType = Date")
        out.append("")
    for nm, dax, fmt, desc in t["medidas"]:
        out.append(f"\t/// {desc}")
        q = f"'{nm}'" if any(ch in nm for ch in " ()%×") else nm
        out.append(f"\tmeasure {q} = {dax}")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out.append(f"\t\tlineageTag: {uid(nome, nm)}")
        out.append("")
    out.append(f"\tpartition {nome} = m")
    out.append("\t\tmode: import")
    out.append("\t\tsource =")
    out.append(m_tabela(t))
    out.append("")
    out.append("\tannotation PBI_ResultType = Table")
    out.append("")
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
             'annotation PBI_ProTooling = ["DevMode","MCP-PBIModeling"]\n\n' + refs + "\n")
    caminho_dados = (r"C:\caminho\para\gestao-estoque-varejo\powerbi\dados" if "--publicar" in sys.argv else str(PBI / "dados")) + "\\"
    escrever(d / "expressions.tmdl",
             f'expression PastaDados = "{caminho_dados}"\n\tlineageTag: {uid("PastaDados")}\n\n'
             "\tannotation PBI_NavigationStepName = Navegação\n\n\tannotation PBI_ResultType = Text\n")
    rel = []
    for de, cde, para, cpara in RELACOES:
        rel += [f"relationship {uid(de, cde, para, cpara)}", f"\tfromColumn: {de}.{cde}", f"\ttoColumn: {para}.{cpara}", ""]
    escrever(d / "relationships.tmdl", "\n".join(rel))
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


TITULO, CORPO = "Georgia", "Trebuchet MS"   # padrão: auxiliar/padrao-paineis/PADRAO.md


RAIO = 20   # canto dos cartões (px do relatório); amostra A da rodada 3, escolhida pelo Sérgio


def arredondado(cor_):
    """Fundo liso com canto arredondado: o Power BI só arredonda com a borda ligada, então ela tem a cor do fundo."""
    return {"background": [{"properties": {"show": lit("true"), "color": cor(cor_), "transparency": lit("0D")}}],
            "border": [{"properties": {"show": lit("true"), "color": cor(cor_), "radius": lit(f"{RAIO}D")}}]}


def titulo(texto):
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{texto}'"), "fontSize": lit("14D"),
                                      "bold": lit("false"), "fontColor": cor("#111111"),
                                      "fontFamily": lit(f"'{TITULO}'")}}],
            "subTitle": [{"properties": {"show": lit("false")}}],   # sem o subtítulo automático do Power BI
            # todo visual com título é um cartão branco arredondado, sem borda visível nem sombra
            **arredondado("#FFFFFF"),
            "padding": [{"properties": {"top": lit("12D"), "bottom": lit("12D"), "left": lit("16D"),
                                        "right": lit("16D")}}]}


SEM_CAIXA = {"title": [{"properties": {"show": lit("false")}}], "background": [{"properties": {"show": lit("false")}}],
             "border": [{"properties": {"show": lit("false")}}]}


def sem_ruptura_fora(proj_):
    """Filtro do visual que esconde a linha 'Sem ruptura' de dim_causa."""
    col = proj_["field"]["Column"]
    ent, prop = col["Expression"]["SourceRef"]["Entity"], col["Property"]
    if ent != "dim_causa":
        return None
    return {"filterConfig": {"filters": [{"name": f"semrupt{prop}", "field": proj_["field"], "type": "Categorical",
        "filter": {"Version": 2, "From": [{"Name": "c", "Entity": ent, "Type": 0}], "Where": [{"Condition": {"Not": {
            "Expression": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}},
                                                             "Property": prop}}],
                                  "Values": [[{"Literal": {"Value": "'Sem ruptura'"}}]]}}}}}]}}]}}


class Pagina:
    def __init__(self, pid, nome):
        self.pid, self.nome, self.visuais, self.z, self.z_fundo = pid, nome, [], 1000, 0

    def add(self, nome, x, y, w, h, visual, extra=None, atras=False):
        """atras=True: camada de fundo (topo escuro, blocos brancos), sempre abaixo do conteúdo."""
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

    def texto(self, nome, x, y, w, h, texto, pt=14, negrito=False, cor_="#111111", fonte=CORPO):
        estilo = {"fontSize": f"{pt}pt", "color": cor_, "fontFamily": fonte}
        if negrito:
            estilo["fontWeight"] = "bold"
        self.add(nome, x, y, w, h, {"visualType": "textbox", "objects": {"general": [{"properties": {
            "paragraphs": [{"textRuns": [{"value": texto, "textStyle": estilo}]}]}}]},
            "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def cartao(self, nome, x, y, w, h, medida, rotulo, entidade="fato_estoque_hoje", cor_valor="#FFFFFF",
               cor_rotulo="#C9C5C1"):
        """Número solto, sem caixa: valor grande à esquerda e rótulo embaixo."""
        self.add(nome, x, y, w, h, {"visualType": "card", "query": {"queryState": {"Values": {"projections": [
            M(entidade, medida, rotulo)]}}},
            "objects": {"labels": [{"properties": {"fontSize": lit("30D"), "color": cor(cor_valor),
                                                   "labelDisplayUnits": lit("1D"), "fontFamily": lit(f"'{CORPO}'")}}],
                        "categoryLabels": [{"properties": {"show": lit("true"), "fontSize": lit("12D"),
                                                           "color": cor(cor_rotulo), "fontFamily": lit(f"'{CORPO}'")}}]},
            "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def grafico(self, nome, tipo, x, y, w, h, categoria, medida, titulo_, serie=None, cor_medida=None,
                ordenar_por=None, rotulos=True, cor_fixa=None, cores_cat=None):
        """cores_cat = {valor da categoria: hex} pinta só essas barras; as outras ficam com cor_fixa."""
        qs = {"Category": {"projections": [categoria]}, "Y": {"projections": [medida]}}
        if serie:
            qs["Series"] = {"projections": [serie]}
        ordem = ordenar_por or medida
        qs_def = {"sort": [{"field": ordem["field"], "direction": "Descending" if not ordenar_por else "Ascending"}]}
        objetos = {"labels": [{"properties": {"show": lit(str(rotulos).lower()), "fontSize": lit("10D"),
                                              "color": cor("#4A4745")}}]}
        if cor_medida:
            e, p = cor_medida
            objetos["dataPoint"] = [{"properties": {"fill": {"solid": {"color": {"expr": {"Measure": {
                "Expression": {"SourceRef": {"Entity": e}}, "Property": p}}}}}},
                "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]
        elif cor_fixa:
            objetos["dataPoint"] = [{"properties": {"fill": cor(cor_fixa)}}]
        if cores_cat:
            col = {"Column": categoria["field"]["Column"]}
            objetos.setdefault("dataPoint", []).extend(
                {"properties": {"fill": cor(c_)}, "selector": {"data": [{"scopeId": {"Comparison": {
                    "ComparisonKind": 0, "Left": col, "Right": {"Literal": {"Value": f"'{k}'"}}}}}]}}
                for k, c_ in cores_cat.items())
        if tipo == "lineChart":   # o tema base (Fluent2) suaviza a linha; o padrão pede segmentos retos
            objetos["lineStyles"] = [{"properties": {"lineChartType": lit("'linear'")}}]
        self.add(nome, x, y, w, h, {"visualType": tipo, "query": {"queryState": qs, "sortDefinition": qs_def},
                                    "objects": objetos, "visualContainerObjects": titulo(titulo_),
                                    "drillFilterOtherVisuals": True})

    def tabela(self, nome, x, y, w, h, colunas, titulo_, ordem=None, pt=12, larguras=None, direcao="Descending"):
        q = {"queryState": {"Values": {"projections": colunas}}}
        if ordem:
            q["sortDefinition"] = {"sort": [{"field": ordem["field"], "direction": direcao}]}
        objs = {"total": [{"properties": {"totals": lit("false")}}],
                "columnHeaders": [{"properties": {"fontSize": lit(f"{pt}D"), "autoSizeColumnWidth": lit("false")
                                                  if larguras else lit("true")}}],
                "values": [{"properties": {"fontSize": lit(f"{pt}D")}}],
                "grid": [{"properties": {"rowPadding": lit("6D" if pt > 13 else "4D")}}]}
        if larguras:
            # larguras proporcionais ao espaço do visual (menos bordas e barra de rolagem)
            util = w - 50
            tot = sum(larguras)
            objs["columnWidth"] = [{"properties": {"value": lit(f"{util * lw / tot:.0f}D")},
                                    "selector": {"metadata": c["queryRef"]}} for c, lw in zip(colunas, larguras)]
        self.add(nome, x, y, w, h, {"visualType": "tableEx", "query": q,
                                    "objects": objs,
                                    "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True})

    def _series(self, nome, tipo, x, y, w, h, categoria, medidas, cores, titulo_, ordenar_por=None, rotulos=True):
        """Gráfico com várias medidas na mesma categoria, uma cor fixa por medida."""
        ordem = ordenar_por or medidas[0]
        sort = [{"field": ordem["field"], "direction": "Ascending" if ordenar_por else "Descending"}]
        escuro = lambda c: c.upper() in ("#111111", "#8A8683", "#D62828", "#4A4745")
        objs = {"labels": [{"properties": {"show": lit(str(rotulos).lower()), "fontSize": lit("10D"), "color": cor("#4A4745"),
                                           "labelDisplayUnits": lit("1D")}}] + [
                    {"properties": {"color": cor("#FFFFFF" if escuro(c) else "#111111")},
                     "selector": {"metadata": m["queryRef"]}} for m, c in zip(medidas, cores)
                    if tipo.startswith(("bar", "column", "hundred"))],
                "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "fontSize": lit("11D")}}],
                "dataPoint": [{"properties": {"fill": cor(c)}, "selector": {"metadata": m["queryRef"]}}
                              for m, c in zip(medidas, cores)]}
        self.add(nome, x, y, w, h, {"visualType": tipo, "query": {"queryState": {
            "Category": {"projections": [categoria]}, "Y": {"projections": medidas}}, "sortDefinition": {"sort": sort}},
            "objects": objs, "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True},
            sem_ruptura_fora(categoria))

    def empilhado(self, nome, x, y, w, h, categoria, medidas, cores, titulo_, tipo="barChart", ordenar_por=None,
                  rotulos=True):
        self._series(nome, tipo, x, y, w, h, categoria, medidas, cores, titulo_, ordenar_por, rotulos)

    def agrupado(self, nome, x, y, w, h, categoria, medidas, cores, titulo_, tipo="clusteredColumnChart",
                 ordenar_por=None):
        self._series(nome, tipo, x, y, w, h, categoria, medidas, cores, titulo_, ordenar_por)

    def matriz(self, nome, x, y, w, h, linhas, colunas, valor, titulo_, pt=13):
        self.add(nome, x, y, w, h, {"visualType": "pivotTable", "query": {"queryState": {
            "Rows": {"projections": [linhas]}, "Columns": {"projections": [colunas]},
            "Values": {"projections": valor if isinstance(valor, list) else [valor]}}},
            "objects": {"columnHeaders": [{"properties": {"fontSize": lit(f"{pt}D")}}],
                        "rowHeaders": [{"properties": {"fontSize": lit(f"{pt}D")}}],
                        "values": [{"properties": {"fontSize": lit(f"{pt}D")}}]},
            "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True})

    def filtro(self, nome, x, y, w, h, entidade, coluna, titulo_, modo="Basic"):
        self.add(nome, x, y, w, h, {"visualType": "slicer", "query": {"queryState": {"Values": {"projections": [
            C(entidade, coluna, None, True)]}}},
            "objects": {"data": [{"properties": {"mode": lit(f"'{modo}'")}}],
                        "header": [{"properties": {"show": lit("false")}}]},
            "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True},
            sem_ruptura_fora(C(entidade, coluna)))

    def botao(self, nome, x, y, w, h, destino, texto="", fundo=None, cor_txt="#FFFFFF", pt=14, negrito=True,
              alinhar=None):
        objs = {"icon": [{"properties": {"shapeType": lit("'blank'")}, "selector": {"id": "default"}}],
                "outline": [{"properties": {"show": lit("false")}}]}
        if texto:
            objs["text"] = [{"properties": {"show": lit("true")}},
                            {"properties": {"text": lit(f"'{texto}'"), "fontColor": cor(cor_txt), "fontSize": lit(f"{pt}D"),
                                            "bold": lit(str(negrito).lower()), "fontFamily": lit(f"'{CORPO}'"),
                                            **({"horizontalAlignment": lit(f"'{alinhar}'")} if alinhar else {})},
                             "selector": {"id": "default"}}]
        objs["fill"] = ([{"properties": {"show": lit("true"), "fillColor": cor(fundo), "transparency": lit("0D")},
                          "selector": {"id": "default"}}] if fundo else [{"properties": {"show": lit("false")}}])
        self.add(nome, x, y, w, h, {"visualType": "actionButton", "objects": objs, "visualContainerObjects": {
            **SEM_CAIXA, "visualLink": [{"properties": {"show": lit("true"), "type": lit("'PageNavigation'"),
                                                        "navigationSection": lit(f"'{destino}'")}}]},
            "drillFilterOtherVisuals": True}, {"howCreated": "InsertVisualButton"})

    def faixa(self, nome, x, y, w, h, cor_, atras=False, redondo=False):
        """Retângulo liso (caixa de texto vazia com fundo), sem borda visível nem sombra."""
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
        """Linha fina horizontal que separa seções dentro de um bloco branco."""
        self.faixa(f"fio{nome}", x, y, w, 2, "#E3DFDB")

    def bloco(self, nome, x, y, w, h, cor_="#FFFFFF"):
        """Cartão arredondado atrás de um grupo de visuais: branco, ou preto na linha de números."""
        self.faixa(f"bloco{nome}", x, y, w, h, cor_, atras=True, redondo=True)

    def imagem(self, nome, x, y, w, h, arquivo):
        self.add(nome, x, y, w, h, {"visualType": "image", "objects": {"image": [{"properties": {"sourceFile": {
            "image": {"name": lit(f"'{arquivo}'"), "url": {"expr": {"ResourcePackageItem": {
                "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": arquivo}}},
                "scaling": lit("'Fit'")}}}}]}, "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})

    def cascata(self, nome, x, y, w, h, categoria, medida, titulo_):
        self.add(nome, x, y, w, h, {"visualType": "waterfallChart", "query": {"queryState": {
            "Category": {"projections": [categoria]}, "Y": {"projections": [medida]}},
            "sortDefinition": {"sort": [{"field": medida["field"], "direction": "Descending"}]}},
            "objects": {"labels": [{"properties": {"show": lit("true"), "fontSize": lit("12D"), "color": cor("#111111"),
                                                   "labelDisplayUnits": lit("1D"), "labelPrecision": lit("1L")}}],
                        # cascata sem vermelho: o destaque da página fica em outro visual (padrão: um por página)
                        "sentimentColors": [{"properties": {"increaseFill": cor("#8A8683"), "decreaseFill": cor("#C9C5C1"),
                                                            "totalFill": cor("#111111")}}],
                        "legend": [{"properties": {"show": lit("false")}}]},
            "visualContainerObjects": titulo(titulo_), "drillFilterOtherVisuals": True},
            sem_ruptura_fora(categoria))

    def moldura(self, pagina_pergunta, proximo=None):
        """Topo escuro (amostra B escolhida pelo Sérgio): faixa #111111, logo, nome em Georgia, menu claro."""
        self.faixa("topo", 0, 0, 1920, 96, "#111111", atras=True)
        self.imagem("logo_img", 32, 18, 60, 60, "logo-vasco-mercados.png")
        self.texto("marca", 100, 22, 320, 52, "Vasco Mercados", 20, False, "#FFFFFF", fonte=TITULO)
        txt = lambda c, extra=None: {"properties": {"fontColor": cor(c), **(extra or {})}}
        self.add("nav", 460, 22, 1430, 52, {"visualType": "pageNavigator", "objects": {
            "text": [{"properties": {"fontFamily": lit(f"'{CORPO}'"), "fontSize": lit("12D"), "fontColor": cor("#C9C5C1")},
                      "selector": {"id": "default"}},
                     {**txt("#FFFFFF"), "selector": {"id": "hover"}},
                     {**txt("#FFFFFF", {"bold": lit("true")}), "selector": {"id": "selected"}}],
            "fill": [{"properties": {"show": lit("false")}}], "outline": [{"properties": {"show": lit("false")}}],
            "accentBar": [{"properties": {"show": lit("true"), "position": lit("'Bottom'"), "color": cor("#D62828"),
                                          "width": lit("2D")}, "selector": {"id": "selected"}}]},
            "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True})
        self.botao("logo", 0, 0, 420, 92, "p0inicio")
        if proximo:
            self.botao("prox", 1588, 1032, 300, 40, proximo[0], f"Próximo: {proximo[1]} →", None, "#111111", pt=12)
        self.texto("rod", 32, 1040, 1540, 32,
                   "Empresa fictícia. Vendas e preços reais do M5 (Walmart, CC BY 4.0); estoque, CD, pedidos e "
                   "fornecedores são simulados. Hoje = 22/05/2016.", 11, False, "#4A4745")
        self.texto("per", 32, 116, 1856, 56, pagina_pergunta, 22, False, fonte=TITULO)

    def gravar(self):
        pasta = RP / "definition" / "pages" / self.pid
        escrever(pasta / "page.json", json.dumps({
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
            "name": self.pid, "displayName": self.nome, "displayOption": "FitToPage", "height": 1080, "width": 1920},
            indent=2, ensure_ascii=False))
        for v in self.visuais:
            escrever(pasta / "visuals" / v["name"] / "visual.json", json.dumps(v, indent=2, ensure_ascii=False))


PAGINAS = [("p0inicio", "Início", "Início"), ("p1visaogeral", "Visão geral", "Visão geral: quanto falta hoje"),
           ("p2area", "Por área", "Ruptura por área: o que cada área resolve"),
           ("p3perda", "Perda de venda", "Perda de venda e ruptura de venda"),
           ("p4desbal", "Transferências", "Desbalanceamento: transferências entre lojas"),
           ("p5estoque", "Estoque", "Gestão de estoque: curva, DDV e prazo"),
           ("p6lojas", "Lojas", "Lojas e regiões"), ("p7fornecedores", "Fornecedores", "Fornecedores e compradores"),
           ("p8detalhe", "Detalhe", "Detalhe de cada produto e loja")]
E = "fato_estoque_hoje"


def _nova(i, pergunta):
    pid, nome, _ = PAGINAS[i]
    p = Pagina(pid, nome)
    p.moldura(pergunta, PAGINAS[(i + 1) % len(PAGINAS)][:2])
    return p


def _cartoes(p, y, h, itens, x0=32, largura=1856, gap=24, destaque=None):
    """Fila de cartões do mesmo tamanho: itens = [(medida, rótulo, entidade)]; destaque = índice do número em vermelho."""
    n = len(itens)
    w = (largura - gap * (n - 1)) / n
    p.bloco("num", x0, y, largura, h, "#111111")   # um cartão preto para a linha inteira de números
    for k, (medida, rotulo, ent) in enumerate(itens):
        p.cartao(f"c{k}", round(x0 + k * (w + gap)), y, round(w), h, medida, rotulo, ent,
                 cor_valor="#D62828" if k == destaque else "#FFFFFF")


def paginas():
    ps = []
    # 0. Início
    p = _nova(0, "Gestão de estoque: o que falta, quanto custa e onde o estoque está fora do lugar")
    p.texto("int", 32, 170, 1856, 40,
            "Cada produto ativo zerado numa loja recebe uma causa e uma área responsável, seguindo as perguntas abaixo. "
            "As outras páginas mostram a perda em dinheiro, o estoque parado e o que fazer.", 14, False, "#4A4745")
    p.bloco("flu", 16, 220, 1162, 808)    # bloco do fluxograma
    p.bloco("nav", 1194, 220, 710, 412)   # cartão branco da lista de páginas
    p.bloco("num", 1194, 648, 710, 380, "#111111")   # cartão preto dos números
    p.texto("tfl", 32, 228, 1130, 40, "Quem responde por um item zerado", 18, False, fonte=TITULO)
    p.imagem("flu", 32, 272, 1130, 748, "fluxograma.png")
    p.texto("tnv", 1210, 228, 678, 40, "Por onde começar", 18, False, fonte=TITULO)
    for k in range(1, len(PAGINAS)):
        pid, _, longo = PAGINAS[k]
        p.botao(f"b{k}", 1210, 272 + (k - 1) * 44, 678, 40, pid, f"{k}. {longo}  →", None, "#111111", pt=13,
                negrito=False, alinhar="left")
    # números de hoje, soltos: ruptura total (o destaque, em vermelho), 4 áreas e ruptura de venda (Loja)
    p.texto("tnu", 1210, 656, 678, 32, "Hoje: pontos de ruptura (loja × produto); ruptura de venda à parte", 13, True, "#C9C5C1")
    pecas = [("Ruptura loja x produto %", "Ruptura total"), ("Ruptura Compras", "Compras"),
             ("Ruptura Supply", "Supply"), ("Ruptura Logística", "Logística"),
             ("Ruptura Fornecedor", "Fornecedor"), ("Ruptura de venda %", "Venda (à parte)")]
    lw, lh = 220, 140
    for k, (medida, nome) in enumerate(pecas):
        x, y = 1210 + (k % 3) * (lw + 9), 700 + (k // 3) * (lh + 16)
        p.cartao(f"v{k}", x, y, lw, lh, medida, nome, cor_valor="#D62828" if k == 0 else "#FFFFFF")
    ps.append(p)

    # 1. Visão geral
    p = _nova(1, "Quanto está faltando hoje, quanto isso custa e de quem é a vez de agir?")
    p.filtro("reg", 32, 200, 620, 186, "dim_loja", "regiao_nome", "Região")
    larg = 284
    xs = [680 + i * (larg + 24) for i in range(4)]
    p.bloco("num", 680, 200, 1208, 186, "#111111")
    p.cartao("c1", xs[0], 200, larg, 186, "Ruptura loja x produto %", "Ruptura loja × produto")
    p.cartao("c2", xs[1], 200, larg, 186, "Ruptura total %", "Ruptura total (alguma loja)")
    p.cartao("c3", xs[2], 200, larg, 186, "Itens zerados", "Itens zerados hoje")
    p.cartao("c4", xs[3], 200, larg, 186, "Perda até hoje", "Perda de venda até hoje")
    p.grafico("cau", "clusteredBarChart", 32, 410, 620, 610, C("dim_causa", "causa", None, True),
              M(E, "Itens zerados", "Itens zerados"), "Itens zerados por causa",
              cor_medida=("dim_causa", "Cor da causa"))
    p.grafico("dia", "lineChart", 680, 410, 1208, 293, C("dim_data", "data", "Dia", True),
              M("fato_ruptura_diaria", "Ruptura diária %", "Ruptura diária %"),
              "Ruptura por dia, últimos 90 dias (loja × produto)", rotulos=False, ordenar_por=C("dim_data", "data"),
              cor_fixa="#111111")
    p.grafico("sem", "clusteredColumnChart", 680, 727, 1208, 293, C("dim_data", "dia_semana", "Dia da semana", True),
              M("fato_ruptura_diaria", "Ruptura diária %", "Ruptura média %"),
              "Ruptura média por dia da semana", ordenar_por=C("dim_data", "dia_semana_num"), cor_fixa="#111111")
    ps.append(p)

    # 2. Ruptura por área
    p = _nova(2, "O que cada área precisa resolver hoje?")
    p.filtro("dono", 32, 200, 280, 280, "dim_causa", "dono", "Área responsável")
    p.filtro("loja", 32, 500, 280, 520, "dim_loja", "loja", "Loja")
    p.cascata("cas", 340, 200, 1548, 360, C("dim_causa", "dono", "Área", True),
              M(E, "Ruptura da área (p.p.)", "Ruptura (p.p.)"),
              "Como a ruptura de hoje se forma: pontos percentuais de cada área até o total")
    p.grafico("abc", "clusteredColumnChart", 1404, 580, 484, 440, C(E, "curva", "Curva", True),
              M(E, "Itens zerados", "Itens zerados"),
              "Itens zerados por curva ABC (A = maior faturamento)", ordenar_por=C(E, "curva"), cor_fixa="#8A8683",
              cores_cat={"A": "#D62828"})   # destaque da página: os zerados curva A (os que mais vendem)
    p.tabela("lis", 340, 580, 1040, 440, [
        C("dim_causa", "dono", "Área"), C("dim_causa", "causa", "Causa"), C("fato_rupturas_hoje", "subtipo", "Detalhe"),
        C("dim_loja", "loja", "Loja"), C("dim_produto", "produto", "Produto"),
        C("dim_produto", "departamento", "Departamento"), C("fato_rupturas_hoje", "curva", "Curva"),
        C("fato_rupturas_hoje", "ideal_cx", "Ideal (cx)"), C("fato_rupturas_hoje", "em_transito", "Em trânsito"),
        C("fato_rupturas_hoje", "reposicao_aberta", "Pedido de reposição")],
        "Itens zerados hoje: lista de ação por área", pt=13, larguras=[1.1, 1.1, 1.4, 0.7, 1.8, 1.6, 0.7, 0.9, 1, 1.4])
    ps.append(p)

    # 3. Perda e ruptura de venda
    p = _nova(3, "Quanto a ruptura custa em venda, e onde o produto existe no sistema mas não vende?")
    _cartoes(p, 200, 140, [("Perda até hoje", "Perda de venda até hoje", E),
                           ("Perda projetada", "Ainda a perder até o produto voltar", E),
                           ("Ruptura de venda (itens)", "Itens com ruptura de venda (dono: Loja)", E),
                           ("Venda perdida na gôndola", "Venda que não aconteceu na gôndola", E)], destaque=0)
    p.texto("nota", 32, 346, 1856, 48,
            "Como ler: perda = dias zerado × venda média diária dos últimos 90 dias × preço de hoje (US$, preço do M5); "
            "a perder = dias até a volta prevista. Ruptura de venda = tem estoque e não vende há mais de 3 (A), 7 (B) "
            "ou 14 (C) dias, com venda esperada de 3 unidades ou mais. Ela fica fora da taxa de ruptura.",
            11, False, "#4A4745")
    perdas_ = [M(E, "Perda até hoje", "Perdido"), M(E, "Perda projetada", "A perder")]
    cores_ = ["#111111", "#8A8683"]
    p.empilhado("par", 32, 400, 440, 300, C("dim_causa", "dono", "Área", True), perdas_, cores_,
                "Perda de venda por área (US$)")
    p.empilhado("pde", 492, 400, 440, 300, C("dim_produto", "departamento", "Departamento", True), perdas_, cores_,
                "Perda de venda por departamento (US$)")
    p.empilhado("plo", 32, 720, 900, 300, C("dim_loja", "loja", "Loja", True), perdas_, cores_,
                "Perda de venda por loja (US$)", tipo="columnChart", rotulos=False)
    R = "fato_ruptura_venda"
    p.tabela("rdv", 956, 400, 932, 620, [
        C(R, "loja", "Loja"), C(R, "produto", "Produto"), C(R, "curva", "Curva"),
        C(R, "estoque_loja_un", "Estoque (un)"), C(R, "dias_sem_venda", "Dias sem venda"),
        C(R, "venda_media_un", "Venda média/dia"), M(R, "Venda perdida (item)", "Venda perdida (US$)")],
        "Ruptura de venda: produtos para a loja conferir na gôndola", M(R, "Venda perdida (item)"), pt=12,
        larguras=[0.8, 1.9, 0.7, 1, 1.1, 1.2, 1.3])
    ps.append(p)

    # 4. Desbalanceamento
    p = _nova(4, "Que transferências entre lojas resolvem a falta mais rápido?")
    T_ = "fato_transferencia"
    p.filtro("reg", 32, 200, 440, 186, "dim_loja", "regiao_nome", "Região (loja que recebe)")
    _cartoes(p, 200, 186, [("Transferências", "Transferências sugeridas", T_),
                           ("Caixas a transferir", "Caixas a transferir", T_),
                           ("Perda evitada", "Perda evitada se fizer todas (US$)", T_)], x0=496, largura=1392,
             destaque=2)
    p.texto("nota", 32, 392, 1856, 48,
            "Como ler: primeiro os itens zerados por desbalanceamento, pela perda evitada (transferir amanhã em vez de "
            "esperar a compra do CD); depois itens curva A abaixo do ideal que o abastecimento normal não resolve. "
            "A origem é a loja da mesma região com mais caixas acima do ideal; uma sobra não é usada duas vezes.",
            11, False, "#4A4745")
    p.tabela("tra", 32, 448, 1240, 572, [
        C(T_, "prioridade", "Prioridade"), C("dim_loja", "regiao_nome", "Região"), C(T_, "produto", "Produto"),
        C(T_, "loja_origem", "De"), C(T_, "loja_destino", "Para"), C(T_, "caixas", "Caixas"),
        C(T_, "tipo", "Situação no destino"), C(T_, "perda_evitada", "Perda evitada (US$)")],
        "Transferências sugeridas, em ordem de prioridade", C(T_, "prioridade"), pt=13,
        larguras=[0.9, 1.1, 1.9, 0.7, 0.7, 0.7, 1.4, 1.2], direcao="Ascending")
    p.tabela("par", 1296, 448, 592, 572, [
        C(T_, "loja_origem", "De"), C(T_, "loja_destino", "Para"), M(T_, "Transferências", "Transferências"),
        M(T_, "Caixas a transferir", "Caixas"), M(T_, "Perda evitada", "Perda evitada")],
        "Resumo por par de lojas", M(T_, "Caixas a transferir"), pt=13, larguras=[0.8, 0.8, 1.3, 0.9, 1.3])
    ps.append(p)

    # 5. Gestão de estoque
    p = _nova(5, "O estoque está do tamanho certo para o que vendemos?")
    P_ = "fato_estoque_produto"
    _cartoes(p, 200, 140, [("Valor do estoque (custo)", "Valor do estoque, lojas + CD (US$ a custo)", P_),
                           ("% do valor em curva A", "Do valor do estoque em produtos curva A", P_),
                           ("% vende antes de pagar", "Do valor que vende antes de pagar o fornecedor", P_),
                           ("Valor acima do ideal", "Dinheiro parado acima do ideal nas lojas", E)])
    p.texto("nota", 32, 346, 1856, 48,
            "Como ler: custo = preço × (1 − margem), com margem simulada de 25% (FOODS), 35% (HOUSEHOLD) e 40% (HOBBIES). "
            "Curva do grupo pela venda de 90 dias em todas as lojas (80/15/5). DDV = estoque ÷ venda média diária; "
            "vende antes de pagar quando o DDV é menor que o prazo de pagamento do fornecedor (simulado).",
            11, False, "#4A4745")
    # duas roscas, uma dentro da outra: fora = % da venda (o que deveria ser), dentro = % do valor do estoque (real)
    cat = C("dim_produto", "curva_grupo", "Curva do grupo", True)
    cores_c = {"A": "#111111", "B": "#8A8683", "C": "#C9C5C1"}   # destaque da página: lojas "acima" (fai)

    def rosca(nome, x, y, w, h, medida, legenda, rotulos, tipo="donutChart"):
        pontos = [{"properties": {"fill": cor(c_)}, "selector": {"data": [{"scopeId": {"Comparison": {
            "ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "dim_produto"}},
                                                      "Property": "curva_grupo"}},
            "Right": {"Literal": {"Value": f"'{k}'"}}}}}]}} for k, c_ in cores_c.items()]
        vis = {"visualType": tipo, "query": {"queryState": {"Category": {"projections": [cat]},
               "Y": {"projections": [medida]}}, "sortDefinition": {"sort": [{"field": cat["field"], "direction": "Ascending"}]}},
               "objects": {"dataPoint": pontos,
                           "legend": [{"properties": {"show": lit(str(legenda).lower()), "position": lit("'Top'"),
                                                      "fontSize": lit("11D")}}],
                           "labels": [{"properties": {"show": lit(str(rotulos).lower()), "fontSize": lit("10D"),
                                                      "color": cor("#FFFFFF")}}]},
               "visualContainerObjects": SEM_CAIXA, "drillFilterOtherVisuals": True}
        p.add(nome, x, y, w, h, vis, sem_ruptura_fora(cat))

    p.bloco("cur", 32, 400, 900, 300)   # roscas + tabela da curva num bloco só
    p.texto("curt", 48, 408, 860, 32, "Curva do grupo: venda (anel de fora) × valor do estoque (anel de dentro)", 14, False,
            fonte=TITULO)   # título de visual: Georgia, como os outros
    rosca("curo", 60, 440, 250, 256, M(P_, "% da venda do grupo", "% da venda"), True, False)
    rosca("curi", 104, 512, 180, 180, M(P_, "% do valor do estoque", "% do valor do estoque"), False, False,
          tipo="pieChart")
    p.tabela("curx", 340, 452, 570, 230, [C("dim_produto", "curva_grupo", "Curva do grupo"), M(P_, "% da venda do grupo", "Venda (deveria ser)"),
                                         M(P_, "% do valor do estoque", "Valor do estoque (real)")],
             "", ordem=C("dim_produto", "curva_grupo"), pt=13, direcao="Ascending")
    p.agrupado("ddv", 956, 400, 932, 300, C("dim_produto", "departamento", "Departamento", True),
               [M(P_, "DDV (dias)", "DDV (dias)"), M(P_, "Prazo de pagamento ponderado (dias)", "Prazo de pagamento (dias)")],
               ["#111111", "#C9C5C1"], "Dias de venda em estoque × prazo de pagamento, por departamento", tipo="clusteredBarChart")
    p.empilhado("pag", 32, 720, 900, 300, C("dim_produto", "departamento", "Departamento", True),
                [M(P_, "Valor que vende antes de pagar", "Vende antes de pagar"),
                 M(P_, "Valor que paga antes de vender", "Paga antes de vender")],
                ["#111111", "#8A8683"], "Valor do estoque: vende antes ou paga antes? (US$ a custo)",
                tipo="hundredPercentStackedBarChart")
    p.empilhado("fai", 956, 720, 932, 300, C("dim_loja", "loja", "Loja", True),
                [M(E, "Itens abaixo", "Abaixo do ideal"), M(E, "Itens ok", "No ideal"),
                 M(E, "Itens acima", "Acima (mais de 1,5×)")],
                ["#111111", "#8A8683", "#D62828"], "Lojas desreguladas: itens com estoque abaixo, no ou acima do ideal",
                tipo="hundredPercentStackedColumnChart", ordenar_por=C("dim_loja", "loja"))
    ps.append(p)

    # 6. Lojas e regiões
    p = _nova(6, "Onde a ruptura está concentrada, e quais lojas estão com estoque desregulado?")
    p.grafico("loj", "clusteredBarChart", 32, 200, 900, 400, C("dim_loja", "loja", None, True),
              M(E, "Ruptura loja x produto %", "Ruptura %"), "Ruptura por loja", cor_fixa="#111111")
    p.tabela("tab", 32, 620, 900, 400, [
        C("dim_loja", "loja", "Loja"), C("dim_loja", "cd", "CD"), M(E, "Itens zerados", "Zerados"),
        M(E, "Ruptura loja x produto %", "Ruptura %"), M(E, "Itens abaixo %", "Abaixo %"),
        M(E, "Itens acima %", "Acima %"), M(E, "Valor acima do ideal", "Parado (US$)")],
        "Resumo por loja (abaixo/acima do ideal entre itens com estoque)", M(E, "Ruptura loja x produto %"), pt=12,
        larguras=[0.8, 1.6, 1, 1.1, 1.1, 1.1, 1.4])
    p.add("map", 960, 200, 600, 400, {"visualType": "filledMap", "query": {"queryState": {
        "Category": {"projections": [C("dim_loja", "estado_mapa", "Estado", True)]},
        "Tooltips": {"projections": [M(E, "Ruptura loja x produto %", "Ruptura %")]}}},
        "objects": {"dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": {"Measure": {
            "Expression": {"SourceRef": {"Entity": "dim_loja"}}, "Property": "Cor da região"}}}}}},
            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
            "categoryLabels": [{"properties": {"show": lit("true")}}],
            "mapStyles": [{"properties": {"mapTheme": lit("'grayscale'")}}]},
        "visualContainerObjects": titulo("Ruptura por estado (um CD por estado)"), "drillFilterOtherVisuals": True})
    p.tabela("rtb", 1580, 200, 308, 400, [C("dim_loja", "regiao_nome", "Estado"),
                                           M(E, "Ruptura loja x produto %", "Ruptura")],
             "Ruptura por estado", M(E, "Ruptura loja x produto %"), pt=16, larguras=[1.3, 1])
    p.cascata("dep", 960, 620, 928, 400, C("dim_produto", "departamento", "Departamento", True),
              M(E, "Ruptura da área (p.p.)", "Ruptura (p.p.)"),
              "Como a ruptura se forma por departamento (pontos percentuais até o total)")
    ps.append(p)

    # 7. Fornecedores e compradores
    p = _nova(7, "Quais fornecedores e compradores pesam mais na ruptura e na perda de venda?")
    p.tabela("for", 32, 200, 1240, 520, [
        C("dim_fornecedor", "fornecedor", "Fornecedor"), C("dim_fornecedor", "curva_fornecedor", "Curva"),
        M("dim_fornecedor", "Prazo médio (dias)", "Prazo entrega"),
        M("dim_fornecedor", "Prazo de pagamento (dias)", "Prazo pagamento"),
        M("fato_pedido_compra_aberto", "Pedidos em aberto", "Pedidos abertos"),
        M("fato_pedido_compra_aberto", "Pedidos atrasados", "Atrasados"),
        M(E, "Itens zerados", "Zerados"), M(E, "Perda até hoje", "Perda até hoje")],
        "Fornecedores: curva no grupo, prazos, pedidos e impacto", M(E, "Perda até hoje"), pt=12,
        larguras=[1.3, 0.7, 1, 1.1, 1.1, 0.9, 0.9, 1.2])
    p.grafico("pcf", "clusteredColumnChart", 1296, 200, 592, 520,
              C("dim_fornecedor", "curva_fornecedor", "Curva do fornecedor", True), M(E, "Perda até hoje", "Perda até hoje"),
              "Perda de venda até hoje por curva do fornecedor (US$)", ordenar_por=C("dim_fornecedor", "curva_fornecedor"),
              cor_fixa="#111111")
    p.tabela("com", 32, 744, 860, 276, [
        C("dim_comprador", "comprador", "Comprador"), C("dim_comprador", "departamentos", "Departamentos"),
        M(E, "Ruptura loja x produto %", "Ruptura %"), M(E, "Zerados por Compras", "Zerados por Compras"),
        M(E, "Curva A zerados", "Curva A zerados"), M(E, "Perda até hoje", "Perda até hoje")],
        "Compradores: ruptura dos departamentos de cada um", M(E, "Perda até hoje"), pt=12,
        larguras=[1, 1.8, 0.8, 1.2, 1.1, 1.1])
    p.matriz("mat", 916, 744, 972, 276, C("dim_comprador", "comprador", "Comprador"),
             C("dim_fornecedor", "curva_fornecedor", "Curva do fornecedor"),
             [M(E, "Ruptura loja x produto %", "Ruptura"), M(E, "Perda até hoje", "Perda (US$)")],
             "Comprador × curva do fornecedor: ruptura e perda até hoje", pt=12)
    ps.append(p)

    # 8. Detalhe
    p = _nova(8, "Por que este produto está zerado nesta loja, e quando ele volta?")
    p.filtro("loja", 32, 200, 600, 96, "dim_loja", "loja", "Loja", modo="Dropdown")
    p.filtro("cat", 656, 200, 600, 96, "dim_produto", "categoria", "Categoria", modo="Dropdown")
    p.filtro("cau", 1280, 200, 608, 96, "dim_causa", "causa", "Causa", modo="Dropdown")
    p.tabela("det", 32, 316, 1856, 444, [
        C("dim_loja", "loja", "Loja"), C("dim_produto", "produto", "Produto"), C(E, "curva", "Curva"),
        C(E, "estoque_loja_cx", "Estoque (cx)"), C(E, "ideal_cx", "Ideal (cx)"),
        C(E, "em_transito", "Em trânsito"), C(E, "reposicao_aberta", "Pedido reposição"),
        C("dim_produto", "entrega_direta", "Entrega direta"), C("dim_causa", "causa", "Causa"),
        C(E, "subtipo", "Detalhe"), C(E, "dias_zerado", "Dias zerado"), C(E, "volta_prevista", "Volta prevista"),
        C(E, "perda_ate_hoje", "Perda até hoje"), C(E, "ddv_produto", "DDV produto")], "Estoque de cada produto em cada loja",
        C(E, "perda_ate_hoje"), pt=12, larguras=[0.7, 1.6, 0.6, 0.9, 0.8, 0.9, 1.1, 1, 1.0, 1.2, 0.9, 1.1, 1.1, 0.9])
    p.agrupado("abc", 32, 780, 1856, 240, C(E, "curva", "Curva da loja", True),
               [M(E, "% da venda", "% da venda"), M(E, "% dos zerados", "% dos itens zerados")],
               ["#111111", "#D62828"], "Curva ABC da loja: parte da venda × parte da ruptura",
               ordenar_por=C(E, "curva"))
    ps.append(p)
    return ps


TEMA = "tema-vasco.json"   # auxiliar/padrao-paineis/powerbi/


def report_json() -> dict:
    versao = {"visual": "2.14.0", "report": "3.4.0", "page": "2.3.1"}
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json",
        "themeCollection": {"baseTheme": {"name": "Fluent2-CY26SU10", "reportVersionAtImport": versao, "type": "SharedResources"},
                            "customTheme": {"name": TEMA, "reportVersionAtImport": versao,
                                            "type": "RegisteredResources"}},
        "objects": {"section": [{"properties": {"verticalAlignment": lit("'Top'")}}],
                    "outspacePane": [{"properties": {"expanded": lit("false")}}]},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources", "items": [
                {"name": "Fluent2-CY26SU10", "path": "BaseThemes/Fluent2-CY26SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [
                {"name": "logo-vasco-mercados.png", "path": "logo-vasco-mercados.png", "type": "Image"},
                *[{"name": a, "path": a, "type": "Image"} for a in IMAGENS],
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
    ps = paginas()
    escrever(d / "pages" / "pages.json", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.pid for p in ps], "activePageName": ps[0].pid}, indent=2))
    for p in ps:
        p.gravar()
    rr = RP / "StaticResources" / "RegisteredResources"
    rr.mkdir(parents=True, exist_ok=True)
    shutil.copy(MARCA / "logo-512.png", rr / "logo-vasco-mercados.png")
    shutil.copy(PADRAO / "powerbi" / TEMA, rr / TEMA)
    for a in IMAGENS:
        shutil.copy(RAIZ / "assets" / "icones" / a, rr / a)
    bt = RP / "StaticResources" / "SharedResources" / "BaseThemes"
    bt.mkdir(parents=True, exist_ok=True)
    shutil.copy(EXEMPLO / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU10.json", bt / "Fluent2-CY26SU10.json")


def main():
    for pasta in (SM, RP):
        if pasta.exists():
            shutil.rmtree(pasta)
    gerar_modelo()
    gerar_relatorio()
    print("PBIP gerado em", PBI)


if __name__ == "__main__":
    main()
