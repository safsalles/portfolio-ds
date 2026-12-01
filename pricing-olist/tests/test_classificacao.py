import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import classificacao as cl  # noqa: E402


def _base():
    """4 produtos: p1 domina a receita e vende todo mês; p4 vendeu uma vez só."""
    linhas = []
    oid = 0

    def venda(prod, mes, valor, cat="x", regiao="Sudeste"):
        nonlocal oid
        oid += 1
        linhas.append({"order_id": f"o{oid}", "product_id": prod, "categoria": cat,
                       "mes": mes, "receita": valor, "regiao": regiao})

    for m in ["2017-01", "2017-02", "2017-03", "2017-04"]:
        venda("p1", m, 700.0)             # A, alta (4 meses)
    for m in ["2017-01", "2017-02", "2017-03"]:
        venda("p2", m, 40.0, cat="y")     # 3 meses, receita média
    venda("p3", "2017-01", 30.0, cat="y")
    venda("p4", "2017-02", 5.0, cat="y", regiao="Norte e Nordeste")
    return pd.DataFrame(linhas)


def test_classes_abc_e_frequencia():
    t = cl.classificar(_base()).set_index("product_id")
    assert t.loc["p1", "classe_abc"] == "A" and t.loc["p1", "frequencia"] == "alta"
    assert t.loc["p1", "classe_6"] == "A-alta" and t.loc["p1", "prioridade"] == 1
    assert t.loc["p4", "frequencia"] == "baixa" and t.loc["p4", "classe_abc"] == "C"
    assert t.loc["p4", "prioridade"] == 6


def test_corte_de_frequencia_e_parametro():
    t = cl.classificar(_base(), min_meses=4).set_index("product_id")
    assert t.loc["p2", "frequencia"] == "baixa"  # 3 meses não bastam com corte 4
    assert t.loc["p1", "frequencia"] == "alta"


def test_frequencia_por_quartil_ignora_quem_vendeu_um_mes():
    # os 1 mês ficam de fora; entre 2,3,4,8 o quartil superior é só o maior (8)
    assert cl.corte_frequencia(pd.Series([1, 1, 1, 1, 2, 3, 4, 8])) == 8
    # com 8 valores (2..9) o quartil superior são os dois maiores: corte em 8
    assert cl.corte_frequencia(pd.Series([1, 1, 2, 3, 4, 5, 6, 7, 8, 9])) == 8
    assert cl.corte_frequencia(pd.Series([1, 1, 1])) == float("inf")


def test_corte_por_quartil_e_proprio_de_cada_recorte():
    r = cl.classificar_recortes(_base())
    cortes = r.groupby("recorte")["corte_meses"].first()
    assert cortes["Geral"] == 4 and cortes["Sudeste"] == 4
    assert cortes["Norte e Nordeste"] == float("inf")  # região sem produto de 2+ meses


def test_todo_produto_tem_uma_unica_linha_e_receita_fecha():
    b = _base()
    t = cl.classificar(b)
    assert t["product_id"].is_unique
    assert abs(t["receita"].sum() - b["receita"].sum()) < 1e-9


def test_min_pedidos_deixa_sem_classificacao():
    t = cl.classificar(_base(), min_pedidos=2).set_index("product_id")
    assert t.loc["p4", "classe_6"] == cl.SEM and pd.isna(t.loc["p4", "prioridade"])
    assert t.loc["p3", "classe_6"] == cl.SEM
    assert t.loc["p1", "classe_6"] == "A-alta"


def test_recortes_geral_mais_regioes():
    r = cl.classificar_recortes(_base())
    assert set(r["recorte"]) == {"Geral", "Sudeste", "Norte e Nordeste"}
    ne = r[r["recorte"] == "Norte e Nordeste"].set_index("product_id")
    assert list(ne.index) == ["p4"] and ne.loc["p4", "classe_6"] == cl.SEM  # 1 pedido na região


def test_macro_regiao_cobre_os_27_estados():
    assert len(cl.MACRO_REGIAO) == 27
    assert cl.MACRO_REGIAO["SP"] == "Sudeste" and cl.MACRO_REGIAO["BA"] == "Norte e Nordeste"
    assert cl.MACRO_REGIAO["DF"] == "Sul e Centro-Oeste"


def test_cruzar_elasticidade():
    t = cl.classificar(_base())
    elast = pd.DataFrame({"categoria": ["x", "y"], "elasticidade": [-1.4, -0.5],
                          "significativa": [True, False]})
    r = cl.cruzar_elasticidade(t, elast).set_index("product_id")
    assert r.loc["p1", "sensibilidade_categoria"] == "elástica"
    assert r.loc["p2", "sensibilidade_categoria"] == "indefinida"  # não significativa
    sem = cl.cruzar_elasticidade(t, elast.iloc[0:0]).set_index("product_id")
    assert (sem["sensibilidade_categoria"] == "indefinida").all()
