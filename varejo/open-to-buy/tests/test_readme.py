"""Confere que cada número do README (PT e EN) bate com data/resultados.json."""
import json
from pathlib import Path

import pandas as pd
import pytest

PROJ = Path(__file__).resolve().parent.parent
JSON = PROJ / "data" / "resultados.json"

pytestmark = pytest.mark.skipif(not JSON.exists(), reason="rode src/rodar_tudo.py antes")


def _fmt(locale):
    mil, dec = (".", ",") if locale == "pt" else (",", ".")

    def troca(s):
        return s.replace(",", "X").replace(".", dec).replace("X", mil)

    return {
        "int": lambda v: troca(f"{int(v):,}"),
        "pct": lambda v: troca(f"{v:.1%}"),
        "sinal": lambda v: troca(f"{v:+.1%}"),
        "dec1": lambda v: troca(f"{v:.1f}"),
        "mi": lambda v: troca(f"{v / 1e6:.1f}"),
    }


def _esperados(r, locale):
    f = _fmt(locale)
    b, p = r["base"], r["previsao"]
    e = [
        f["int"](b["departamentos"]) + (" departamentos" if locale == "pt" else " departments"),
        f["int"](b["meses"]) + (" meses" if locale == "pt" else " months"),
        b["primeiro_mes"], b["ultimo_mes"],
        f["mi"](b["unidades_total"]),
        f["mi"](b["receita_total"]),
        f["int"](p["origem_min"]),
        f["int"](p["previsoes_por_modelo"]),
        f["dec1"](p["ganho_pp_sobre_ingenuo"]),
        f"`{b['menor_departamento']}` {'é um departamento pequeno' if locale == 'pt' else 'is a small department'} ({f['pct'](b['menor_departamento_participacao'])}",
    ]
    for m, v in p["wape"].items():
        e.append(f"`{m}` | {f['pct'](v)} | {f['sinal'](p['vies'][m])}")
    for h, v in p["wape_escolhido_por_horizonte"].items():
        e.append(f"| {h} | {f['pct'](v)} |")
    for d, v in p["wape_escolhido_por_departamento"].items():
        e.append(f"`{d}` | {f['pct'](v)}")
    c = r["ciclo"]
    pctc = f["pct"](c["wape_1_mes"])
    e.append(f"| {pctc} |" if False else pctc)
    e.append(f"| {c['alertas']} " + ("alertas em" if locale == "pt" else "alerts in") + f" {c['meses_com_alerta']} " + ("meses" if locale == "pt" else "months"))
    e.append(f"| {c['trocas_de_modelo']} |")
    e.append(f"{c['previsoes']} " + ("previsões de 1 mês" if locale == "pt" else "1-month forecasts"))
    e.append(f"últimos {c['meses']} meses" if locale == "pt" else f"last {c['meses']} months")
    e.append(", ".join(f"`{d}` {n}" for d, n in c["alertas_por_departamento"].items() if n))
    e.append(c["proximo_mes"])
    ml = r["ml"]
    sg = lambda v: _fmt(locale)["sinal"](v)
    e.append(f"| `{ml['referencia']}` | {f['pct'](ml['wape_referencia'])} | {sg(p['vies'][ml['referencia']])} |")
    for m, v in ml["modelos"].items():
        e.append(f"| `{m}` | {f['pct'](v['wape'])} | {sg(v['vies'])} | +{f['dec1'](v['diferenca_pp'])} pp |")
        if m == "gbm_global":
            e.append("/".join(f["pct"](v["wape_por_horizonte"][k]) for k in ("1", "2", "3")))
        e.append(f"{f['dec1'](v['diferenca_pp_por_metade']['primeira'])} " + ("pp na primeira" if locale == "pt" else "pp in the first"))
    e.append(f"{ml['modelos']['gbm_global']['departamentos_em_que_vence']} " + ("dos 7" if locale == "pt" else "of the 7"))
    e.append(f["dec1"](ml["ganho_pp_sobre_ingenuo"]["gbm_global"]) + (" pontos percentuais" if locale == "pt" else " percentage points"))
    el = r["elasticidade"]
    troca = lambda s: s.replace(".", ",") if locale == "pt" else s
    d2 = lambda v: troca(f"{v:.2f}")
    ate = "a" if locale == "pt" else "to"
    nomes = {"elástica": "elástica", "inelástica": "inelástica", "sem evidência": "sem evidência"} if locale == "pt" \
        else {"elástica": "elastic", "inelástica": "inelastic", "sem evidência": "no evidence"}
    e.append(f["int"](el["observacoes"]))
    e.append(f["int"](el["itens"]))
    e.append(f"{el['grupos_robustos']} de {el['grupos_total']}" if locale == "pt" else f"{el['grupos_robustos']} of {el['grupos_total']}")
    for g, v in el["grupos"].items():
        e.append(f"| `{g}` | {d2(v['principal'])} | {d2(v['ic95_inf'])} {ate} {d2(v['ic95_sup'])} "
                 f"| {d2(v['robustez'])} | {nomes[v['classe']]} |")
    o = r["otb"]
    sep = lambda s: s.replace(",", "X").replace(".", "," if locale == "pt" else ".").replace("X", "." if locale == "pt" else ",")
    e.append(sep(f"{o['nivel_servico']:.0%}"))
    e.append(f"| {o['prazo_meses']} " + ("mês" if locale == "pt" else "month") + " |")
    e.append(", ".join(f"`{c}` {sep(f'{o['margem'][c]:.0%}')}" for c in ("FOODS", "HOUSEHOLD", "HOBBIES")))
    for m, b in o["backtest"].items():
        e.append(f"| `{m}` | {sep(f'{b['cobertura_necessaria']:.2f}')} | {sep(f'{b['taxa_ruptura']:.2%}')} "
                 f"| {sep(f'{b['capital_medio'] / 1e3:,.0f}')} | {b['departamentos_sem_atingir']} |")
    e.append(f"{o['cenarios_em_que_o_escolhido_vence']} " + ("de" if locale == "pt" else "of") + f" {o['cenarios_sensibilidade']}")
    for d, c in o["cobertura_por_departamento"].items():
        e.append(f"| `{d}` | {sep(f'{c:.2f}')} |")
    meses = o["plano_meses"]
    tot = [0.0] * len(meses)
    for d, v in o["plano_base_por_departamento"].items():
        vals = [v[m] for m in meses]
        tot = [a + b for a, b in zip(tot, vals)]
        e.append(f"| `{d}` | " + " | ".join(sep(f"{x / 1e3:,.0f}") for x in vals) + " |")
    e.append("| **Total** | " + " | ".join(sep(f"{x / 1e3:,.0f}") for x in tot) + " |")
    rot = ({"principal|-0.10": "Preço -10% (principal)", "robustez|-0.10": "Preço -10% (robustez)", "principal|+0.00": "Preço atual",
            "principal|+0.10": "Preço +10% (principal)", "robustez|+0.10": "Preço +10% (robustez)"} if locale == "pt" else
           {"principal|-0.10": "Price -10% (main)", "robustez|-0.10": "Price -10% (robustness)", "principal|+0.00": "Current price",
            "principal|+0.10": "Price +10% (main)", "robustez|+0.10": "Price +10% (robustness)"})
    for k, nome in rot.items():
        c = o["plano_cenarios"][k]
        e.append(f"| {nome} | {sep(f'{c['otb_custo'] / 1e6:.2f}')} | {sep(f'{c['receita'] / 1e6:.2f}')} "
                 f"| {sep(f'{c['margem'] / 1e6:.2f}')} |")
    return e


