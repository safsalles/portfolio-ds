"""Desenho do logo: quadrado preto, faixa diagonal branca, símbolo vermelho e contorno branco."""
from PIL import Image, ImageDraw, ImageFont

from .cores import CORES
from .simbolos import SIMBOLOS

# Faixa do canto superior direito ao inferior esquerdo: 60,8 graus com a horizontal
# (como a faixa da camisa do Vasco, medida em 60,5) e largura horizontal 44.
FAIXA = [(56, 0), (100, 0), (44, 100), (0, 100)]
FIO_PRETO = 2         # fio preto por fora: define o quadrado em fundo branco
CONTORNO_BRANCO = 5   # contorno branco por dentro do fio: destaca o logo em fundo preto
CONTORNO_SIMBOLO = 3  # quanto o contorno preto do símbolo passa do traço vermelho
AREA_SIMBOLO = 60     # lado da área central onde todo símbolo é encaixado


def _caixa(prims, contorno=True):
    """Caixa que o símbolo ocupa, contando a espessura do traço e, se pedido, o contorno preto."""
    c = CONTORNO_SIMBOLO if contorno else 0
    xs, ys = [], []
    for p in prims:
        if p["tipo"] == "linha":
            m = p["largura"] / 2 + c
            for x, y in p["pontos"]:
                xs += [x - m, x + m]; ys += [y - m, y + m]
        else:
            (x, y), r = p["centro"], p["raio"] + c
            xs += [x - r, x + r]; ys += [y - r, y + r]
    return min(xs), min(ys), max(xs), max(ys)


def encaixar(prims, area=AREA_SIMBOLO):
    """Escala e centraliza o símbolo para caber num quadrado `area` no meio do logo."""
    # O contorno preto tem espessura fixa; só o traço vermelho escala.
    x0, y0, x1, y1 = _caixa(prims, contorno=False)
    f = (area - 2 * CONTORNO_SIMBOLO) / max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    mover = lambda x, y: (50 + (x - cx) * f, 50 + (y - cy) * f)
    out = []
    for p in prims:
        if p["tipo"] == "linha":
            out.append({**p, "pontos": [mover(x, y) for x, y in p["pontos"]], "largura": p["largura"] * f})
        else:
            out.append({**p, "centro": mover(*p["centro"]), "raio": p["raio"] * f})
    return out


def _primitivas(simbolo):
    return [] if simbolo is None else encaixar(SIMBOLOS[simbolo])


def _svg_prims(prims, cor, extra):
    partes = []
    for p in prims:
        if p["tipo"] == "linha":
            pts = " ".join(f"{x},{y}" for x, y in p["pontos"])
            partes.append(f'<polyline points="{pts}" fill="none" stroke="{cor}" '
                          f'stroke-width="{p["largura"] + 2 * extra}" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            (x, y), r = p["centro"], p["raio"]
            partes.append(f'<circle cx="{x}" cy="{y}" r="{r + extra}" fill="{cor}"/>')
    return "".join(partes)


def logo_svg(simbolo: str | None) -> str:
    """Logo em SVG (viewBox 0-100). simbolo=None dá o logo padrão, sem símbolo."""
    prims = _primitivas(simbolo)
    faixa = " ".join(f"{x},{y}" for x, y in FAIXA)
    m = FIO_PRETO + CONTORNO_BRANCO / 2
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            f'<rect width="100" height="100" fill="{CORES["preto"]}"/>'
            f'<polygon points="{faixa}" fill="{CORES["branco"]}"/>'
            + _svg_prims(prims, CORES["preto"], CONTORNO_SIMBOLO)
            + _svg_prims(prims, CORES["vermelho"], 0)
            + f'<rect class="contorno" x="{m}" y="{m}" width="{100 - 2 * m}" height="{100 - 2 * m}" '
              f'fill="none" stroke="{CORES["branco"]}" stroke-width="{CONTORNO_BRANCO}"/>'
              f'<rect x="{FIO_PRETO / 2}" y="{FIO_PRETO / 2}" width="{100 - FIO_PRETO}" height="{100 - FIO_PRETO}" '
              f'fill="none" stroke="{CORES["preto"]}" stroke-width="{FIO_PRETO}"/></svg>')


def _png_prims(d, prims, cor, extra, s):
    for p in prims:
        if p["tipo"] == "linha":
            w = (p["largura"] + 2 * extra) * s
            pts = [(x * s, y * s) for x, y in p["pontos"]]
            d.line(pts, fill=cor, width=round(w), joint="curve")
            for x, y in pts:
                d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=cor)
        else:
            (x, y), r = p["centro"], p["raio"] + extra
            d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=cor)


def logo_png(simbolo: str | None, lado: int) -> Image.Image:
    """Logo em PNG (RGBA) com `lado` pixels. Desenha 4 vezes maior e reduz, para bordas suaves."""
    grande = lado * 4
    s = grande / 100
    img = Image.new("RGBA", (grande, grande), CORES["preto"])
    d = ImageDraw.Draw(img)
    d.polygon([(x * s, y * s) for x, y in FAIXA], fill=CORES["branco"])
    prims = _primitivas(simbolo)
    _png_prims(d, prims, CORES["preto"], CONTORNO_SIMBOLO, s)
    _png_prims(d, prims, CORES["vermelho"], 0, s)
    fio = round(FIO_PRETO * s)
    d.rectangle([fio, fio, grande - 1 - fio, grande - 1 - fio], outline=CORES["branco"], width=round(CONTORNO_BRANCO * s))
    d.rectangle([0, 0, grande - 1, grande - 1], outline=CORES["preto"], width=fio)
    return img.resize((lado, lado), Image.LANCZOS)


