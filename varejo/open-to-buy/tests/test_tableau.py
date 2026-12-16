"""As tabelas do painel Tableau têm de somar o mesmo que os CSV do painel, nos dois idiomas."""
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
PORTFOLIO = RAIZ.parents[1]
pytest.importorskip("PIL")
if not (PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau" / "vasco_twb.py").exists():
    pytest.skip("biblioteca dos painéis Tableau ausente", allow_module_level=True)
sys.path.insert(0, str(RAIZ / "tableau"))
gt = pytest.importorskip("gerar_tableau", exc_type=ImportError)


@pytest.fixture(params=["pt", "en"])
def abas(request):
    L = gt.Idioma(request.param)
    return L, gt.preparar(L)


def test_compra_soma_o_mesmo_que_o_csv(abas):
    L, a = abas
    c, csv = a["compra"], gt.tabela("categoria")
    for col in ("orcamento", "comprado", "vendas_previstas"):
        assert c[col].sum() == pytest.approx(csv[col].sum())
    parte = c.groupby("parte")["valor"].sum()
    falta = parte[L.x("Falta comprar")] - parte[L.x("Acima do orçamento")]
    assert falta == pytest.approx((csv["orcamento"] - csv["comprado"]).sum())
    assert parte[L.x("Comprado")] + parte[L.x("Acima do orçamento")] == pytest.approx(csv["comprado"].sum())
    assert (c["valor"] > 0).all()


def test_serie_tem_um_rotulo_por_mes_e_o_mesmo_erro(abas):
    _, a = abas
    s, csv = a["serie"], gt.tabela("serie")
    assert s["mes"].nunique() == s["ordem"].nunique() == csv["mes"].nunique()
    real = csv[csv["real"].notna()]
    assert s["erro_abs"].sum() / s["real"].sum() == pytest.approx((real["real"] - real["previsto"]).abs().sum() / real["real"].sum())
    assert s["alerta"].sum() == csv["alerta"].sum()


def test_cenarios_somam_os_tres_meses(abas):
    _, a = abas
    assert a["cenarios"]["margem"].sum() == pytest.approx(gt.tabela("cenarios")["margem"].sum())
    assert a["cenarios"]["preco"].nunique() == 3


def test_opcoes_dos_filtros_existem_nos_dados(abas):
    L, a = abas
    P = gt.parametros(L)
    assert set(P["mes"].opcoes) - {L.tres} == set(a["compra"]["mes"])
    assert set(P["cat"].opcoes) - {L.todas} == set(a["compra"]["categoria"])
    assert set(P["est"].opcoes) == set(a["cenarios"]["estimativa"])
    assert set(P["preco"].opcoes) < set(a["cenarios"]["preco"])


def test_ingles_tem_os_mesmos_numeros():
    pt, en = (gt.preparar(gt.Idioma(c)) for c in ("pt", "en"))
    for nome in pt:
        num = pt[nome].select_dtypes("number").columns
        pd.testing.assert_frame_equal(pt[nome][num], en[nome][num])