@pytest.mark.parametrize("arquivo,locale", [("README.md", "pt"), ("README.en.md", "en")])
def test_numeros_do_readme_batem_com_resultados(arquivo, locale):
    r = json.loads(JSON.read_text(encoding="utf-8"))
    assert r["previsao"]["modelo_escolhido"] in r["previsao"]["wape"]
    texto = (PROJ / arquivo).read_text(encoding="utf-8")
    faltam = [t for t in _esperados(r, locale) if t not in texto]
    assert not faltam, f"{arquivo}: faltam no texto: {faltam}"
    assert f"`{r['previsao']['modelo_escolhido']}`" in texto


def test_readmes_tem_os_mesmos_numeros():
    pt = (PROJ / "README.md").read_text(encoding="utf-8")
    en = (PROJ / "README.en.md").read_text(encoding="utf-8")
    assert "README.en.md" in pt and "README.md" in en


def test_afirmacoes_do_texto_sobre_classes():
    """O texto diz que só FOODS_1 é inconclusivo e que as demais classes se mantêm na robustez."""
    el = json.loads(JSON.read_text(encoding="utf-8"))["elasticidade"]
    inconclusivos = {g for g, v in el["grupos"].items() if v["classe"] == "sem evidência"}
    assert inconclusivos == {"FOODS_1"}
    assert all(v["classe"] == "inelástica" for g, v in el["grupos"].items() if g != "FOODS_1")
    assert el["grupos_robustos"] == sum(v["classe"] == v["classe_robustez"] for v in el["grupos"].values())


