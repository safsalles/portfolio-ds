from pathlib import Path

import numpy as np
import pytest

from ruptura.carga import carregar

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def _mini(tmp_path):
    (tmp_path / "sales_train_evaluation.csv").write_text(
        "id,item_id,dept_id,cat_id,store_id,state_id," + ",".join(f"d_{i}" for i in range(1, 11)) + "\n"
        "A_CA_1,A,FOODS_1,FOODS,CA_1,CA," + ",".join(str(i) for i in range(10)) + "\n"
        "B_CA_1,B,FOODS_1,FOODS,CA_1,CA," + ",".join("0" for _ in range(10)) + "\n"
        "A_TX_1,A,FOODS_1,FOODS,TX_1,TX," + ",".join("1" for _ in range(10)) + "\n"
    )
    linhas = ["date,wm_yr_wk,weekday,wday,month,year,d"]
    for i in range(1, 11):
        semana = 11101 if i <= 7 else 11102
        linhas.append(f"2011-01-{28 + i:02d},{semana},x,1,1,2011,d_{i}") if i <= 3 else linhas.append(
            f"2011-02-{i - 3:02d},{semana},x,1,2,2011,d_{i}")
    (tmp_path / "calendar.csv").write_text("\n".join(linhas) + "\n")
    (tmp_path / "sell_prices.csv").write_text(
        "store_id,item_id,wm_yr_wk,sell_price\n"
        "CA_1,A,11101,2.0\nCA_1,A,11102,3.0\nTX_1,A,11101,5.0\n"
    )
    return tmp_path


def test_carga_amostra(tmp_path):
    d = carregar(_mini(tmp_path))
    assert d.vendas.shape == (3, 10)
    assert d.vendas.dtype == np.int16
    assert list(d.loja_id) == ["CA_1", "CA_1", "TX_1"]
    assert list(d.estado_id) == ["CA", "CA", "TX"]
    # preço expandido por semana: dias 1-7 semana 11101, dias 8-10 semana 11102
    assert d.preco[0, 0] == pytest.approx(2.0)
    assert d.preco[0, 9] == pytest.approx(3.0)
    assert np.isnan(d.preco[1]).all()  # série B sem preço algum
    assert d.preco[2, 9] == pytest.approx(5.0) or np.isnan(d.preco[2, 9])
    assert d.datas[0] == np.datetime64("2011-01-29")


@pytest.mark.skipif(not (RAW / "sales_train_evaluation.csv").exists(), reason="M5 não baixado")
def test_carga_formato():
    d = carregar(RAW)
    assert d.vendas.shape == (30490, 1941)
    assert d.datas[-1] == np.datetime64("2016-05-22")
    assert len(set(d.loja_id)) == 10
    assert set(d.estado_id) == {"CA", "TX", "WI"}
