"""Aplica o padrão visual (PADRAO.md, versão aprovada em 2026-12-05) num relatório Power BI em PBIR já pronto.

Para painéis editados à mão (sem gerador próprio), como o pricing-olist e o eficiencia-dea:
- tema tema-vasco.json no lugar do tema antigo;
- gráficos, tabelas e filtros viram cartões brancos de canto arredondado (raio 20), sem borda visível nem sombra;
- cada linha de cartões de número ganha um cartão preto atrás, com os números em branco;
- fontes: Georgia nos títulos e textos grandes, Trebuchet MS no resto; cores antigas trocadas pelas da paleta;
- linha reta (sem suavizar); topo escuro com logo e nome em Georgia no lugar do banner; "Próximo" sem fundo.

Rode com o Power BI FECHADO. Uso:
    python aplicar_padrao_pbir.py <pasta X.Report> [--paginas id1,id2] [--marca "Vasco Mercados"]
"""
import argparse
import json
import re
import shutil
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TEMA = AQUI / "tema-vasco.json"
LOGO = AQUI.parents[1] / "marca-vasco" / "saida" / "mercados" / "logo-512.png"
TITULO, CORPO, RAIO = "Georgia", "Trebuchet MS", 20
SEM_CARTAO = {"textbox", "image", "actionButton", "pageNavigator", "card", "shape", "basicShape"}
TROCA_COR = {"#495057": "#4A4745", "#6C757D": "#8A8683", "#BDBDBD": "#C9C5C1", "#ADB5BD": "#C9C5C1",
             "#F2F2F2": "#E3DFDB", "#F3F5F7": "#E3DFDB", "#E1E5EA": "#E3DFDB", "#8E1B1B": "#9E1C1C",
             "#E57373": "#E5605F", "#CED4DA": "#C9C5C1", "#1F6FB2": "#111111"}
BANNER = re.compile(r"banner-vasco-[a-z]+\.png")


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def cor(h):
    return {"solid": {"color": lit(f"'{h}'")}}


def props(lista):
    """Primeiro item sem selector de um objeto (cria se faltar) e devolve o dict de propriedades."""
    for item in lista:
        if "selector" not in item:
            return item.setdefault("properties", {})
    lista.insert(0, {"properties": {}})
    return lista[0]["properties"]


def cartao_redondo(vco, fundo):
    vco["background"] = [{"properties": {"show": lit("true"), "color": cor(fundo), "transparency": lit("0D")}}]
    vco["border"] = [{"properties": {"show": lit("true"), "color": cor(fundo), "radius": lit(f"{RAIO}D")}}]
    vco["dropShadow"] = [{"properties": {"show": lit("false")}}]


def sem_caixa(vco):
    vco["background"] = [{"properties": {"show": lit("false")}}]
    vco["border"] = [{"properties": {"show": lit("false")}}]
    vco["dropShadow"] = [{"properties": {"show": lit("false")}}]