def test_afirmacoes_do_texto_sobre_otb():
    """O texto diz que o escolhido é o que menos prende capital e quais previsões não atingiram o serviço."""
    r = json.loads(JSON.read_text(encoding="utf-8"))
    o = r["otb"]
    reais = {m: b["capital_medio"] for m, b in o["backtest"].items() if m != "oraculo"}
    assert min(reais, key=reais.get) == r["previsao"]["modelo_escolhido"] == o["modelo_do_plano"]
    assert o["cenarios_em_que_o_escolhido_vence"] == o["cenarios_sensibilidade"]
    # regressao_log: pouca cobertura, mas o maior capital parado
    assert o["backtest"]["regressao_log"]["capital_medio"] == max(reais.values())
    assert o["backtest"]["regressao_log"]["cobertura_necessaria"] < o["backtest"]["media_3m"]["cobertura_necessaria"]
    # só media_3m e sazonal_ingenuo deixaram de atingir o serviço, e só em HOBBIES_2
    sem = {m for m, b in o["backtest"].items() if b["departamentos_sem_atingir"] > 0}
    assert sem == {"media_3m", "sazonal_ingenuo"}
    bt = pd.read_csv(JSON.parent / "otb_backtest.csv")
    assert set(bt.loc[~bt["atingiu"], "dept_id"]) == {"HOBBIES_2"}
    # preço menor: mais volume e mais OTB, menos receita e bem menos margem (nas duas estimativas)
    c = o["plano_cenarios"]
    for spec in ("principal", "robustez"):
        menos, base = c[f"{spec}|-0.10"], c["principal|+0.00"]
        mais = c[f"{spec}|+0.10"]
        assert menos["vendas_previstas"] > base["vendas_previstas"] > mais["vendas_previstas"]
        assert menos["otb_custo"] > base["otb_custo"] > mais["otb_custo"]
        assert menos["receita"] < base["receita"] < mais["receita"]
        assert menos["margem"] / base["margem"] < menos["receita"] / base["receita"] < 1


def test_afirmacoes_do_texto_sobre_ml():
    """O texto diz que o ML não vale a troca, que erra mais nos 3 horizontes, bate os modelos simples e se aproxima com mais histórico."""
    r = json.loads(JSON.read_text(encoding="utf-8"))
    ml, pv = r["ml"], r["previsao"]
    assert ml["referencia"] == pv["modelo_escolhido"]
    ref_h = pv["wape_escolhido_por_horizonte"]
    for m in ml["modelos"].values():
        assert not m["vale_a_troca"] and m["wape"] > ml["wape_referencia"]
        assert all(m["wape_por_horizonte"][h] > ref_h[h] for h in ("1", "2", "3"))
        assert m["departamentos_em_que_vence"] == 2
        assert m["wape"] < pv["wape"]["media_3m"] and m["wape"] < pv["wape"]["sazonal_ingenuo"]
        assert m["diferenca_pp_por_metade"]["segunda"] < m["diferenca_pp_por_metade"]["primeira"]
        assert 0.8 < m["diferenca_pp"] < 1.1   # "cerca de 1 ponto percentual"


