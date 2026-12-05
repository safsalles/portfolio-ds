"""Confere que cada número do README existe em resultados/resultados.json (e vice-versa)."""
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
JSON = RAIZ / "resultados" / "resultados.json"
pytestmark = pytest.mark.skipif(not JSON.exists(), reason="rode scripts/rodar_tudo.py antes")


def _fmt(locale):
    mil, dec = (".", ",") if locale == "pt" else (",", ".")

    def troca(s):
        return s.replace(",", "X").replace(".", dec).replace("X", mil)

    return {
        "int": lambda v: troca(f"{int(v):,}"),
        "pct": lambda v: troca(f"{v:.1%}"),
        "dec2": lambda v: troca(f"{v:.2f}"),
        "dec3": lambda v: troca(f"{v:.3f}"),
        "usd": lambda v: "US$ " + troca(f"{v:,.2f}"),
    }


def _esperados(d, f):
    base = d["base"][0]
    st = {s["status"]: s["pct"] / 100 for s in d["status"]}
    out = [
        f["int"](base["itens"]), f["int"](base["pedidos"]), f["int"](base["clientes"]),
        base["primeiro_dia"], base["ultimo_dia"],
        f["pct"](st["Cancelled"]), f["pct"](st["Returned"]),
        f["int"](d["rfm_base"][0]["clientes"]),
    ]
    for k in d["rfm_k"]:
        out.append(f["dec2"](k["db"]))
    for s in d["rfm_perfil"]:
        out += [s["segmento"], f["int"](s["clientes"]), f["int"](s["recencia_media"]),
                f["dec2"](s["frequencia_media"]), f["usd"](s["monetario_medio"]),
                f["pct"](s["participacao_receita"])]
    rb = {r["conjunto"]: r for r in d["recompra_base"]}
    out += [f["int"](rb["treino"]["linhas"]), f["int"](rb["teste"]["linhas"]),
            f["pct"](rb["treino"]["taxa"]), f["pct"](rb["teste"]["taxa"])]
    for m in d["recompra_metricas"]:
        out.append(f["dec3"](m["roc_auc"]))
    lift = {x["decil"]: x for x in d["recompra_lift"]}
    out += [f["dec2"](lift[1]["lift"]), f["pct"](lift[1]["captura_acumulada"]),
            f["pct"](lift[3]["captura_acumulada"]), f["dec2"](lift[10]["lift"])]
    out += [i["feature"] for i in d["recompra_importancia"][:3]]
    sc = d["recompra_scores"][0]
    out += [f["int"](sc["clientes"]), f["int"](sc["acima_15pct"])]
    tot = next(e for e in d["previsao_erro"] if e["categoria"] == "TOTAL")
    out += [f["pct"](tot["wape_arima"]), f["pct"](tot["wape_ingenuo"]),
            f"{d['previsao_resumo']['arima_vence']} de {d['previsao_resumo']['series']}"]
    return out


@pytest.mark.parametrize("arquivo,locale", [("README.md", "pt"), ("README.en.md", "en")])
def test_numeros_do_readme(arquivo, locale):
    d = json.loads(JSON.read_text(encoding="utf-8"))
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    if locale == "en":
        # os nomes de segmento e "X de Y" ficam traduzidos no README em inglês
        trad = {"Fiéis de alto valor": "High-value loyal", "Em risco": "At risk", "Perdidos": "Lost",
                "Recentes de 1 compra": "Recent one-time buyers"}
        for s in d["rfm_perfil"]:
            s["segmento"] = trad[s["segmento"]]
        d["previsao_resumo"]["_en"] = True
    esperados = _esperados(d, _fmt(locale))
    if locale == "en":
        esperados = [e.replace(" de ", " of ") if e[:1].isdigit() and " de " in e else e for e in esperados]
    faltam = [e for e in esperados if e not in texto]
    assert not faltam, f"{arquivo}: faltam {faltam}"


def test_segmentos_distintos():
    d = json.loads(JSON.read_text(encoding="utf-8"))
    nomes = [s["segmento"] for s in d["rfm_perfil"]]
    assert len(set(nomes)) == 4