def fontes(o):
    """Troca toda fonte por Trebuchet MS (literal do PBIR ou texto de caixa de texto)."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "fontFamily":
                o[k] = lit(f"'{CORPO}'") if isinstance(v, dict) else CORPO
            else:
                fontes(v)
    elif isinstance(o, list):
        for v in o:
            fontes(v)


def caixa_texto(nome, x, y, w, h, z, texto=" ", pt=14, cor_txt="#111111", fonte=CORPO, fundo=None, redondo=False):
    estilo = {"fontSize": f"{pt}pt", "color": cor_txt, "fontFamily": fonte}
    vco = {"title": [{"properties": {"show": lit("false")}}],
           "padding": [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]}
    if fundo and redondo:
        cartao_redondo(vco, fundo)
    elif fundo:
        vco["background"] = [{"properties": {"show": lit("true"), "color": cor(fundo), "transparency": lit("0D")}}]
        vco["border"] = [{"properties": {"show": lit("false")}}]
    else:
        sem_caixa(vco)
    return {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json",
            "name": nome, "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
            "visual": {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": [
                {"textRuns": [{"value": texto, "textStyle": estilo}]}]}}]},
                "visualContainerObjects": vco, "drillFilterOtherVisuals": True}}


def imagem(nome, x, y, w, h, z, arquivo):
    return {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json",
            "name": nome, "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
            "visual": {"visualType": "image", "objects": {"image": [{"properties": {"sourceFile": {"image": {
                "name": lit(f"'{arquivo}'"), "url": {"expr": {"ResourcePackageItem": {
                    "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": arquivo}}},
                "scaling": lit("'Fit'")}}}}]}, "visualContainerObjects": {
                "title": [{"properties": {"show": lit("false")}}], **_sem_caixa_dict()}, "drillFilterOtherVisuals": True}}


def _sem_caixa_dict():
    d = {}
    sem_caixa(d)
    return d


def fundo_branco(v):
    """Caixa de texto com fundo branco ligado (serve de cartão atrás de outros visuais)."""
    vis = v.get("visual", {})
    if vis.get("visualType") != "textbox":
        return False
    bg = json.dumps(vis.get("visualContainerObjects", {}).get("background", ""))
    return "#FFFFFF" in bg.upper() and '"false"' not in bg


def dentro(p, q):
    return (q["x"] <= p["x"] and q["y"] <= p["y"] and p["x"] + p["width"] <= q["x"] + q["width"]
            and p["y"] + p["height"] <= q["y"] + q["height"])


def tarja(v):
    """Faixinha colorida decorativa (caixa de texto de até 6 px de altura)."""
    return v.get("visual", {}).get("visualType") == "textbox" and v["position"]["height"] <= 6


def estiliza(v, no_cartao_branco=False):
    """Aplica o padrão num visual (dict do visual.json), no lugar."""
    vis = v.get("visual")
    if not vis:
        return
    tipo = vis.get("visualType")
    vco = vis.setdefault("visualContainerObjects", {})
    objs = vis.setdefault("objects", {})
    fontes(vis)
    if tipo == "card" and no_cartao_branco:   # número dentro de cartão branco: continua escuro
        sem_caixa(vco)
        props(objs.setdefault("labels", []))["color"] = cor("#111111")
        props(objs.setdefault("categoryLabels", []))["color"] = cor("#4A4745")
        return
    if tipo == "textbox":   # texto grande (pergunta da página) em Georgia, sem negrito
        if fundo_branco(v):
            cartao_redondo(vco, "#FFFFFF")
        for par in objs.get("general", [{}])[0].get("properties", {}).get("paragraphs", []):
            for run in par.get("textRuns", []):
                st = run.get("textStyle", {})
                pt = float(st.get("fontSize", "0pt").rstrip("pt") or 0)
                if pt >= 20 or (pt >= 18 and st.get("fontWeight") == "bold"):   # título; texto corrido fica em Trebuchet
                    st["fontFamily"] = TITULO
                    st.pop("fontWeight", None)
    elif tipo == "pageNavigator":   # menu claro no topo escuro, página atual em branco com sublinhado vermelho
        for item in objs.get("text", []):
            estado = item.get("selector", {}).get("id", "default")
            item.setdefault("properties", {})["fontColor"] = cor("#C9C5C1" if estado == "default" else "#FFFFFF")
    elif tipo == "card":
        sem_caixa(vco)
        props(objs.setdefault("labels", []))["color"] = cor("#FFFFFF")
        props(objs.setdefault("categoryLabels", []))["color"] = cor("#C9C5C1")
    elif tipo == "actionButton" and "Próximo" in json.dumps(objs, ensure_ascii=False):
        objs["fill"] = [{"properties": {"show": lit("false")}}]
        objs["outline"] = [{"properties": {"show": lit("false")}}]
        for item in objs.get("text", []):
            if item.get("selector", {}).get("id") == "default":
                item["properties"]["fontColor"] = cor("#111111")
                item["properties"]["bold"] = lit("false")
    elif tipo not in SEM_CARTAO:
        cartao_redondo(vco, "#FFFFFF")
        vco["padding"] = [{"properties": {"top": lit("12D"), "bottom": lit("12D"), "left": lit("16D"),
                                          "right": lit("16D")}}]
        t = props(vco.setdefault("title", []))
        t.update({"fontFamily": lit(f"'{TITULO}'"), "bold": lit("false"), "fontColor": cor("#111111"),
                  "fontSize": lit("14D")})
        vco["subTitle"] = [{"properties": {"show": lit("false")}}]
        if tipo == "lineChart":
            props(objs.setdefault("lineStyles", []))["lineChartType"] = lit("'linear'")


def troca_cores(texto):
    for velho, novo in TROCA_COR.items():
        texto = re.sub(re.escape(velho), novo, texto, flags=re.I)
    return texto


def pagina(pasta, marca, tem_banner):
    vis_dir = pasta / "visuals"
    visuais = {}
    for f in vis_dir.glob("*/visual.json"):
        visuais[f] = json.loads(f.read_text(encoding="utf-8"))
    novos = []
    # topo escuro no lugar do banner
    for f, v in list(visuais.items()):
        if BANNER.search(json.dumps(v)):
            shutil.rmtree(f.parent)
            del visuais[f]
            novos += [caixa_texto("vmtopo00000000000001", 0, 0, 1920, 108, 5, fundo="#111111"),
                      imagem("vmlogoimg00000000001", 32, 24, 60, 60, 6, "logo-vasco-mercados.png"),
                      caixa_texto("vmmarca0000000000001", 100, 28, 360, 52, 7, marca, 20, "#FFFFFF", TITULO)]
    for f, v in list(visuais.items()):   # tarjas coloridas saem (contam como "tarja" na rubrica)
        if tarja(v):
            shutil.rmtree(f.parent)
            del visuais[f]
    cartoes = [v["position"] for v in visuais.values() if v.get("visual", {}).get("visualType") == "card"]
    for f, v in list(visuais.items()):   # caixa branca atrás de cada KPI sai: a linha toda ganha um cartão preto
        if fundo_branco(v) and v["position"]["height"] <= 200 and any(dentro(c, v["position"]) for c in cartoes):
            shutil.rmtree(f.parent)
            del visuais[f]
    brancos = [v["position"] for v in visuais.values() if fundo_branco(v)]
    em_branco = {id(v) for v in visuais.values() if any(dentro(v["position"], q) for q in brancos)}
    for v in visuais.values():
        estiliza(v, id(v) in em_branco)
    # linha de cartões de número (fora de cartão branco): um cartão preto atrás de cada linha
    linhas = {}
    for v in visuais.values():
        if v.get("visual", {}).get("visualType") == "card" and id(v) not in em_branco:
            p = v["position"]
            linhas.setdefault((round(p["y"]), round(p["height"])), []).append(p)
    for k, ((y, h), ps) in enumerate(sorted(linhas.items())):
        x0, x1 = min(p["x"] for p in ps), max(p["x"] + p["width"] for p in ps)
        novos.append(caixa_texto(f"vmbloconum{k:010d}", x0, y, x1 - x0, h, 50 + k, fundo="#111111", redondo=True))
    for f, v in visuais.items():
        f.write_text(troca_cores(json.dumps(v, indent=2, ensure_ascii=False)), encoding="utf-8")
    for v in novos:
        d = vis_dir / v["name"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8")


def relatorio(rep, logo):
    """Tema novo e logo registrados em report.json."""
    rr = rep / "StaticResources" / "RegisteredResources"
    shutil.copy(TEMA, rr / TEMA.name)
    shutil.copy(logo, rr / "logo-vasco-mercados.png")
    rj = rep / "definition" / "report.json"
    r = json.loads(rj.read_text(encoding="utf-8"))
    antigo = r["themeCollection"]["customTheme"]["name"]
    r["themeCollection"]["customTheme"]["name"] = TEMA.name
    for pac in r.get("resourcePackages", []):
        if pac["name"] == "RegisteredResources":
            itens = [i for i in pac["items"] if i["name"] != antigo]
            nomes = {i["name"] for i in itens}
            itens.append({"name": TEMA.name, "path": TEMA.name, "type": "CustomTheme"})
            if "logo-vasco-mercados.png" not in nomes:
                itens.append({"name": "logo-vasco-mercados.png", "path": "logo-vasco-mercados.png", "type": "Image"})
            pac["items"] = itens
    rj.write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("relatorio", type=Path)
    ap.add_argument("--paginas", default="")
    ap.add_argument("--marca", default="Vasco Mercados")
    ap.add_argument("--logo", type=Path, default=LOGO, help="logo-512.png da marca do painel")
    a = ap.parse_args()
    rep = a.relatorio
    relatorio(rep, a.logo)
    so = set(filter(None, a.paginas.split(",")))
    for pg in (rep / "definition" / "pages").iterdir():
        if pg.is_dir() and (not so or pg.name in so):
            pagina(pg, a.marca, True)
    print("ok:", rep)


if __name__ == "__main__":
    main()