FONTE_NEGRITO = r"C:\Windows\Fonts\segoeuib.ttf"
FONTE_NORMAL = r"C:\Windows\Fonts\segoeui.ttf"
LIMITE_TEXTO = 860  # o nome nunca passa deste x: o resto do banner é do menu


def _fonte(caminho, tamanho):
    try:
        return ImageFont.truetype(caminho, tamanho)
    except OSError:
        return ImageFont.truetype("DejaVuSans.ttf", tamanho)


def _texto_espacado(d, xy, texto, fonte, cor, espaco):
    """Escreve letra por letra com `espaco` px extra entre elas."""
    x, y = xy
    for ch in texto:
        d.text((x, y), ch, font=fonte, fill=cor)
        x += d.textlength(ch, font=fonte) + espaco


def _largura_espacada(d, texto, fonte, espaco):
    return sum(d.textlength(ch, font=fonte) for ch in texto) + espaco * (len(texto) - 1)


def banner_png(ramo: str, simbolo: str, largura: int = 1920, altura: int = 108) -> Image.Image:
    """Faixa do banner do Power BI: preta, logo à esquerda, VASCO e o ramo, fio vermelho embaixo."""
    fio = 4
    img = Image.new("RGB", (largura, altura), CORES["preto"])
    d = ImageDraw.Draw(img)
    lado = round((altura - fio) * 0.7)
    y_logo = (altura - fio - lado) // 2
    logo = logo_png(simbolo, lado)
    img.paste(logo, (40, y_logo), logo)
    x_txt = 40 + lado + 22
    d.text((x_txt, y_logo - 6), "VASCO", font=_fonte(FONTE_NEGRITO, round(lado * 0.47)), fill=CORES["branco"])
    tam = round(lado * 0.23)
    ramo_mai = ramo.upper()
    while tam > 8 and x_txt + _largura_espacada(d, ramo_mai, _fonte(FONTE_NORMAL, tam), tam * 0.3) > LIMITE_TEXTO:
        tam -= 1
    _texto_espacado(d, (x_txt + 1, y_logo + lado * 0.62), ramo_mai, _fonte(FONTE_NORMAL, tam),
                    CORES["cinza_claro"], tam * 0.3)
    d.rectangle([0, altura - fio, largura, altura], fill=CORES["vermelho"])
    return img


def _solido(cor):
    return {"solid": {"color": cor}}


def tema_powerbi(ramo: str) -> dict:
    """Tema do Power BI da empresa Vasco <ramo>, com as cores da marca."""
    c = CORES
    eixo = {"fontSize": 11, "labelColor": _solido(c["texto_sec"]), "showAxisTitle": False}
    sem_moldura = {"*": {"background": [{"show": False}], "border": [{"show": False}],
                         "title": [{"show": False}], "padding": [{"top": 0, "bottom": 0, "left": 0, "right": 0}]}}
    return {
        "name": f"Vasco {ramo}",
        "dataColors": [c["preto"], c["vermelho"], c["cinza"], c["cinza_claro"],
                       "#343A40", "#ADB5BD", "#8B1E1E", "#DEE2E6"],
        "background": c["branco"],
        "foreground": c["preto"],
        "tableAccent": c["vermelho"],
        "textClasses": {
            "callout": {"fontSize": 28, "fontFace": "Segoe UI Semibold", "color": c["preto"]},
            "title": {"fontSize": 14, "fontFace": "Segoe UI Semibold", "color": c["preto"]},
            "header": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": c["preto"]},
            "label": {"fontSize": 11, "fontFace": "Segoe UI", "color": c["texto_sec"]},
        },
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": True, "color": _solido(c["branco"]), "transparency": 0}],
                "border": [{"show": True, "color": _solido(c["borda"]), "radius": 10}],
                "dropShadow": [{"show": False}],
                "padding": [{"top": 12, "bottom": 12, "left": 16, "right": 16}],
                "title": [{"show": True, "fontSize": 14, "bold": True, "fontColor": _solido(c["preto"])}],
                "subTitle": [{"show": False}],
                "categoryAxis": [eixo],
                "valueAxis": [{**eixo, "gridlineColor": _solido("#EEEEEE")}],
                "legend": [{"fontSize": 11, "position": "Top", "labelColor": _solido(c["texto_sec"])}],
            }},
            "page": {"*": {
                "background": [{"color": _solido(c["fundo"]), "transparency": 0}],
                "outspace": [{"color": _solido(c["fundo"]), "transparency": 0}],
            }},
            **{v: sem_moldura for v in ("textbox", "image", "actionButton", "pageNavigator", "shape")},
            "tableEx": {"*": {
                "columnHeaders": [{"fontSize": 11, "bold": True, "fontColor": _solido(c["branco"]),
                                   "backColor": _solido(c["preto"])}],
                "values": [{"fontSize": 11, "fontColorPrimary": _solido(c["preto"]),
                            "backColorPrimary": _solido(c["branco"]),
                            "fontColorSecondary": _solido(c["preto"]), "backColorSecondary": _solido("#F7F7F7")}],
                "grid": [{"gridVertical": False, "gridHorizontal": True,
                          "gridHorizontalColor": _solido("#EEEEEE"), "rowPadding": 7}],
            }},
        },
    }
