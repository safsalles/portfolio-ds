"""Rodada 3 de amostras: cartões brancos com canto bem arredondado e um cartão preto de destaque
(referências do Sérgio: painéis monocromáticos com cartões arredondados). Pinta sobre B-real-visao-geral.png.

Não mexe no painel. Uso: python montar_amostras3.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from montar_amostras import rotulo

AQUI = Path(__file__).resolve().parent
BASE = AQUI / "B-real-visao-geral.png"
PAGINA = (0xE3, 0xDF, 0xDB)
APROX = [(26, 160, 521, 308), (543, 160, 1507, 308), (26, 327, 521, 813), (543, 327, 1507, 560),
         (543, 580, 1507, 813)]
RAIO = 18


def ajusta(a, r):
    """Acha a borda exata do bloco branco perto do retângulo aproximado."""
    x0, y0, x1, y1 = r
    branco = (a >= 250).all(axis=2)
    ym, xm = (y0 + y1) // 2, (x0 + x1) // 2
    xs = [x for x in range(x0 - 6, x1 + 6) if branco[y0 + 6, x]]
    ys = [y for y in range(y0 - 6, y1 + 6) if branco[y, x0 + 6]]
    return (min(xs), min(ys), max(xs) + 1, max(ys) + 1)


def arredonda(img, rects, fundo=PAGINA):
    """Pinta com a cor da página o que fica fora do retângulo de canto arredondado."""
    mask = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(mask)
    for x0, y0, x1, y1 in rects:
        d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), RAIO, fill=255)
    a, m = np.asarray(img).copy(), np.asarray(mask)
    caixa = np.zeros(m.shape, bool)
    for x0, y0, x1, y1 in rects:
        caixa[y0:y1, x0:x1] = True
    a[caixa & (m == 0)] = fundo
    return Image.fromarray(a)


def inverte(img, r):
    """Cartão preto com texto branco: inverte as cores dentro do retângulo."""
    a = np.asarray(img).copy()
    x0, y0, x1, y1 = r
    a[y0:y1, x0:x1] = 255 - a[y0:y1, x0:x1]
    return Image.fromarray(a)


def separa(img, r, n, gap=16):
    """Corta um bloco em n cartões iguais, com gap da cor da página entre eles."""
    x0, y0, x1, y1 = r
    w = (x1 - x0 - gap * (n - 1)) / n
    partes = [(round(x0 + k * (w + gap)), y0, round(x0 + k * (w + gap) + w), y1) for k in range(n)]
    d = ImageDraw.Draw(img)
    for (_, _, xa, _), (xb, _, _, _) in zip(partes, partes[1:]):
        d.rectangle((xa, y0, xb - 1, y1 - 1), fill=PAGINA)
    return partes


def main():
    base = Image.open(BASE).convert("RGB")
    rects = [ajusta(np.asarray(base), r) for r in APROX]

    # A: blocos atuais com canto arredondado; a linha de números vira um cartão preto
    a = inverte(base.copy(), rects[1])
    a = arredonda(a, rects)
    # B: cada número no seu cartão; só o principal em preto
    b = base.copy()
    nums = separa(b, rects[1], 4)
    b = inverte(b, nums[0])
    b = arredonda(b, [rects[0]] + nums + rects[2:])
    for k, (texto, img) in {"A": ("A. Cartões arredondados; a faixa de números vira um cartão preto", a),
                            "B": ("B. Cartões arredondados; um cartão por número, só o principal em preto", b)}.items():
        rotulo(img, texto).save(AQUI / f"r3-visao-geral-{k}.png")
    print("ok", rects)


if __name__ == "__main__":
    main()
