"""Ajustes do pricing-olist depois de aplicar_padrao_pbir.py (padrão visual A, 2026-12-05).

- Início: as setas entre os passos saem do vermelho (o destaque da página é o passo 1).
- Receita: barras em cinza e só a maior categoria (health_beauty) em vermelho; eixo até R$ 1,6 Mi
  para o rótulo da maior barra caber do lado de fora.
Rode com o Power BI FECHADO: python ajustes_padrao_A.py
"""
import json
from pathlib import Path

PAGINAS = Path(__file__).resolve().parent / "pbip" / "pricing-olist.Report" / "definition" / "pages"


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def cor(h):
    return {"solid": {"color": lit(f"'{h}'")}}


def edita(pagina, prefixo, funcao):
    for f in (PAGINAS / pagina / "visuals").glob(f"{prefixo}*/visual.json"):
        v = json.loads(f.read_text(encoding="utf-8"))
        funcao(v)
        f.write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8")


def setas_cinza(v):
    for par in v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]:
        for run in par["textRuns"]:
            run["textStyle"]["color"] = "#C9C5C1"


def barras_receita(v):
    col = {"Column": {"Expression": {"SourceRef": {"Entity": "fato_itens"}}, "Property": "categoria"}}
    objs = v["visual"].setdefault("objects", {})
    objs["dataPoint"] = [
        {"properties": {"fill": cor("#8A8683")}},
        {"properties": {"fill": cor("#D62828")},
         "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col,
                                                           "Right": {"Literal": {"Value": "'health_beauty'"}}}}}]}},
    ]
    eixo = objs.setdefault("valueAxis", [{"properties": {}}])
    eixo[0].setdefault("properties", {})["end"] = lit("1600000D")


def cores_fixas(entidade, coluna, cores):
    """Troca a cor por medida (que tem vermelho) por cores fixas por categoria, só neste visual."""
    col = {"Column": {"Expression": {"SourceRef": {"Entity": entidade}}, "Property": coluna}}

    def f(v):
        v["visual"]["objects"]["dataPoint"] = [
            {"properties": {"fill": cor(c)},
             "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col,
                                                              "Right": {"Literal": {"Value": f"'{k}'"}}}}}]}}
            for k, c in cores.items()]
    return f


def linha_cinza(v):
    for item in v["visual"]["objects"].get("xAxisReferenceLine", []):
        item["properties"]["lineColor"] = cor("#8A8683")


if __name__ == "__main__":
    # Início: o destaque é só o passo 1; nos passos 2 a 4 o vermelho vira cinza
    edita("d5a0000000000000p000", "in2p2grafico", cores_fixas("elasticidades", "Grupo de ação", {
        "Promoção rende menos": "#111111", "Vigiar concorrência": "#8A8683",
        "Sem evidência de sensibilidade": "#C9C5C1"}))
    edita("d5a0000000000000p000", "in2p4grafico", cores_fixas("classificacao", "Sensibilidade", {
        "Pouco sensíveis": "#111111", "Sensíveis": "#8A8683", "Sem conclusão": "#C9C5C1"}))
    edita("d5a0000000000000p000", "in2p3grafico", linha_cinza)
    edita("d5a0000000000000p000", "in3seta", setas_cinza)
    edita("1a4125cd404dd08db6d4", "8e0f6a45a2e6", barras_receita)
    print("ok")
