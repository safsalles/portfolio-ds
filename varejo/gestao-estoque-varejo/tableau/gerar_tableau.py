"""Gera o painel de gestão de estoque no Tableau, em português e em inglês, com as mesmas 9 páginas do Power BI.

Passos:
  1. tabelas do painel em tableau/dados-<idioma>.xlsx, a partir dos CSV de powerbi/dados/ (os mesmos do Power BI)
  2. fundo de cada página em tableau/fundos-<idioma>/ (topo, pergunta, cartões, textos fixos), desenhado em Pillow
  3. pasta de trabalho com gráficos, tabelas, números e filtros por cima dos fundos

Onde o Tableau não tem o mesmo gráfico do Power BI, vai o equivalente mais próximo:
  - cascata (Por área, Lojas): barras de Gantt com soma acumulada e a barra do total
  - roscas da curva do grupo (Estoque): duas barras 100% empilhadas, venda × valor do estoque
  - mapa por estado (Lojas): barras por estado, com as mesmas cores do mapa
  - colunas agrupadas da curva ABC (Detalhe): dois gráficos lado a lado, % da venda e % dos itens zerados
  - matriz comprador × curva do fornecedor: tabela com uma coluna por curva e medida

Uso: python tableau/gerar_tableau.py [pt|en]   (sem argumento, gera os dois)
Ao abrir no Tableau Public: "Gerar novamente a extração" em cada fonte. O .twb tem caminhos desta máquina e fica
fora do git; o script o refaz.
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd
from PIL import Image

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PORTFOLIO = RAIZ.parents[1]
DADOS_PBI = RAIZ / "powerbi" / "dados"
sys.path.insert(0, str(PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau"))
sys.path.insert(0, str(RAIZ))
from traduzir_en import DADOS as DADOS_EN, MEDIDAS as MEDIDAS_EN, TEXTOS as TEXTOS_EN  # noqa: E402
from vasco_fundo import CINZA_TXT, Marca, Pagina, PRETO, S, VERMELHO, menu_caixas  # noqa: E402
from vasco_twb import (Calc, Col, Eixo, Filtro, Fonte, Painel, Planilha, CINZA_CLARO, gerar, kpi)  # noqa: E402

CINZA = "#8A8683"
ROSA = "#E5605F"
SX, SY = 1400 / 1920, 800 / 1080   # da página do Power BI (1920x1080) para a do Tableau (1400x800)
LOGO = PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "mercados" / "logo-512.png"

# textos deste painel que não existem no traduzir_en.py (o resto vem de lá)
EXTRA_EN = {
    "Vasco Mercados": "Vasco Markets",
    "Voltar ao início »": "Back to home »",
    "Próximo": "Next",
    "Hoje: pontos de ruptura (loja × produto); ruptura de venda à parte":
        "Today: stockout points (store × product); sales gap shown separately",
    "Compras": "Purchasing", "Supply": "Supply", "Logística": "Logistics", "Fornecedor": "Supplier",
    "Total": "Total", "Nº": "#",
    "Venda (deveria ser)": "Sales (should be)", "Valor do estoque (real)": "Stock value (actual)",
    "DDV (dias)": "DOS (days)", "Prazo de pagamento (dias)": "Payment terms (days)",
    "Curva do grupo: % da venda × % do valor do estoque": "Group curve: % of sales × % of stock value",
    "Cada barra soma 100%: em cima a venda de 90 dias (o que deveria ser), embaixo o valor do estoque (o real).":
        "Each bar adds to 100%: on top the 90-day sales (what it should be), below the stock value (actual).",
    "Ruptura por estado (cor do mapa do Power BI)": "Stockout by state (Power BI map colors)",
    "Vermelho: 5% ou mais; rosa: de 4% a 5%; cinza: abaixo de 4%.": "Red: 5% or more; pink: 4% to 5%; grey: below 4%.",
    "% da venda": "% of sales", "% dos itens zerados": "% of stockouts",
    "Curva ABC da loja: parte da venda (preto) × parte da ruptura (vermelho)":
        "Store ABC curve: share of sales (black) × share of stockouts (red)",
    "% da venda diária, por curva da loja": "% of daily sales, by store curve",
    "% dos itens zerados, por curva da loja": "% of stockouts, by store curve",
    "Venda média/dia": "Avg sales/day",
    "Perda (US$)": "Lost sales (USD)",
    "Ruptura": "Stockout",
    "Total da ruptura": "Total stockout",
    "Pedido reposição": "Restock order",
    "Cinza: pontos de cada área; preto: o total.": "Grey: points from each area; black: the total.",
    "Cinza: pontos de cada departamento; preto: o total.": "Grey: points from each department; black: the total.",
    "Sim": "Yes", "Não": "No",
    "DDV": "DOS", "Prazo": "Terms",
    "Itens zerados": "Stockouts", "Perda": "Lost sales", "CD": "DC", "Reposição": "Restock",
    "Valor do estoque, lojas + CD (US$ a custo)": "Stock value, stores + DC (USD at cost)",
}


class Idioma:
    def __init__(self, cod):
        self.cod, self.en = cod, cod == "en"
        self.faltas = set()

    def t(self, s):
        """Texto da tela no idioma (o português é a chave)."""
        if not self.en:
            return s
        for d in (EXTRA_EN, TEXTOS_EN, DADOS_EN, MEDIDAS_EN):
            if s in d:
                return d[s]
        self.faltas.add(s)
        return s

    def dado(self, v):
        """Valor de texto dos dados (causa, área, região...), como o traduzir_en.py faz nos CSV do Power BI."""
        if not self.en or not isinstance(v, str):
            return v
        if v in DADOS_EN:
            return DADOS_EN[v]
        for pt, en in (("Fornecedor ", "Supplier "), ("Comprador ", "Buyer ")):
            if v.startswith(pt):
                return en + v[len(pt):]
        return v

    # números no formato do idioma
    def num(self, v, casas=0):
        if pd.isna(v):
            return ""
        s = f"{v:,.{casas}f}"
        return s if self.en else s.replace(",", "x").replace(".", ",").replace("x", ".")

    def pct(self, v, casas=1):
        return "" if pd.isna(v) else self.num(v * 100, casas) + "%"

    def usd(self, v, casas=0):
        return "" if pd.isna(v) else ("$" if self.en else "US$ ") + self.num(v, casas)

    @property
    def fmt_usd(self):
        return 'c"$"#,##0' if self.en else 'c"US$ "#,##0'

    def data(self, d):
        return "" if pd.isna(d) else pd.Timestamp(d).strftime("%m/%d/%Y" if self.en else "%d/%m/%Y")


# ---------------------------------------------------------------- 1. dados
def ler(nome):
    return pd.read_csv(DADOS_PBI / f"{nome}.csv", encoding="utf-8")


def preparar(L: Idioma):
    e = ler("fato_estoque_hoje")
    lj, pr, ca = ler("dim_loja"), ler("dim_produto"), ler("dim_causa")
    fo, co = ler("dim_fornecedor"), ler("dim_comprador")
    it = (e.merge(lj[["loja", "regiao_nome", "cd"]], on="loja")
          .merge(pr[["produto", "departamento", "categoria", "fornecedor_id", "comprador_id", "entrega_direta"]],
                 on="produto")
          .merge(ca, on="causa_id")
          .merge(fo[["fornecedor_id", "fornecedor", "curva_fornecedor", "prazo_medio_dias", "prazo_pagamento_dias"]],
                 on="fornecedor_id")
          .merge(co[["comprador_id", "comprador", "departamentos"]], on="comprador_id"))
    assert len(it) == len(e)
    for c in ("causa", "dono", "regiao_nome", "cd", "subtipo", "faixa_ideal", "fornecedor", "comprador"):
        it[c] = it[c].map(L.dado)
    it["venda_dia"] = (it["venda_media_un"] * it["preco"]).where(it["ativo"] == 1, 0.0)
    it["gondola"] = (it["dias_sem_venda"] * it["venda_media_un"] * it["preco"]).where(it["ruptura_venda"] == 1, 0.0)
    it["com_estoque"] = ((it["ativo"] == 1) & (it["estoque_loja_un"] > 0)).astype(int)
    it = it.sort_values(["perda_ate_hoje", "loja", "produto"], ascending=[False, True, True]).reset_index(drop=True)
    it["rank_perda"] = range(1, len(it) + 1)
    rv = it[it["ruptura_venda"] == 1].sort_values(["gondola", "loja", "produto"], ascending=[False, True, True])
    it["rank_gondola"] = pd.Series(range(1, len(rv) + 1), index=rv.index)
    it["perda_txt"] = it["perda_ate_hoje"].map(lambda v: L.usd(v, 2))
    it["gondola_txt"] = it["gondola"].map(lambda v: L.usd(v, 0))
    it["venda_media_txt"] = it["venda_media_un"].map(lambda v: L.num(v, 2))
    it["volta_txt"] = it["volta_prevista"].map(L.data)
    it["ddv_txt"] = it["ddv_produto"].map(lambda v: L.num(v, 0))
    it["entrega_txt"] = it["entrega_direta"].map({1: L.t("Sim"), 0: L.t("Não")})
    it["subtipo"] = it["subtipo"].fillna("")
    itens = it[["rank_perda", "rank_gondola", "loja", "regiao_nome", "cd", "produto", "departamento", "categoria",
                "curva", "ativo", "ruptura", "causa", "dono", "subtipo", "estoque_loja_un", "estoque_loja_cx",
                "ideal_cx", "em_transito", "reposicao_aberta", "entrega_txt", "dias_zerado", "volta_txt",
                "perda_ate_hoje", "perda_txt", "perda_projetada", "dias_sem_venda", "ruptura_venda", "venda_media_txt",
                "gondola", "gondola_txt", "venda_dia", "valor_acima_ideal", "ddv_txt", "com_estoque", "fornecedor",
                "curva_fornecedor", "comprador"]].copy()
    itens["rank_gondola"] = itens["rank_gondola"].fillna(0).astype(int)

    # Visão geral: itens + uma linha por dia e loja (ruptura diária), na mesma aba, para o filtro de região valer nos dois
    dd, at, rd = ler("dim_data"), ler("fato_ativos"), ler("fato_ruptura_diaria")
    dd["dia_semana"] = dd["dia_semana"].map(L.dado)
    grade = dd[["data", "dia_semana", "dia_semana_num"]].merge(lj[["loja", "regiao_nome"]], how="cross")
    grade["regiao_nome"] = grade["regiao_nome"].map(L.dado)
    z = rd.groupby(["data", "loja"], as_index=False)["itens_zerados"].sum()
    grade = grade.merge(z, on=["data", "loja"], how="left").fillna({"itens_zerados": 0})
    grade = grade.merge(at.groupby("loja", as_index=False)["itens_ativos"].sum(), on="loja")
    grade = grade.rename(columns={"itens_zerados": "zerados_dia", "itens_ativos": "ativos_dia"})
    grade["data"] = pd.to_datetime(grade["data"])
    grade["tipo"] = "dia"
    vi = itens[["regiao_nome", "produto", "ativo", "ruptura", "causa", "perda_ate_hoje"]].copy()
    vi["tipo"] = "item"
    visao = pd.concat([vi, grade[["tipo", "regiao_nome", "data", "dia_semana", "dia_semana_num", "zerados_dia",
                                  "ativos_dia"]]], ignore_index=True)

    # zerados (Por área e Lojas): cada zerado aparece duas vezes, uma na barra da área/departamento e outra no total
    zr = it[it["ruptura"] == 1].copy()
    ativos_loja = it.groupby("loja")["ativo"].sum()
    zr["ativos_conta"] = 0
    primeira = ~zr["loja"].duplicated()
    zr.loc[primeira, "ativos_conta"] = zr.loc[primeira, "loja"].map(ativos_loja)
    ordem_dono = {k: i for i, k in enumerate(zr["dono"].value_counts().index)}
    ordem_dep = {k: i for i, k in enumerate(zr["departamento"].value_counts().index)}
    zr["copia"] = 0
    zr["barra"], zr["barra_dep"] = zr["dono"], zr["departamento"]
    zr["ordem_barra"], zr["ordem_dep"] = zr["dono"].map(ordem_dono), zr["departamento"].map(ordem_dep)
    tot = zr.copy()
    tot["copia"], tot["ativos_conta"] = 1, 0
    tot["barra"] = tot["barra_dep"] = L.t("Total")
    tot["ordem_barra"] = tot["ordem_dep"] = 99
    zerados = pd.concat([zr, tot], ignore_index=True)[
        ["copia", "barra", "barra_dep", "ordem_barra", "ordem_dep", "dono", "causa", "subtipo", "loja", "produto",
         "departamento", "curva", "ideal_cx", "em_transito", "reposicao_aberta", "ruptura", "ativos_conta"]]

    # transferências: sugestões e resumo por par, na mesma aba (o filtro de região vale nas duas tabelas)
    tr = ler("fato_transferencia").merge(lj[["loja", "regiao_nome"]], left_on="loja_destino", right_on="loja")
    tr["regiao_nome"] = tr["regiao_nome"].map(L.dado)
    tr["situacao"] = tr["tipo"].map(L.dado)
    tr["perda_txt"] = tr["perda_evitada"].map(lambda v: L.usd(v, 2))
    tr["eh_t"] = 1
    pa = tr.groupby(["regiao_nome", "loja_origem", "loja_destino"], as_index=False).agg(
        n=("produto", "size"), cx=("caixas", "sum"), pe=("perda_evitada", "sum"))
    pa = pa.sort_values(["cx", "n"], ascending=False).reset_index(drop=True)
    pa["ordem_par"] = range(1, len(pa) + 1)
    pa["n_txt"], pa["cx_txt"] = pa["n"].map(L.num), pa["cx"].map(L.num)
    pa["pe_txt"] = pa["pe"].map(lambda v: L.usd(v, 0))
    pa["eh_t"] = 0
    transf = pd.concat([
        tr[["eh_t", "prioridade", "regiao_nome", "produto", "loja_origem", "loja_destino", "caixas", "situacao",
            "perda_evitada", "perda_txt"]],
        pa[["eh_t", "ordem_par", "regiao_nome", "loja_origem", "loja_destino", "n_txt", "cx_txt", "pe_txt"]]],
        ignore_index=True)
    transf["prioridade"] = transf["prioridade"].fillna(0).astype(int)
    transf["ordem_par"] = transf["ordem_par"].fillna(0).astype(int)

    fixos, kpis_estoque = blocos_fixos(L, it, zr)
    tabelas = tabelas_prontas(L, it, fo)
    abas = {"itens": itens, "visao": visao, "zerados": zerados, "transf": transf, "fixos": fixos,
            "tabelas": tabelas}
    xlsx = AQUI / f"dados-{L.cod}.xlsx"
    marca = hashlib.sha256("".join(df.to_csv(index=False) for df in abas.values()).encode()).hexdigest()
    selo = xlsx.with_suffix(".sha256")
    if not (xlsx.exists() and selo.exists() and selo.read_text() == marca):
        with pd.ExcelWriter(xlsx) as xl:
            for nome_aba, df in abas.items():
                df.to_excel(xl, sheet_name=nome_aba, index=False)
        selo.write_text(marca)
    conferir(it, transf, kpis_estoque)
    return xlsx, kpis_estoque


def blocos_fixos(L, it, zr):
    """Números que não mudam com filtro, já no formato longo do gráfico: bloco, grupo (eixo), serie (cor), valor."""
    linhas = []

    def add(bloco, grupo, serie, valor, txt, cor, og, os_):
        linhas.append(dict(bloco=bloco, grupo=grupo, serie=serie, valor=valor, txt=txt, cor=cor, ordem_grupo=og,
                           ordem_serie=os_))

    # perda de venda (Perdido / A perder) por área, departamento e loja
    for bloco, col in (("perda_area", "dono"), ("perda_dep", "departamento"), ("perda_loja", "loja")):
        g = zr.groupby(col)[["perda_ate_hoje", "perda_projetada"]].sum()
        g = g.loc[(g.sum(axis=1)).sort_values(ascending=False).index]
        for i, (k, r) in enumerate(g.iterrows()):
            add(bloco, k, L.t("Perdido"), r["perda_ate_hoje"], L.usd(r["perda_ate_hoje"]), "preto", i, 1)
            add(bloco, k, L.t("A perder"), r["perda_projetada"], L.usd(r["perda_projetada"]), "cinza", i, 2)

    # estoque: curva do grupo, DDV × prazo, vende antes × paga antes
    ep = ler("fato_estoque_produto").merge(ler("dim_produto")[["produto", "departamento", "curva_grupo"]], on="produto")
    venda = ep.groupby("curva_grupo")["venda_90d_usd"].sum() / ep["venda_90d_usd"].sum()
    valor = ep.groupby("curva_grupo")["valor_custo"].sum() / ep["valor_custo"].sum()
    cores_c = {"A": "preto", "B": "cinza", "C": "claro"}
    for og, (nome, s) in enumerate(((L.t("Venda (deveria ser)"), venda), (L.t("Valor do estoque (real)"), valor))):
        for k in "ABC":
            add("curva", nome, k, s[k], L.pct(s[k]), cores_c[k], og, "ABC".index(k))
    com_venda = ep[ep["venda_media_grupo"] > 0]
    ddv = (com_venda.groupby("departamento")[["estoque_lojas_un", "estoque_cd_un"]].sum().sum(axis=1)
           / ep.groupby("departamento")["venda_media_grupo"].sum())
    prazo = (ep.assign(p=ep["valor_custo"] * ep["prazo_pagamento_dias"]).groupby("departamento")["p"].sum()
             / ep.groupby("departamento")["valor_custo"].sum())
    for i, dep in enumerate(ddv.sort_values(ascending=False).index):
        add("ddv", dep, L.t("DDV"), ddv[dep], L.num(ddv[dep]), "preto", i, 1)
        add("ddv", dep, L.t("Prazo"), prazo[dep], L.num(prazo[dep]), "claro", i, 2)
    tot_dep = ep.groupby("departamento")["valor_custo"].sum()
    vende = ep[ep["vende_antes_de_pagar"] == 1].groupby("departamento")["valor_custo"].sum().reindex(tot_dep.index,
                                                                                                    fill_value=0)
    for i, dep in enumerate(vende.sort_values(ascending=False).index):   # como o Power BI: pelo valor que vende antes
        pv = vende[dep] / tot_dep[dep]
        add("pag", dep, L.t("Vende antes de pagar"), pv, L.pct(pv, 2), "preto", i, 1)
        add("pag", dep, L.t("Paga antes de vender"), 1 - pv, L.pct(1 - pv, 2), "cinza", i, 2)

    # lojas: itens com estoque abaixo / no / acima do ideal
    ce = it[it["com_estoque"] == 1]
    for i, loja in enumerate(sorted(it["loja"].unique())):
        c = ce[ce["loja"] == loja]
        n = len(c)
        for j, (fx, nome, cor) in enumerate(((L.dado("abaixo"), "Abaixo do ideal", "preto"),
                                             ("ok", "No ideal", "cinza"),
                                             (L.dado("acima"), "Acima (mais de 1,5×)", "vermelho"))):
            v = (it[(it["loja"] == loja) & (it["faixa_ideal"] == fx)].shape[0]) / n
            add("faixa", loja, L.t(nome), v, L.pct(v, 1), cor, i, j + 1)

    kp = {"valor": ep["valor_custo"].sum(), "curva_a": valor["A"],
          "vende": ep.loc[ep["vende_antes_de_pagar"] == 1, "valor_custo"].sum() / ep["valor_custo"].sum(),
          "acima": it["valor_acima_ideal"].sum()}
    txts = {"valor": L.usd(kp["valor"]), "curva_a": L.pct(kp["curva_a"]), "vende": L.pct(kp["vende"]),
            "acima": L.usd(kp["acima"])}
    for i, (k, v) in enumerate(txts.items()):
        add("kpi", k, "", kp[k], v, "preto", i, 0)
    df = pd.DataFrame(linhas)
    # uma coluna de ordem por bloco: na ordenação o Tableau não respeita o filtro de bloco (MIN pegava outros blocos)
    for b in BLOCOS_ORDEM:
        df[f"o_{b}"] = df["ordem_grupo"].where(df["bloco"] == b)
    return df, kp


BLOCOS_ORDEM = ["perda_area", "perda_dep", "perda_loja", "curva", "ddv", "pag", "faixa"]


def tabelas_prontas(L, it, fo):
    """Tabelas de páginas sem filtro, com os números já formatados (uma aba; cada tabela usa as suas colunas)."""
    partes = []
    ce = it[it["com_estoque"] == 1]
    # resumo por loja
    g = it.groupby(["loja", "cd"]).agg(zer=("ruptura", "sum"), atv=("ativo", "sum"),
                                       parado=("valor_acima_ideal", "sum")).reset_index()
    g["rup"] = g["zer"] / g["atv"]
    n_est = ce.groupby("loja").size()
    g["abaixo"] = g["loja"].map(it[it["faixa_ideal"] == L.dado("abaixo")].groupby("loja").size()) / g["loja"].map(n_est)
    g["acima"] = g["loja"].map(it[it["faixa_ideal"] == L.dado("acima")].groupby("loja").size()) / g["loja"].map(n_est)
    g = g.sort_values("rup", ascending=False).reset_index(drop=True)
    partes.append(pd.DataFrame({"tabela": "lojas", "ordem": range(1, len(g) + 1), "lj_loja": g["loja"],
                                "lj_cd": g["cd"], "lj_zer": g["zer"].map(L.num), "lj_rup": g["rup"].map(L.pct),
                                "lj_abaixo": g["abaixo"].map(L.pct), "lj_acima": g["acima"].map(L.pct),
                                "lj_parado": g["parado"].map(L.usd)}))
    # fornecedores
    pe = ler("fato_pedido_compra_aberto")
    f = fo.copy()
    f["fornecedor"] = f["fornecedor"].map(L.dado)
    f["abertos"] = f["fornecedor_id"].map(pe.groupby("fornecedor_id").size()).fillna(0)
    f["atrasados"] = f["fornecedor_id"].map(pe[pe["atrasado"] == 1].groupby("fornecedor_id").size()).fillna(0)
    f["zer"] = f["fornecedor"].map(it.groupby("fornecedor")["ruptura"].sum()).fillna(0)
    f["perda"] = f["fornecedor"].map(it.groupby("fornecedor")["perda_ate_hoje"].sum()).fillna(0)
    f = f.sort_values("perda", ascending=False).reset_index(drop=True)
    partes.append(pd.DataFrame({"tabela": "fornecedores", "ordem": range(1, len(f) + 1), "fo_nome": f["fornecedor"],
                                "fo_curva": f["curva_fornecedor"], "fo_prazo": f["prazo_medio_dias"].map(lambda v: L.num(v, 1)),
                                "fo_pag": f["prazo_pagamento_dias"].map(L.num), "fo_abertos": f["abertos"].map(L.num),
                                "fo_atrasados": f["atrasados"].map(L.num), "fo_zer": f["zer"].map(L.num),
                                "fo_perda": f["perda"].map(L.usd)}))
    # compradores
    compras = L.dado("Compras")
    c = it.groupby(["comprador"]).agg(
        deps=("departamento", lambda s: ", ".join(sorted(s.unique()))), zer=("ruptura", "sum"), atv=("ativo", "sum"),
        perda=("perda_ate_hoje", "sum")).reset_index()
    c["rup"] = c["zer"] / c["atv"]
    c["compras"] = c["comprador"].map(it[(it["ruptura"] == 1) & (it["dono"] == compras)].groupby("comprador").size()).fillna(0)
    c["curva_a"] = c["comprador"].map(it[(it["ruptura"] == 1) & (it["curva"] == "A")].groupby("comprador").size()).fillna(0)
    c = c.sort_values("perda", ascending=False).reset_index(drop=True)
    partes.append(pd.DataFrame({"tabela": "compradores", "ordem": range(1, len(c) + 1), "co_nome": c["comprador"],
                                "co_deps": c["deps"], "co_rup": c["rup"].map(L.pct), "co_compras": c["compras"].map(L.num),
                                "co_curva_a": c["curva_a"].map(L.num), "co_perda": c["perda"].map(L.usd)}))
    # matriz comprador × curva do fornecedor
    m = it.groupby(["comprador", "curva_fornecedor"]).agg(zer=("ruptura", "sum"), atv=("ativo", "sum"),
                                                          perda=("perda_ate_hoje", "sum"))
    linhas = []
    for i, nome in enumerate(sorted(it["comprador"].unique()) + [L.t("Total")]):
        sub = it if nome == L.t("Total") else it[it["comprador"] == nome]
        lin = {"tabela": "matriz", "ordem": i + 1, "mt_nome": nome}
        for k in "ABC":
            s = sub[sub["curva_fornecedor"] == k]
            tem = len(s) > 0 and s["ativo"].sum() > 0
            # célula sem dado: traço (vazio ou espaço no Excel vira NULL no Tableau)
            lin[f"mt_{k.lower()}_rup"] = L.pct(s["ruptura"].sum() / s["ativo"].sum()) if tem else "–"
            lin[f"mt_{k.lower()}_perda"] = L.usd(s["perda_ate_hoje"].sum()) if tem else "–"
        lin["mt_t_rup"] = L.pct(sub["ruptura"].sum() / sub["ativo"].sum())
        lin["mt_t_perda"] = L.usd(sub["perda_ate_hoje"].sum())
        linhas.append(lin)
    del m
    partes.append(pd.DataFrame(linhas))
    out = pd.concat(partes, ignore_index=True)
    out["um"] = 1
    return out.fillna("")


def conferir(it, transf, ke):
    """Os números das telas do Power BI (docs/telas) saem iguais daqui."""
    t = transf[transf["eh_t"] == 1]
    checks = {
        "ruptura loja x produto 4,5%": round(it["ruptura"].sum() / it["ativo"].sum(), 3) == 0.045,
        "ruptura total 24,0%": round(it.loc[it["ruptura"] == 1, "produto"].nunique()
                                     / it.loc[it["ativo"] == 1, "produto"].nunique(), 3) == 0.240,
        "1.315 zerados": it["ruptura"].sum() == 1315,
        "perda US$ 90.411": round(it["perda_ate_hoje"].sum()) == 90411,
        "a perder US$ 31.339": round(it["perda_projetada"].sum()) == 31339,
        "986 ruptura de venda": it["ruptura_venda"].sum() == 986,
        "gôndola US$ 55.478": round(it["gondola"].sum()) == 55478,
        "360 transferências": len(t) == 360, "464 caixas": t["caixas"].sum() == 464,
        "perda evitada US$ 3.849": round(t["perda_evitada"].sum()) == 3849,
        "estoque US$ 4.408.378": round(ke["valor"]) == 4408378, "curva A 48,7%": round(ke["curva_a"], 3) == 0.487,
        "vende antes 33,0%": round(ke["vende"], 3) == 0.330, "parado US$ 495.311": round(ke["acima"]) == 495311,
    }
    ruins = [k for k, ok in checks.items() if not ok]
    if ruins:
        raise AssertionError("números diferentes do Power BI: " + "; ".join(ruins))
    print(f"conferido: {len(checks)} números iguais aos do Power BI")


# ---------------------------------------------------------------- 2. fontes
def fontes(L: Idioma, xlsx):
    R, I, S_, D = "real", "integer", "string", "date"
    t = L.t
    pre = "stock_" if L.en else "estoque_"
    usd = L.fmt_usd
    pp = lambda dono: f'SUM(IF [dono] = "{L.dado(dono)}" THEN [ruptura] END) / SUM([ativo])'
    it = Fonte("itens", xlsx, [
        Col("rank_perda", I, legenda="Nº"), Col("rank_gondola", I, legenda="Nº "), Col("loja", S_, legenda=t("Loja")),
        Col("regiao_nome", S_, legenda=t("Estado")), Col("cd", S_, legenda="DC" if L.en else "CD"),
        Col("produto", S_, legenda=t("Produto")), Col("departamento", S_, legenda=t("Departamento")),
        Col("categoria", S_, legenda=t("Categoria")), Col("curva", S_, legenda=t("Curva")),
        Col("ativo", I, "measure"), Col("ruptura", I, "measure"), Col("causa", S_, legenda=t("Causa")),
        Col("dono", S_, legenda=t("Área")), Col("subtipo", S_, legenda=t("Detalhe")),
        Col("estoque_loja_un", I, legenda=t("Estoque (un)")), Col("estoque_loja_cx", I, legenda=t("Estoque (cx)")),
        Col("ideal_cx", I, legenda=t("Ideal (cx)")), Col("em_transito", I, legenda=t("Em trânsito")),
        Col("reposicao_aberta", I, legenda=t("Pedido reposição")), Col("entrega_txt", S_, legenda=t("Entrega direta")),
        Col("dias_zerado", I, legenda=t("Dias zerado")), Col("volta_txt", S_, legenda=t("Volta prevista")),
        Col("perda_ate_hoje", R, "measure", "perda_ate_hoje"), Col("perda_txt", S_, legenda=t("Perda até hoje")),
        Col("perda_projetada", R, "measure", "perda_projetada"), Col("dias_sem_venda", I, legenda=t("Dias sem venda")),
        Col("ruptura_venda", I, "measure"), Col("venda_media_txt", S_, legenda=t("Venda média/dia")),
        Col("gondola", R, "measure", "gondola"), Col("gondola_txt", S_, legenda=t("Venda perdida (US$)")),
        Col("venda_dia", R, "measure"), Col("valor_acima_ideal", R, "measure", "valor_acima_ideal"),
        Col("ddv_txt", S_, legenda=t("DDV produto")), Col("com_estoque", I, "measure"),
        Col("fornecedor", S_, legenda=t("Fornecedor")), Col("curva_fornecedor", S_, legenda=t("Curva do fornecedor")),
        Col("comprador", S_, legenda=t("Comprador"))],
        calcs=[Calc("c_rup", t("Ruptura %"), "SUM([ruptura]) / SUM([ativo])", formato="p0.0%"),
               Calc("c_rup_total", t("Ruptura total"),
                    "COUNTD(IF [ruptura] = 1 THEN [produto] END) / COUNTD(IF [ativo] = 1 THEN [produto] END)",
                    formato="p0.0%"),
               Calc("c_compras", "pp Compras", pp("Compras"), formato="p0.0%"),
               Calc("c_supply", "pp Supply", pp("Supply"), formato="p0.0%"),
               Calc("c_logistica", "pp Logística", pp("Logística"), formato="p0.0%"),
               Calc("c_fornecedor", "pp Fornecedor", pp("Fornecedor"), formato="p0.0%"),
               Calc("c_rvenda", t("Ruptura de venda %"), "SUM([ruptura_venda]) / SUM([com_estoque])", formato="p0.0%"),
               Calc("c_perda", t("Perda até hoje") + " ", "SUM([perda_ate_hoje])", formato=usd),
               Calc("c_proj", t("Perda projetada"), "SUM([perda_projetada])", formato=usd),
               Calc("c_rv_itens", t("Ruptura de venda (itens)"), "SUM([ruptura_venda])", "integer", formato="n#,##0"),
               Calc("c_gondola", t("Venda perdida na gôndola"), "SUM([gondola])", formato=usd),
               Calc("c_venda_pct", t("% da venda"),
                    "SUM([venda_dia]) / MIN({EXCLUDE [curva] : SUM([venda_dia])})", formato="p0.0%"),
               Calc("c_zer_pct", t("% dos itens zerados"),
                    "SUM([ruptura]) / MIN({EXCLUDE [curva] : SUM([ruptura])})", formato="p0.0%")],
        paletas={"regiao_nome": {L.dado("Califórnia"): VERMELHO, "Wisconsin": ROSA, "Texas": "#4A4745"}},
        prefixo=pre)
    vi = Fonte("visao", xlsx, [
        Col("regiao_nome", S_, legenda=t("Região")), Col("produto", S_, legenda=t("Produto")),
        Col("ativo", I, "measure"), Col("ruptura", I, "measure"), Col("causa", S_, legenda=t("Causa")),
        Col("perda_ate_hoje", R, "measure"), Col("tipo", S_), Col("data", D, legenda=t("Dia")),
        Col("dia_semana", S_, legenda=t("Dia da semana")), Col("dia_semana_num", I, "measure"),
        Col("zerados_dia", I, "measure"), Col("ativos_dia", I, "measure")],
        calcs=[Calc("c_rup", t("Ruptura %"), "SUM([ruptura]) / SUM([ativo])", formato="p0.0%"),
               Calc("c_rup_total", t("Ruptura total"),
                    "COUNTD(IF [ruptura] = 1 THEN [produto] END) / COUNTD(IF [ativo] = 1 THEN [produto] END)",
                    formato="p0.0%"),
               Calc("c_zer", t("Itens zerados"), "SUM([ruptura])", "integer", formato="n#,##0"),
               Calc("c_perda", t("Perda até hoje"), "SUM([perda_ate_hoje])", formato=usd),
               Calc("c_dia", t("Ruptura média %"), "SUM([zerados_dia]) / SUM([ativos_dia])", formato="p0.0%")],
        paletas={"causa": {L.dado(k): (VERMELHO if k == "Fornecedor" else CINZA)
                           for k in ("Fornecedor", "Logística", "Compra", "Supply", "Desbalanceamento")}},
        prefixo=pre)
    tot = L.t("Total")
    ze = Fonte("zerados", xlsx, [
        Col("copia", I, "measure"), Col("barra", S_, legenda=t("Área") + " "),
        Col("barra_dep", S_, legenda=t("Departamento") + " "), Col("ordem_barra", I, "measure"),
        Col("ordem_dep", I, "measure"), Col("dono", S_, legenda=t("Área")), Col("causa", S_, legenda=t("Causa")),
        Col("subtipo", S_, legenda=t("Detalhe")), Col("loja", S_, legenda=t("Loja")),
        Col("produto", S_, legenda=t("Produto")), Col("departamento", S_, legenda=t("Departamento")),
        Col("curva", S_, legenda=t("Curva")), Col("ideal_cx", I, legenda=t("Ideal (cx)")),
        Col("em_transito", I, legenda=t("Em trânsito")), Col("reposicao_aberta", I, legenda=t("Reposição")),
        Col("ruptura", I, "measure", t("Itens zerados")), Col("ativos_conta", I, "measure")],
        calcs=[Calc("c_den", "den", "{FIXED : SUM([ativos_conta])}"),
               Calc("c_pp", t("Ruptura (p.p.)"), "SUM([ruptura]) / MIN([c_den])", formato="p0.0%"),
               Calc("c_tam", "tam", "-[c_pp]"),
               Calc("c_cas", t("Ruptura") + " ", f'IF ATTR([barra]) = "{tot}" THEN [c_pp] ELSE RUNNING_SUM([c_pp]) END',
                    formato="p0%"),
               Calc("c_cas_dep", t("Ruptura") + "  ",
                    f'IF ATTR([barra_dep]) = "{tot}" THEN [c_pp] ELSE RUNNING_SUM([c_pp]) END', formato="p0%"),
               Calc("c_cor", "cor", f'IF [barra] = "{tot}" THEN "total" ELSE "parte" END', "string", "dimension"),
               Calc("c_cor_dep", "cor_dep", f'IF [barra_dep] = "{tot}" THEN "total" ELSE "parte" END', "string",
                    "dimension")],
        paletas={"curva": {"A": VERMELHO, "B": CINZA, "C": CINZA}, "c_cor": {"total": PRETO, "parte": CINZA},
                 "c_cor_dep": {"total": PRETO, "parte": CINZA}},
        prefixo=pre)
    tf = Fonte("transf", xlsx, [
        Col("eh_t", I, "measure"), Col("prioridade", I, legenda=t("Prioridade")),
        Col("regiao_nome", S_, legenda=t("Região")), Col("produto", S_, legenda=t("Produto")),
        Col("loja_origem", S_, legenda="De" if not L.en else "From"), Col("loja_destino", S_, legenda=t("Para")),
        Col("caixas", I, legenda=t("Caixas")), Col("situacao", S_, legenda=t("Situação no destino")),
        Col("perda_evitada", R, "measure"), Col("perda_txt", S_, legenda=t("Perda evitada (US$)")),
        Col("ordem_par", I, legenda="Nº"), Col("n_txt", S_, legenda=t("Transferências")),
        Col("cx_txt", S_, legenda=t("Caixas") + " "), Col("pe_txt", S_, legenda=t("Perda evitada"))],
        calcs=[Calc("c_n", t("Transferências sugeridas"), "SUM([eh_t])", "integer", formato="n#,##0"),
               Calc("c_cx", t("Caixas a transferir"), "SUM(IF [eh_t] = 1 THEN [caixas] END)", "integer",
                    formato="n#,##0"),
               Calc("c_pe", t("Perda evitada se fizer todas (US$)"), "SUM([perda_evitada])", formato=usd)],
        prefixo=pre)
    fx = Fonte("fixos", xlsx, [
        Col("bloco", S_), Col("grupo", S_, legenda=" "), Col("serie", S_, legenda="  "),
        Col("valor", R, "measure", "valor"), Col("txt", S_, legenda="   "), Col("cor", S_),
        Col("ordem_grupo", I, "measure"), Col("ordem_serie", I, "measure")]
        + [Col(f"o_{b}", R, "measure") for b in BLOCOS_ORDEM],
        paletas={"cor": {"preto": PRETO, "cinza": CINZA, "claro": CINZA_CLARO, "vermelho": VERMELHO}}, prefixo=pre)
    cols_tab = [("tabela", None), ("ordem", "Nº"),
                ("lj_loja", "Loja"), ("lj_cd", "CD"), ("lj_zer", "Zerados"), ("lj_rup", "Ruptura %"),
                ("lj_abaixo", "Abaixo %"), ("lj_acima", "Acima %"), ("lj_parado", "Parado (US$)"),
                ("fo_nome", "Fornecedor"), ("fo_curva", "Curva"), ("fo_prazo", "Prazo entrega"),
                ("fo_pag", "Prazo pagamento"), ("fo_abertos", "Pedidos abertos"), ("fo_atrasados", "Atrasados"),
                ("fo_zer", "Zerados"), ("fo_perda", "Perda até hoje"),
                ("co_nome", "Comprador"), ("co_deps", "Departamentos"), ("co_rup", "Ruptura %"),
                ("co_compras", "Zerados por Compras"), ("co_curva_a", "Curva A zerados"), ("co_perda", "Perda até hoje"),
                ("mt_nome", "Comprador"), ("mt_a_rup", "A: ruptura"), ("mt_a_perda", "A: perda"),
                ("mt_b_rup", "B: ruptura"), ("mt_b_perda", "B: perda"), ("mt_c_rup", "C: ruptura"),
                ("mt_c_perda", "C: perda"), ("mt_t_rup", "Total: ruptura"), ("mt_t_perda", "Total: perda")]
    vistas, cols = set(), []
    for nome, leg in cols_tab:
        if leg is None:
            cols.append(Col(nome, S_))
            continue
        leg = t(leg) if ":" not in leg else leg.split(":")[0] + ": " + t(leg.split(": ")[1].capitalize()).lower()
        while leg.lower() in vistas:   # mesmo cabeçalho em duas tabelas: o Tableau exige legendas diferentes
            leg += " "
        vistas.add(leg.lower())
        cols.append(Col(nome, I if nome == "ordem" else S_, legenda=leg))
    cols.append(Col("um", I, "measure"))
    tb = Fonte("tabelas", xlsx, cols, prefixo=pre)
    return [it, vi, ze, tf, fx, tb, it.copia("de_"), ze.copia("ar_")]


# ---------------------------------------------------------------- 3. páginas
def R_(x, y, w, h):
    """Retângulo do Power BI (1920x1080) no Tableau (1400x800)."""
    return (round(x * SX), round(y * SY), round((x + w) * SX), round((y + h) * SY))


def dentro(r, topo=44, lado=10):
    return (r[0] + lado, r[1] + topo, r[2] - lado, r[3] - 10)


def colar(p: Pagina, imagem: Path, r):
    """Imagem dentro do retângulo, sem distorcer, centralizada."""
    im = Image.open(imagem).convert("RGBA")
    w, h = (r[2] - r[0]) * S, (r[3] - r[1]) * S
    f = min(w / im.width, h / im.height)
    im = im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)
    x = int(r[0] * S + (w - im.width) / 2)
    y = int(r[1] * S + (h - im.height) / 2)
    p.img.paste(im, (x, y), im)


def paginas(L: Idioma, F, ke):
    it, vi, ze, tf, fx, tb, it_d, ze_a = F
    t = L.t
    nomes_pt = [("inicio", "Início"), ("visao", "Visão geral"), ("area", "Por área"), ("perda", "Perda de venda"),
                ("transf", "Transferências"), ("estoque", "Estoque"), ("lojas", "Lojas"),
                ("fornecedores", "Fornecedores"), ("detalhe", "Detalhe")]
    menu = [(c, t(n)) for c, n in nomes_pt]
    longos = ["Visão geral: quanto falta hoje", "Ruptura por área: o que cada área resolve",
              "Perda de venda e ruptura de venda", "Desbalanceamento: transferências entre lojas",
              "Gestão de estoque: curva, DDV e prazo", "Lojas e regiões", "Fornecedores e compradores",
              "Detalhe de cada produto e loja"]
    rodape = t("Empresa fictícia. Vendas e preços reais do M5 (Walmart, CC BY 4.0); estoque, CD, pedidos e "
               "fornecedores são simulados. Hoje = 22/05/2016.")
    marca = Marca(t("Vasco Mercados"), LOGO, rodape, x_menu=330)
    fundos = AQUI / f"fundos-{L.cod}"
    out = []

    def nova(chave, pergunta, sub=""):
        i = [c for c, _ in menu].index(chave)
        prox = (t("Voltar ao início »") if i == len(menu) - 1 else f"{t('Próximo')}: {menu[i + 1][1]} »")
        p = Pagina(chave, marca, menu, proximo=prox)
        p.titulo(t(pergunta), t(sub) if sub else "")
        return p

    def fecha(pn):
        for (c, _), caixa in zip(menu, menu_caixas(menu, marca.x_menu)):
            if c != pn.chave:
                pn.botao(c, caixa)
        i = [c for c, _ in menu].index(pn.chave)
        pn.botao(menu[(i + 1) % len(menu)][0], (1130, 762, 1390, 792))
        pn.botao("inicio", (0, 0, 300, 72))
        out.append(pn)

    def nota(p, y, txt):
        p.texto_quebrado(24, y, t(txt), 1350, 10.5, "r", CINZA_TXT, 1.3)

    def tabela(nome, f, linhas, larg, filtros=(), tam=10, texto=None):
        return Planilha(nome, f, linhas=linhas, marca="Text", texto=texto or f.soma("um"), filtros=list(filtros),
                        ajuste="fit-width",
                        tabela={"tam": tam, "larg": larg, "ocultar_medida": True})

    # ---------- 0. Início
    p = nova("inicio", "Gestão de estoque: o que falta, quanto custa e onde o estoque está fora do lugar",
             "Cada produto ativo zerado numa loja recebe uma causa e uma área responsável, seguindo as perguntas "
             "abaixo. As outras páginas mostram a perda em dinheiro, o estoque parado e o que fazer.")
    rf, rn, rk = R_(16, 220, 1162, 808), R_(1194, 220, 710, 412), R_(1194, 648, 710, 380)
    p.cartao(*rf, t("Quem responde por um item zerado"))
    colar(p, RAIZ / "assets" / "icones" / ("fluxograma-en.png" if L.en else "fluxograma.png"),
          (rf[0] + 12, rf[1] + 42, rf[2] - 12, rf[3] - 10))
    p.cartao(*rn, t("Por onde começar"))
    links = []
    for k, longo in enumerate(longos, start=1):
        y = rn[1] + 46 + (k - 1) * 31
        txt = t(f"{k}. {longo}")
        p.texto(rn[0] + 20, y, txt + "  »", 12.5, "r", PRETO)
        links.append((menu[k][0], (rn[0] + 12, y - 4, rn[0] + 24 + p.largura(txt + "  »", 12.5), y + 22)))
    p.d.rounded_rectangle([v * S for v in rk], radius=20 * S, fill=PRETO)
    p.texto(rk[0] + 18, rk[1] + 14, t("Hoje: pontos de ruptura (loja × produto); ruptura de venda à parte"), 11.5, "b",
            CINZA_CLARO)
    pecas = [("c_rup", "Ruptura total"), ("c_compras", "Compras"), ("c_supply", "Supply"),
             ("c_logistica", "Logística"), ("c_fornecedor", "Fornecedor"), ("c_rvenda", "Venda (à parte)")]
    larg_k = (rk[2] - rk[0] - 24) / 3
    caixas_k = []
    for k, (_, rot) in enumerate(pecas):
        x0 = rk[0] + 12 + (k % 3) * larg_k
        y0 = rk[1] + 48 + (k // 3) * 110
        p.texto(x0 + larg_k / 2, y0 + 72, t(rot), 12, "r", CINZA_CLARO, "mm")
        caixas_k.append((x0 + 6, y0 + 8, x0 + larg_k - 6, y0 + 58))
    pn = Painel("inicio", menu[0][1], p.salvar(fundos))
    for k, (calc, _) in enumerate(pecas):
        pn.planilha(kpi(f"Início: {calc}", it, it.calc(calc), tam=26, cor=VERMELHO if k == 0 else "#ffffff"),
                    caixas_k[k])
    for dest, r in links:
        pn.botao(dest, r)
    fecha(pn)

    # ---------- 1. Visão geral
    p = nova("visao", "Quanto está faltando hoje, quanto isso custa e de quem é a vez de agir?")
    rr, rkp = R_(32, 200, 620, 186), R_(680, 200, 1208, 186)
    rc, rd, rs = R_(32, 410, 620, 610), R_(680, 410, 1208, 293), R_(680, 727, 1208, 293)
    p.cartao(*rr, t("Região"))
    kp = p.faixa_kpi(*rkp, [t("Ruptura loja × produto"), t("Ruptura total (alguma loja)"), t("Itens zerados hoje"),
                            t("Perda de venda até hoje")])
    p.cartao(*rc, t("Itens zerados por causa"))
    p.cartao(*rd, t("Ruptura por dia, últimos 90 dias (loja × produto)"))
    p.cartao(*rs, t("Ruptura média por dia da semana"))
    pn = Painel("visao", menu[1][1], p.salvar(fundos))
    reg = lambda: Filtro(vi.d("regiao_nome"), None, todas=True)
    for k, calc in enumerate(["c_rup", "c_rup_total", "c_zer", "c_perda"]):
        pn.planilha(kpi(f"Visão: {calc}", vi, vi.calc(calc), filtros=[reg()]), kp[k])
    causas = [L.dado(c) for c in ("Fornecedor", "Logística", "Compra", "Supply", "Desbalanceamento")]
    cau = Planilha("Visão: causas", vi, linhas=[vi.d("causa")], colunas=[vi.calc("c_zer")], cor_campo=vi.d("causa"),
                   texto=vi.calc("c_zer"), rotulos=True, filtros=[reg(), Filtro(vi.d("causa"), causas)],
                   ordem=(vi.d("causa"), vi.soma("ruptura"), "DESC"), eixos=[Eixo(vi.calc("c_zer"), "cols")],
                   tamanho="0.6", fonte_rot=10)
    dia = Planilha("Visão: por dia", vi, colunas=[vi.dia("data")], linhas=[vi.calc("c_dia")], marca="Line", cor=PRETO,
                   filtros=[reg(), Filtro(vi.d("tipo"), ["dia"])],
                   eixos=[Eixo(vi.calc("c_dia"), "rows"), Eixo(vi.dia("data"), "cols")])
    sem = Planilha("Visão: dia da semana", vi, colunas=[vi.d("dia_semana")], linhas=[vi.calc("c_dia")], cor=PRETO,
                   texto=vi.calc("c_dia"), rotulos=True, filtros=[reg(), Filtro(vi.d("tipo"), ["dia"])],
                   ordem=(vi.d("dia_semana"), vi.minimo("dia_semana_num"), "ASC"),
                   eixos=[Eixo(vi.calc("c_dia"), "rows", minimo=0)], tamanho="0.5", fonte_rot=10)
    pn.planilha(cau, dentro(rc))
    pn.planilha(dia, dentro(rd))
    pn.planilha(sem, dentro(rs))
    pn.filtro(cau, vi.d("regiao_nome"), (rr[0] + 14, rr[1] + 42, rr[2] - 14, rr[3] - 8), modo="checklist")
    fecha(pn)

    # ---------- 2. Por área
    p = nova("area", "O que cada área precisa resolver hoje?")
    rdo, rlo = R_(32, 200, 280, 280), R_(32, 500, 280, 520)
    rca, rli, rab = R_(340, 200, 1548, 360), R_(340, 580, 1040, 440), R_(1404, 580, 484, 440)
    p.cartao(*rdo, t("Área responsável"))
    p.cartao(*rlo, t("Loja"))
    p.cartao(*rca, t("Como a ruptura de hoje se forma: pontos percentuais de cada área até o total"),
             t("Cinza: pontos de cada área; preto: o total."))
    p.cartao(*rli, t("Itens zerados hoje: lista de ação por área"))
    p.cartao(*rab, t("Itens zerados por curva ABC (A = maior faturamento)"))
    pn = Painel("area", menu[2][1], p.salvar(fundos))
    fa = lambda: [Filtro(ze_a.d("dono"), None, todas=True), Filtro(ze_a.d("loja"), None, contexto=True, todas=True)]
    cas = Planilha("Área: cascata", ze_a, colunas=[ze_a.d("barra")], linhas=[ze_a.calc("c_cas")], marca="GanttBar",
                   cor_campo=ze_a.calc("c_cor"), tamanho_campo=ze_a.calc("c_tam"), texto=ze_a.calc("c_pp"),
                   rotulos=True, filtros=fa(), ordem=(ze_a.d("barra"), ze_a.minimo("ordem_barra"), "ASC"),
                   eixos=[Eixo(ze_a.calc("c_cas"), "rows", minimo=0)], fonte_rot=11)
    lis = tabela("Área: lista", ze_a, [ze_a.d(c) for c in ("dono", "causa", "subtipo", "loja", "produto",
                                                            "departamento", "curva", "ideal_cx", "em_transito",
                                                            "reposicao_aberta")],
                 [66, 92, 100, 40, 100, 82, 40, 52, 66, 68], fa() + [Filtro(ze_a.d("copia"), [0])],
                 texto=ze_a.soma("ruptura"))
    abc = Planilha("Área: curva ABC", ze_a, colunas=[ze_a.d("curva")], linhas=[ze_a.soma("ruptura")],
                   cor_campo=ze_a.d("curva"), texto=ze_a.soma("ruptura"), rotulos=True,
                   filtros=fa() + [Filtro(ze_a.d("copia"), [0])], tamanho="0.5", fonte_rot=10,
                   eixos=[Eixo(ze_a.soma("ruptura"), "rows")])
    pn.planilha(cas, dentro(rca, 62))
    pn.planilha(lis, dentro(rli))
    pn.planilha(abc, dentro(rab))
    pn.filtro(cas, ze_a.d("dono"), (rdo[0] + 12, rdo[1] + 42, rdo[2] - 12, rdo[3] - 8), modo="checklist")
    pn.filtro(cas, ze_a.d("loja"), (rlo[0] + 12, rlo[1] + 42, rlo[2] - 12, rlo[3] - 8), modo="checklist")
    fecha(pn)

    # ---------- 3. Perda de venda
    p = nova("perda", "Quanto a ruptura custa em venda, e onde o produto existe no sistema mas não vende?")
    kp = p.faixa_kpi(*R_(32, 200, 1856, 140), [t("Perda de venda até hoje"), t("Ainda a perder até o produto voltar"),
                                               t("Itens com ruptura de venda (dono: Loja)"),
                                               t("Venda que não aconteceu na gôndola")])
    nota(p, 258, "Como ler: perda = dias zerado × venda média diária dos últimos 90 dias × preço de hoje (US$, preço do "
                 "M5); a perder = dias até a volta prevista. Ruptura de venda = tem estoque e não vende há mais de 3 "
                 "(A), 7 (B) ou 14 (C) dias, com venda esperada de 3 unidades ou mais. Ela fica fora da taxa de ruptura.")
    ra, rde, rlj, rrv = R_(32, 400, 440, 300), R_(492, 400, 440, 300), R_(32, 720, 900, 300), R_(956, 400, 932, 620)
    leg = f"■ {t('Perdido')}   ■ {t('A perder')}"
    for r, tit in ((ra, "Perda de venda por área (US$)"), (rde, "Perda de venda por departamento (US$)"),
                   (rlj, "Perda de venda por loja (US$)")):
        p.cartao(*r, t(tit))
        p.texto(r[0] + 20, r[1] + 38, f"■ {t('Perdido')}", 10, "r", PRETO)
        p.texto(r[0] + 30 + p.largura(f"■ {t('Perdido')}", 10), r[1] + 38, f"■ {t('A perder')}", 10, "r", CINZA)
    del leg
    p.cartao(*rrv, t("Ruptura de venda: produtos para a loja conferir na gôndola"))
    pn = Painel("perda", menu[3][1], p.salvar(fundos))
    for k, calc in enumerate(["c_perda", "c_proj", "c_rv_itens", "c_gondola"]):
        pn.planilha(kpi(f"Perda: {calc}", it, it.calc(calc), cor=VERMELHO if k == 0 else "#ffffff"), kp[k])

    def empilhado(nome, bloco, vertical=False, rotulos=True, pct=False, tamanho="0.85"):
        eixo_val = fx.soma("valor")
        kw = dict(colunas=[fx.d("grupo")], linhas=[eixo_val]) if vertical else dict(linhas=[fx.d("grupo")],
                                                                                     colunas=[eixo_val])
        return Planilha(nome, fx, **kw, cor_campo=fx.d("cor"), detalhe=[fx.d("serie")],
                        texto=fx.d("txt") if rotulos else None, rotulos=rotulos,
                        filtros=[Filtro(fx.d("bloco"), [bloco])],
                        # cor DESC: o Tableau empilha do último da ordem para o primeiro (preto à esquerda/embaixo)
                        ordem=[(fx.d("grupo"), fx.minimo(f"o_{bloco}"), "ASC"),
                               (fx.d("cor"), fx.minimo("ordem_serie"), "DESC")],
                        eixos=[Eixo(eixo_val, "rows" if vertical else "cols", mostrar=not pct)],
                        tamanho=tamanho, fonte_rot=9, cor_rot="#ffffff")
    pn.planilha(empilhado("Perda: por área", "perda_area"), dentro(ra, 58))
    pn.planilha(empilhado("Perda: por departamento", "perda_dep"), dentro(rde, 58))
    pn.planilha(empilhado("Perda: por loja", "perda_loja", vertical=True, rotulos=False), dentro(rlj, 58))
    rvt = tabela("Perda: ruptura de venda", it, [it.d(c, ordinal=c == "rank_gondola") for c in (
        "rank_gondola", "loja", "produto", "curva", "estoque_loja_un", "dias_sem_venda", "venda_media_txt",
        "gondola_txt")], [24, 55, 135, 45, 80, 95, 95, 110], [Filtro(it.d("ruptura_venda"), [1])],
        texto=it.soma("gondola"))
    pn.planilha(rvt, dentro(rrv))
    fecha(pn)

    # ---------- 4. Transferências
    p = nova("transf", "Que transferências entre lojas resolvem a falta mais rápido?")
    rr = R_(32, 200, 440, 186)
    p.cartao(*rr, t("Região (loja que recebe)"))
    kp = p.faixa_kpi(*R_(496, 200, 1392, 186), [t("Transferências sugeridas"), t("Caixas a transferir"),
                                                t("Perda evitada se fizer todas (US$)")])
    nota(p, 290, "Como ler: primeiro os itens zerados por desbalanceamento, pela perda evitada (transferir amanhã em vez "
                 "de esperar a compra do CD); depois itens curva A abaixo do ideal que o abastecimento normal não "
                 "resolve. A origem é a loja da mesma região com mais caixas acima do ideal; uma sobra não é usada duas "
                 "vezes.")
    rt, rp = R_(32, 448, 1240, 572), R_(1296, 448, 592, 572)
    p.cartao(*rt, t("Transferências sugeridas, em ordem de prioridade"))
    p.cartao(*rp, t("Resumo por par de lojas"))
    pn = Painel("transf", menu[4][1], p.salvar(fundos))
    rg = lambda: Filtro(tf.d("regiao_nome"), None, todas=True)
    for k, calc in enumerate(["c_n", "c_cx", "c_pe"]):
        pn.planilha(kpi(f"Transf: {calc}", tf, tf.calc(calc), filtros=[rg()], cor=VERMELHO if k == 2 else "#ffffff"),
                    kp[k])
    tt = tabela("Transf: sugestões", tf, [tf.d("prioridade", ordinal=True)] + [tf.d(c) for c in (
        "regiao_nome", "produto", "loja_origem", "loja_destino", "caixas", "situacao", "perda_txt")],
        [70, 85, 130, 50, 50, 55, 120, 120], [rg(), Filtro(tf.d("eh_t"), [1])], texto=tf.soma("perda_evitada"))
    tp = tabela("Transf: pares", tf, [tf.d("ordem_par", ordinal=True)] + [tf.d(c) for c in (
        "loja_origem", "loja_destino", "n_txt", "cx_txt", "pe_txt")], [24, 55, 55, 105, 60, 95],
        [rg(), Filtro(tf.d("eh_t"), [0])], texto=tf.soma("eh_t"))
    pn.planilha(tt, dentro(rt))
    pn.planilha(tp, dentro(rp))
    pn.filtro(tt, tf.d("regiao_nome"), (rr[0] + 14, rr[1] + 42, rr[2] - 14, rr[3] - 8), modo="checklist")
    fecha(pn)

    # ---------- 5. Estoque
    p = nova("estoque", "O estoque está do tamanho certo para o que vendemos?")
    kp = p.faixa_kpi(*R_(32, 200, 1856, 140), [t("Valor do estoque, lojas + CD (US$ a custo)"),
                                               t("Do valor do estoque em produtos curva A"),
                                               t("Do valor que vende antes de pagar o fornecedor"),
                                               t("Dinheiro parado acima do ideal nas lojas")])
    nota(p, 258, "Como ler: custo = preço × (1 − margem), com margem simulada de 25% (FOODS), 35% (HOUSEHOLD) e 40% "
                 "(HOBBIES). Curva do grupo pela venda de 90 dias em todas as lojas (80/15/5). DDV = estoque ÷ venda "
                 "média diária; vende antes de pagar quando o DDV é menor que o prazo de pagamento do fornecedor "
                 "(simulado).")
    rcu, rdv, rpg, rfa = R_(32, 400, 900, 300), R_(956, 400, 932, 300), R_(32, 720, 900, 300), R_(956, 720, 932, 300)
    p.cartao(*rcu, t("Curva do grupo: % da venda × % do valor do estoque"))
    p.cartao(*rdv, t("Dias de venda em estoque × prazo de pagamento, por departamento"))
    p.cartao(*rpg, t("Valor do estoque: vende antes ou paga antes? (US$ a custo)"))
    p.cartao(*rfa, t("Lojas desreguladas: itens com estoque abaixo, no ou acima do ideal"))

    def legenda(r, itens):
        x = r[0] + 20
        for nome, cor in itens:
            p.texto(x, r[1] + 38, f"■ {nome}", 10, "r", cor)
            x += p.largura(f"■ {nome}", 10) + 12
    legenda(rcu, [("A", PRETO), ("B", CINZA), ("C", CINZA_CLARO)])
    legenda(rdv, [(t("DDV (dias)"), PRETO), (t("Prazo de pagamento (dias)"), CINZA_CLARO)])
    legenda(rpg, [(t("Vende antes de pagar"), PRETO), (t("Paga antes de vender"), CINZA)])
    legenda(rfa, [(t("Abaixo do ideal"), PRETO), (t("No ideal"), CINZA), (t("Acima (mais de 1,5×)"), VERMELHO)])
    pn = Painel("estoque", menu[5][1], p.salvar(fundos))
    for k, chave in enumerate(["valor", "curva_a", "vende", "acima"]):
        pn.planilha(kpi(f"Estoque: {chave}", fx, fx.d("txt"),
                        filtros=[Filtro(fx.d("bloco"), ["kpi"]), Filtro(fx.d("grupo"), [chave])]), kp[k])
    meio = lambda r: (r[0] + 10, r[1] + 58, r[2] - 10, r[3] - 10)
    pn.planilha(empilhado("Estoque: curva", "curva", pct=True), meio(rcu))
    ddv = Planilha("Estoque: DDV x prazo", fx, linhas=[fx.d("grupo"), fx.d("serie")], colunas=[fx.soma("valor")],
                   cor_campo=fx.d("cor"), texto=fx.d("txt"), rotulos=True, filtros=[Filtro(fx.d("bloco"), ["ddv"])],                   ordem=[(fx.d("grupo"), fx.minimo("o_ddv"), "ASC"),
                          (fx.d("serie"), fx.minimo("ordem_serie"), "ASC")],
                   eixos=[Eixo(fx.soma("valor"), "cols")], tamanho="0.7", fonte_rot=9)
    pn.planilha(ddv, meio(rdv))
    pn.planilha(empilhado("Estoque: vende ou paga", "pag", pct=True), meio(rpg))
    pn.planilha(empilhado("Estoque: faixas por loja", "faixa", vertical=True, pct=True, tamanho="0.95"), meio(rfa))
    fecha(pn)

    # ---------- 6. Lojas
    p = nova("lojas", "Onde a ruptura está concentrada, e quais lojas estão com estoque desregulado?")
    rlb, rtb, rmp, ret, rdp = (R_(32, 200, 900, 400), R_(32, 620, 900, 400), R_(960, 200, 600, 400),
                               R_(1580, 200, 308, 400), R_(960, 620, 928, 400))
    p.cartao(*rlb, t("Ruptura por loja"))
    p.cartao(*rtb, t("Resumo por loja (abaixo/acima do ideal entre itens com estoque)"))
    p.cartao(*rmp, t("Ruptura por estado (cor do mapa do Power BI)"),
             t("Vermelho: 5% ou mais; rosa: de 4% a 5%; cinza: abaixo de 4%."))
    p.cartao(*ret, t("Ruptura por estado"))
    p.cartao(*rdp, t("Como a ruptura se forma por departamento (pontos percentuais até o total)"),
             t("Cinza: pontos de cada departamento; preto: o total."))
    pn = Painel("lojas", menu[6][1], p.salvar(fundos))
    lb = Planilha("Lojas: ruptura por loja", it, linhas=[it.d("loja")], colunas=[it.calc("c_rup")], cor=PRETO,
                  texto=it.calc("c_rup"), rotulos=True, ordem=(it.d("loja"), it.calc("c_rup"), "DESC"),
                  eixos=[Eixo(it.calc("c_rup"), "cols")], fonte_rot=10)
    mp = Planilha("Lojas: estados", it, linhas=[it.d("regiao_nome")], colunas=[it.calc("c_rup")],
                  cor_campo=it.d("regiao_nome"), texto=it.calc("c_rup"), rotulos=True,
                  ordem=(it.d("regiao_nome"), it.calc("c_rup"), "DESC"),
                  eixos=[Eixo(it.calc("c_rup"), "cols", mostrar=False, minimo=0)], tamanho="0.6", fonte_rot=12)
    et = Planilha("Lojas: tabela de estados", it, linhas=[it.d("regiao_nome")], marca="Text", texto=it.calc("c_rup"),
                  tabela={"tam": 12, "larg": [130]}, ordem=(it.d("regiao_nome"), it.calc("c_rup"), "DESC"))
    lt = tabela("Lojas: resumo", tb, [tb.d("ordem", ordinal=True)] + [tb.d(c) for c in (
        "lj_loja", "lj_cd", "lj_zer", "lj_rup", "lj_abaixo", "lj_acima", "lj_parado")],
        [24, 70, 130, 75, 80, 80, 80, 110], [Filtro(tb.d("tabela"), ["lojas"])], tam=11)
    dp = Planilha("Lojas: cascata", ze, colunas=[ze.d("barra_dep")], linhas=[ze.calc("c_cas_dep")], marca="GanttBar",
                  cor_campo=ze.calc("c_cor_dep"), tamanho_campo=ze.calc("c_tam"), texto=ze.calc("c_pp"),
                  rotulos=True, ordem=(ze.d("barra_dep"), ze.minimo("ordem_dep"), "ASC"),
                  eixos=[Eixo(ze.calc("c_cas_dep"), "rows", minimo=0)], fonte_rot=10)
    pn.planilha(lb, dentro(rlb))
    pn.planilha(lt, dentro(rtb))
    pn.planilha(mp, dentro(rmp, 62))
    pn.planilha(et, dentro(ret))
    pn.planilha(dp, dentro(rdp, 62))
    fecha(pn)

    # ---------- 7. Fornecedores
    p = nova("fornecedores", "Quais fornecedores e compradores pesam mais na ruptura e na perda de venda?")
    rfo, rpc, rco, rmt = R_(32, 200, 1240, 520), R_(1296, 200, 592, 520), R_(32, 744, 860, 276), R_(916, 744, 972, 276)
    p.cartao(*rfo, t("Fornecedores: curva no grupo, prazos, pedidos e impacto"))
    p.cartao(*rpc, t("Perda de venda até hoje por curva do fornecedor (US$)"))
    p.cartao(*rco, t("Compradores: ruptura dos departamentos de cada um"))
    p.cartao(*rmt, t("Comprador × curva do fornecedor: ruptura e perda até hoje"))
    pn = Painel("fornecedores", menu[7][1], p.salvar(fundos))
    ft = tabela("Fornecedores: tabela", tb, [tb.d("ordem", ordinal=True)] + [tb.d(c) for c in (
        "fo_nome", "fo_curva", "fo_prazo", "fo_pag", "fo_abertos", "fo_atrasados", "fo_zer", "fo_perda")],
        [24, 110, 55, 95, 110, 110, 80, 70, 110], [Filtro(tb.d("tabela"), ["fornecedores"])])
    pc = Planilha("Fornecedores: perda por curva", it, colunas=[it.d("curva_fornecedor")], linhas=[it.calc("c_perda")],
                  cor=PRETO, texto=it.calc("c_perda"), rotulos=True, tamanho="0.5", fonte_rot=10,
                  eixos=[Eixo(it.calc("c_perda"), "rows")])
    ct = tabela("Fornecedores: compradores", tb, [tb.d("ordem", ordinal=True)] + [tb.d(c) for c in (
        "co_nome", "co_deps", "co_rup", "co_compras", "co_curva_a", "co_perda")],
        [24, 90, 175, 75, 140, 110, 95], [Filtro(tb.d("tabela"), ["compradores"])])
    mt = tabela("Fornecedores: matriz", tb, [tb.d("ordem", ordinal=True)] + [tb.d(c) for c in (
        "mt_nome", "mt_a_rup", "mt_a_perda", "mt_b_rup", "mt_b_perda", "mt_c_rup", "mt_c_perda", "mt_t_rup",
        "mt_t_perda")], [24, 85, 62, 72, 62, 72, 62, 72, 78, 78], [Filtro(tb.d("tabela"), ["matriz"])])
    pn.planilha(ft, dentro(rfo))
    pn.planilha(pc, dentro(rpc))
    pn.planilha(ct, dentro(rco))
    pn.planilha(mt, dentro(rmt))
    fecha(pn)

    # ---------- 8. Detalhe
    p = nova("detalhe", "Por que este produto está zerado nesta loja, e quando ele volta?")
    r1, r2, r3 = R_(32, 200, 600, 96), R_(656, 200, 600, 96), R_(1280, 200, 608, 96)
    rdt, rab = R_(32, 316, 1856, 444), R_(32, 780, 1856, 240)
    for r, tit in ((r1, "Loja"), (r2, "Categoria"), (r3, "Causa")):
        p.cartao(*r, t(tit))
    p.cartao(*rdt, t("Estoque de cada produto em cada loja"))
    p.cartao(*rab, t("Curva ABC da loja: parte da venda (preto) × parte da ruptura (vermelho)"))
    meio_x = (rab[0] + rab[2]) / 2
    p.texto(rab[0] + 20, rab[1] + 38, t("% da venda diária, por curva da loja"), 11, "r", CINZA_TXT)
    p.texto(meio_x + 10, rab[1] + 38, t("% dos itens zerados, por curva da loja"), 11, "r", CINZA_TXT)
    pn = Painel("detalhe", menu[8][1], p.salvar(fundos))
    fd = lambda: [Filtro(it_d.d(c), None, todas=True) for c in ("loja", "categoria", "causa")]
    dt = tabela("Detalhe: tabela", it_d, [it_d.d("rank_perda", ordinal=True)] + [it_d.d(c) for c in (
        "loja", "produto", "curva", "estoque_loja_cx", "ideal_cx", "em_transito", "reposicao_aberta", "entrega_txt",
        "causa", "subtipo", "dias_zerado", "volta_txt", "perda_txt", "ddv_txt")],
        [24, 45, 120, 45, 75, 65, 75, 100, 85, 80, 105, 70, 95, 95, 75], fd(), texto=it_d.soma("perda_ate_hoje"))
    va = Planilha("Detalhe: % da venda", it_d, colunas=[it_d.d("curva")], linhas=[it_d.calc("c_venda_pct")], cor=PRETO,
                  texto=it_d.calc("c_venda_pct"), rotulos=True, filtros=fd(), tamanho="0.4", fonte_rot=10,
                  eixos=[Eixo(it_d.calc("c_venda_pct"), "rows", mostrar=False, minimo=0, maximo=1)])
    za = Planilha("Detalhe: % dos zerados", it_d, colunas=[it_d.d("curva")], linhas=[it_d.calc("c_zer_pct")],
                  cor=VERMELHO, texto=it_d.calc("c_zer_pct"), rotulos=True, filtros=fd(), tamanho="0.4",
                  fonte_rot=10, eixos=[Eixo(it_d.calc("c_zer_pct"), "rows", mostrar=False, minimo=0, maximo=1)])
    pn.planilha(dt, dentro(rdt))
    pn.planilha(va, (rab[0] + 10, rab[1] + 58, meio_x - 10, rab[3] - 10))
    pn.planilha(za, (meio_x + 10, rab[1] + 58, rab[2] - 10, rab[3] - 10))
    for r, c in ((r1, "loja"), (r2, "categoria"), (r3, "causa")):
        pn.filtro(dt, it_d.d(c), (r[0] + 14, r[1] + 40, r[2] - 14, r[3] - 8), modo="checkdropdown")
    fecha(pn)
    return out


def main():
    idiomas = sys.argv[1:] or ["pt", "en"]
    for cod in idiomas:
        L = Idioma(cod)
        xlsx, ke = preparar(L)
        F = fontes(L, xlsx)
        pns = paginas(L, F, ke)
        nome = "vasco-markets-inventory.twb" if L.en else "vasco-mercados-estoque.twb"
        saida = gerar(AQUI / nome, F, pns, locale="en_US" if L.en else "pt_BR")
        if L.faltas:
            print("SEM TRADUÇÃO:", *sorted(L.faltas), sep="\n  ")
        print("gravado:", saida)


if __name__ == "__main__":
    main()
