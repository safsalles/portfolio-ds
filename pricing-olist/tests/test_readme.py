"""Os números dos READMEs têm de sair de data/resultados.json (gerado por src/rodar_tudo.py)."""
import json
from pathlib import Path

import pytest

PROJ = Path(__file__).resolve().parent.parent
RES = PROJ / "data" / "resultados.json"


def _fmt(locale):
    mil, dec = (".", ",") if locale == "pt" else (",", ".")

    def troca(s):
        return s.replace(",", "X").replace(".", dec).replace("X", mil)

    return {
        "int": lambda v: troca(f"{int(v):,}"),
        "pct": lambda v: troca(f"{v:.1%}"),
        "sinal": lambda v: troca(f"{v:+.1%}"),
        "brl": lambda v: "R$ " + troca(f"{v:,.2f}"),
        "dec2": lambda v: troca(f"{v:.2f}"),
    }


def esperados(r, locale):
    f = _fmt(locale)
    b, abc, el = r["base"], r["abc"], r["elasticidade"]
    cg, ga, pv = r["classificacao_geral"], r["grupo_de_acao"], r["previsao"]
    out = [f["int"](b["itens"]), f["int"](b["pedidos"]), f["brl"](b["receita"]), f["brl"](b["ticket_medio"]),
           f["pct"](b["frete_pct_preco"]), f"{b['categorias']} ", f["int"](b["produtos"]), f"{b['meses']} ",
           f["pct"](b["top10_categorias"]),
           *[f["pct"](v) for v in b["participacao_regiao"].values()],
           f"{abc['categorias_a']} ", f["pct"](abc["receita_categorias_a"]), f["int"](abc["produtos_a"]),
           f["pct"](abc["produtos_um_pedido"]),
           f"{el['estimadas']} ", f"{el['significativas']} ", f["dec2"](el["mediana"]),
           f"{b['categorias'] - el['estimadas']} ",
           f"{ga['categorias_relevantes']} ", f["pct"](ga["receita_relevantes"]),
           f"{int(cg['corte_meses'])} ", f["int"](cg["contagem"]["A-alta"]), f["pct"](cg["receita_a_alta"]),
           *[f["int"](v) for v in cg["a_alta_por_sensibilidade"].values()],
           f"{pv['categorias']} ", f["int"](pv["previsoes"])]
    for d in ga["grupos"].values():
        out.append(f["pct"](d["receita"]))
        out += [f"{c} ({f['dec2'](el['por_categoria'][c])})" for c in d["categorias"]]
    for serie in pv["wape"].values():
        out += [f["pct"](v) for v in serie]
    out += [f["sinal"](v) for v in pv["ganho_sobre_ingenuo"]["suavização simples"]]
    return out


@pytest.mark.skipif(not RES.exists(), reason="rode src/rodar_tudo.py antes")
@pytest.mark.parametrize("arquivo,locale", [("README.md", "pt"), ("README.en.md", "en")])
def test_numeros_do_readme_vem_dos_resultados(arquivo, locale):
    r = json.loads(RES.read_text(encoding="utf-8"))
    texto = (PROJ / arquivo).read_text(encoding="utf-8")
    faltando = [s for s in esperados(r, locale) if s not in texto]
    assert not faltando, f"{arquivo}: números que não aparecem como em resultados.json: {faltando}"
