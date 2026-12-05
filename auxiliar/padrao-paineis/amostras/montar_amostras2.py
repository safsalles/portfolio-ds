"""Rodada 2 de amostras: página branca. Pinta sobre o print real da variante B (B-real-visao-geral.png).

Não mexe no painel. Uso: python montar_amostras2.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from montar_amostras import hexa, rotulo

AQUI = Path(__file__).resolve().parent
BASE = AQUI / "B-real-visao-geral.png"
PAGINA, BRANCO = np.array([0xE3, 0xDF, 0xDB]), np.array([0xFF, 0xFF, 0xFF])
# blocos brancos do print real (1532x862)
BLOCOS = [(26, 160, 521, 308), (543, 160, 1507, 308), (26, 327, 521, 813), (543, 327, 1507, 560),
          (543, 580, 1507, 813)]
NUMEROS = BLOCOS[1]


def repinta(img, pagina, bloco, faixa_numeros=None):
    a = np.asarray(img.convert("RGB")).astype(int)
    perto = lambda c, tol: np.abs(a - c).sum(axis=2) <= tol
    dentro = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in BLOCOS:
        dentro[y0:y1, x0:x1] = True
    topo = np.zeros(a.shape[:2], bool)
    topo[:78, :] = True
    # tons entre o cinza da página e o branco (borda serrilhada dos blocos) também contam como fundo
    claro = (a.min(axis=2) >= 0xDA) & (a.max(axis=2) - a.min(axis=2) <= 9)
    fundo_pag = (perto(PAGINA, 9) | claro) & ~topo & ~dentro
    fundo_bloco = (perto(BRANCO, 3) | (claro & ~perto(PAGINA, 3))) & dentro
    fundo_pag |= perto(PAGINA, 9) & dentro & ~topo   # sobra cinza encostada na borda, por dentro
    a[fundo_pag & dentro] = hexa(bloco)
    fundo_pag &= ~dentro
    a[fundo_pag] = hexa(pagina)
    a[fundo_bloco] = hexa(bloco)
    if faixa_numeros:   # faixa de largura total atrás dos números
        x0, y0, x1, y1 = NUMEROS
        faixa = np.zeros(a.shape[:2], bool)
        faixa[y0:y1, :] = True
        a[(fundo_pag | fundo_bloco) & faixa] = hexa(faixa_numeros)
    return Image.fromarray(a.astype(np.uint8))


def reguas(img, cor="#111111", esp=2):
    """Régua fina em cima de cada seção (estilo jornal), no lugar da caixa."""
    d = ImageDraw.Draw(img)
    for x0, y0, x1, _ in BLOCOS:
        d.rectangle((x0, y0, x1, y0 + esp - 1), fill=cor)
    return img


def main():
    base = Image.open(BASE).convert("RGB")
    variantes = {
        "A": ("A. Página branca, seções num cinza bem claro (o inverso da B)",
              repinta(base, "#FFFFFF", "#F5F2EF")),
        "B": ("B. Página branca, sem caixas: régua preta fina em cima de cada seção (estilo jornal)",
              reguas(repinta(base, "#FFFFFF", "#FFFFFF"))),
        "C": ("C. Página branca com régua + faixa clara só atrás dos números",
              reguas(repinta(base, "#FFFFFF", "#FFFFFF", faixa_numeros="#F5F2EF"))),
    }
    for k, (texto, img) in variantes.items():
        rotulo(img, texto).save(AQUI / f"r2-visao-geral-{k}.png")
    print("ok")


if __name__ == "__main__":
    main()