def test_afirmacoes_do_texto_sobre_ciclo():
    """O texto diz que o modelo vigente não mudou, que há alertas raros e que a previsão do replay é de 1 mês."""
    r = json.loads(JSON.read_text(encoding="utf-8"))
    c = r["ciclo"]
    assert c["trocas_de_modelo"] == 0 and c["modelos_usados"] == [c["modelo_proximo_ciclo"]]
    assert c["modelo_proximo_ciclo"] == r["previsao"]["modelo_escolhido"]
    assert 0 < c["alertas"] < 0.1 * c["previsoes"]
    assert c["previsoes"] == c["meses"] * r["base"]["departamentos"]
    assert c["proximo_mes"] > r["base"]["ultimo_mes"]


@pytest.mark.parametrize("arquivo,locale", [("README.md", "pt"), ("README.en.md", "en")])
def test_numeros_da_secao_do_painel(arquivo, locale):
    """Cada número da tabela do painel sai das tabelas que alimentam o painel."""
    pt = locale == "pt"
    n = lambda v, c: f"{v:.{c}f}".replace(".", ",") if pt else f"{v:.{c}f}"
    mi = lambda v: f"US$ {n(v / 1e6, 2)} mi" if pt else f"${n(v / 1e6, 2)}M"
    mil = lambda v: f"US$ {v / 1e3:.0f} mil" if pt else f"${v / 1e3:.0f}K"
    texto = (PROJ / arquivo).read_text(encoding="utf-8")
    texto = texto[texto.index("## Painel" if pt else "## Dashboard"):texto.index("## Como rodar" if pt else "## How to run")]

    c = pd.read_csv(JSON.parent / "painel_categoria.csv")
    orc, comp = c["orcamento"].sum(), c["comprado"].sum()
    jun = c[c["mes_chegada"] == c["mes_chegada"].min()]
    acima = jun[jun["saldo"] < 0]
    v = pd.read_csv(JSON.parent / "painel_cenarios.csv")
    v = v[v["estimativa"] == "Principal"].groupby("preco")[["margem", "orcamento"]].sum()
    muda = v.loc["+10%"] - v.loc["Atual"]
    r = json.loads(JSON.read_text(encoding="utf-8"))
    ml, cic = r["ml"], r["ciclo"]
    ref = r["otb"]["backtest"][ml["referencia"]]["capital_medio"]
    mais = sorted(m["capital_medio"] / ref - 1 for m in r["metodos"].values())
    erros = sorted(m["wape"] for m in ml["modelos"].values())

    assert len(acima) == 1 and muda["margem"] > 0 > muda["orcamento"]
    esperados = [mi(orc - comp), mi(orc), f"{comp / orc:.0%}", mil(jun["saldo"].sum()), f"`{acima['dept_id'].iloc[0]}`",
                 mil(-acima["saldo"].iloc[0]), mi(muda["margem"]), mil(-muda["orcamento"]), n(cic["wape_1_mes"] * 100, 1) + "%",
                 f"{cic['alertas']} alertas em {cic['previsoes']}" if pt else f"{cic['alertas']} alerts in {cic['previsoes']}",
                 *(n(e * 100, 1) + "%" for e in erros), n(ml["wape_referencia"] * 100, 1) + "%", f"{mais[0]:.0%}", f"{mais[-1]:.0%}"]
    faltam = [e for e in esperados if e not in texto]
    assert not faltam, f"{arquivo}: faltam na seção do painel: {faltam}"
