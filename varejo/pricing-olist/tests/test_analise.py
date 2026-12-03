import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import analise  # noqa: E402


def _dfs():
    orders = pd.DataFrame({
        "order_id": ["o1", "o2", "o3", "o4", "o5"],
        "order_status": ["delivered", "canceled", "delivered", "delivered", "delivered"],
        "order_purchase_timestamp": ["2017-03-10 10:00:00", "2017-03-11 10:00:00",
                                     "2016-12-01 10:00:00", "2018-09-05 10:00:00",
                                     "2017-04-02 10:00:00"],
    })
    items = pd.DataFrame({
        "order_id": ["o1", "o2", "o3", "o4", "o5"],
        "order_item_id": [1] * 5,
        "product_id": ["p1", "p1", "p1", "p1", "p2"],
        "price": [100.0, 50.0, 70.0, 80.0, 30.0],
        "freight_value": [10.0] * 5,
    })
    products = pd.DataFrame({"product_id": ["p1", "p2"],
                             "product_category_name": ["cama", "pc_gamer"]})
    cat = pd.DataFrame({"product_category_name": ["cama"],
                        "product_category_name_english": ["bed"]})
    return {"orders": orders, "items": items, "products": products, "categorias": cat}


def test_base_exclui_cancelado_e_fora_da_janela():
    b = analise.base_itens(_dfs())
    assert sorted(b["order_id"]) == ["o1", "o5"]  # o2 cancelado, o3 e o4 fora da janela
    assert b["receita"].sum() == 130.0


def test_base_traduz_categoria_e_mantem_sem_traducao():
    b = analise.base_itens(_dfs()).set_index("order_id")
    assert b.loc["o1", "categoria"] == "bed"
    assert b.loc["o5", "categoria"] == "pc_gamer"


def test_curva_abc_classes_e_soma():
    df = pd.DataFrame({"k": ["a", "b", "c", "d"], "receita": [70.0, 20.0, 6.0, 4.0]})
    t = analise.curva_abc(df, "k")
    assert list(t["k"]) == ["a", "b", "c", "d"]
    # acumulado 70%, 90%, 96%, 100%: "b" atravessa os 80% e fica em A; "c" atravessa os 95% e fica em B
    assert list(t["classe"]) == ["A", "A", "B", "C"]
    assert abs(t["participacao"].sum() - 1) < 1e-12
    assert abs(t["acumulado"].iloc[-1] - 1) < 1e-12


def test_desvios_marca_pico():
    meses = ["2017-01", "2017-02", "2017-03", "2017-04", "2017-05"]
    df = pd.DataFrame({"categoria": "x", "mes": meses,
                       "receita": [100.0, 102.0, 98.0, 100.0, 500.0]})
    d = analise.desvios_mensais(df, piso=0)
    assert d["alerta"].tolist() == [False, False, False, False, True]


def test_desvios_piso_ignora_categoria_pequena():
    meses = ["2017-01", "2017-02", "2017-03", "2017-04", "2017-05"]
    df = pd.DataFrame({"categoria": "x", "mes": meses,
                       "receita": [100.0, 102.0, 98.0, 100.0, 500.0]})
    assert not analise.desvios_mensais(df, piso=5000)["alerta"].any()


def test_desvios_historico_constante_nao_gera_inf():
    meses = ["2017-01", "2017-02", "2017-03", "2017-04"]
    df = pd.DataFrame({"categoria": "x", "mes": meses, "receita": [100.0, 100.0, 100.0, 900.0]})
    d = analise.desvios_mensais(df, piso=0)
    assert not d["z"].isin([float("inf"), float("-inf")]).any()
    assert not d["alerta"].any()


def test_desvios_primeiros_meses_sem_historico_nao_alertam():
    df = pd.DataFrame({"categoria": "x", "mes": ["2017-01", "2017-02"], "receita": [1.0, 999.0]})
    assert not analise.desvios_mensais(df)["alerta"].any()
