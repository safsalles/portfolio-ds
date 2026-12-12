import numpy as np
import pandas as pd
import pytest

import carga


@pytest.fixture
def raw_mini(tmp_path):
    """Mini M5: 2 itens em 1 loja, jan a mar/2012 mais 5 dias de abril (abril fica incompleto)."""
    datas = pd.date_range("2012-01-01", "2012-04-05")
    n = len(datas)
    dcols = [f"d_{i + 1}" for i in range(n)]
    semana = 11000 + (np.arange(n) // 7)
    cal = pd.DataFrame({"date": datas.strftime("%Y-%m-%d"), "wm_yr_wk": semana, "d": dcols})
    cal.to_csv(tmp_path / "calendar.csv", index=False)

    meta = pd.DataFrame({
        "id": ["A_CA_1_evaluation", "B_CA_1_evaluation"],
        "item_id": ["FOODS_1_001", "HOBBIES_1_001"],
        "dept_id": ["FOODS_1", "HOBBIES_1"],
        "cat_id": ["FOODS", "HOBBIES"],
        "store_id": ["CA_1", "CA_1"],
        "state_id": ["CA", "CA"],
    })
    vendas = pd.DataFrame(np.vstack([np.full(n, 2), np.full(n, 1)]), columns=dcols)
    pd.concat([meta, vendas], axis=1).to_csv(tmp_path / "sales_train_evaluation.csv", index=False)

    linhas = []
    for item, p in (("FOODS_1_001", 10.0), ("HOBBIES_1_001", 5.0)):
        for w in np.unique(semana):
            preco = p * (1.5 if w >= 11008 else 1.0)  # preço sobe a partir da 9ª semana
            linhas.append(("CA_1", item, int(w), preco))
    pd.DataFrame(linhas, columns=["store_id", "item_id", "wm_yr_wk", "sell_price"]).to_csv(
        tmp_path / "sell_prices.csv", index=False
    )
    return tmp_path


def test_diario_soma_unidades_e_receita(raw_mini):
    d = carga.diario_por_departamento(raw_mini, passo=20)
    assert set(d["dept_id"]) == {"FOODS_1", "HOBBIES_1"}
    assert d.groupby("dept_id")["unidades"].sum()["FOODS_1"] == 2 * 96
    assert d.groupby("dept_id")["unidades"].sum()["HOBBIES_1"] == 1 * 96
    # receita do primeiro dia = 2 unidades x R$ 10
    primeiro = d[(d["dept_id"] == "FOODS_1")].sort_values("data").iloc[0]
    assert primeiro["receita"] == pytest.approx(20.0)
    # semana 9 em diante o preço é 15
    dia = d[(d["dept_id"] == "FOODS_1") & (d["data"] == pd.Timestamp("2012-03-01"))].iloc[0]
    assert dia["receita"] == pytest.approx(2 * 15.0)


def test_passo_nao_muda_o_resultado(raw_mini):
    a = carga.diario_por_departamento(raw_mini, passo=7)
    b = carga.diario_por_departamento(raw_mini, passo=500)
    pd.testing.assert_frame_equal(a, b)


def test_mensal_descarta_mes_incompleto(raw_mini):
    m = carga.mensal(carga.diario_por_departamento(raw_mini))
    assert sorted(m["mes"].astype(str).unique()) == ["2012-01", "2012-02", "2012-03"]
    fev = m[(m["dept_id"] == "HOBBIES_1") & (m["mes"].astype(str) == "2012-02")].iloc[0]
    assert fev["unidades"] == 29  # 2012 é bissexto
    assert fev["preco_medio"] == pytest.approx(fev["receita"] / fev["unidades"])


def test_sem_preco_na_semana_nao_gera_receita(raw_mini):
    pr = pd.read_csv(raw_mini / "sell_prices.csv")
    pr = pr[~((pr["item_id"] == "FOODS_1_001") & (pr["wm_yr_wk"] < 11002))]
    pr.to_csv(raw_mini / "sell_prices.csv", index=False)
    d = carga.diario_por_departamento(raw_mini)
    f = d[d["dept_id"] == "FOODS_1"].sort_values("data")
    assert (f["receita"].iloc[:14] == 0).all()
    assert f["unidades"].iloc[:14].sum() == 28  # a venda continua contada


def test_localizar_raw_falha_com_mensagem(monkeypatch, tmp_path):
    monkeypatch.setenv("M5_RAW", str(tmp_path))
    monkeypatch.setattr(carga, "PROJ", tmp_path)
    monkeypatch.setattr(carga, "LOJA_ESTOQUE", tmp_path / "nao-existe")
    with pytest.raises(FileNotFoundError, match="baixar_m5"):
        carga.localizar_raw()


def test_semanal_agrega_semanas_completas(raw_mini):
    s = carga.semanal(raw_mini)
    assert s["q"].shape == (2, 13)             # 96 dias = 13 semanas + 5 dias, que ficam de fora
    assert (s["q"][0] == 14).all() and (s["q"][1] == 7).all()
    assert s["p"][0, 0] == pytest.approx(10.0) and s["p"][0, 12] == pytest.approx(15.0)
    assert list(s["dept_id"]) == ["FOODS_1", "HOBBIES_1"]
