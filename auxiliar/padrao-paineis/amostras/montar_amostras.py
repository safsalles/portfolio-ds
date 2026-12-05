"""Amostras de fundo/topo para o Sérgio escolher, pintadas sobre o print real da Visão geral (estoque).

Não mexe no painel: só gera PNGs em amostras/. Uso: python montar_amostras.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent / "avaliacoes" / "gestao-estoque-varejo" / "depois" / "visao-geral.png"
FONTES = Path(r"C:\Windows\Fonts")
FUNDO_ATUAL = np.array([0xF5, 0xF2, 0xEF])

# blocos de conteúdo da página (coordenadas do print 1532x862)
BLOCOS = [(16, 150, 520, 295), (540, 150, 1516, 295),          # filtro | números
          (16, 318, 520, 812), (540, 318, 1516, 565), (540, 580, 1516, 812)]
MENU = [("Início", 427), ("Visão geral", 554), ("Por área", 681), ("Perda de venda", 808),
        ("Transferências", 935), ("Estoque", 1062), ("Lojas", 1189), ("Fornecedores", 1316), ("Detalhe", 1443)]


def hexa(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)])


def repinta(img, fora, dentro, faixas=None):
    """Troca o fundo atual: `fora` na página, `dentro` nos blocos (ou nas faixas inteiras de largura)."""
    a = np.asarray(img.convert("RGB")).astype(int)
    eh_fundo = np.abs(a - FUNDO_ATUAL).sum(axis=2) <= 9
    alvo = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in (faixas or BLOCOS):
        alvo[y0:y1, x0:x1] = True
    a[eh_fundo & ~alvo] = hexa(fora)
    a[eh_fundo & alvo] = hexa(dentro)
    return Image.fromarray(a.astype(np.uint8))


def topo_escuro(img):
    d = ImageDraw.Draw(img)
    logo = img.crop((24, 12, 76, 64))
    d.rectangle((0, 0, img.width, 78), fill="#111111")
    img.paste(logo, (24, 12))
    d.text((86, 38), "Vasco Mercados", font=ImageFont.truetype(str(FONTES / "georgia.ttf"), 22), fill="#FFFFFF",
           anchor="lm")
    f, fb = ImageFont.truetype(str(FONTES / "trebuc.ttf"), 13), ImageFont.truetype(str(FONTES / "trebucbd.ttf"), 13)
    for nome, x in MENU:
        atual = nome == "Visão geral"
        d.text((x, 38), nome, font=fb if atual else f, fill="#FFFFFF" if atual else "#C9C5C1", anchor="mm")
    d.rectangle((495, 58, 613, 60), fill="#D62828")
    return img


def rotulo(img, texto):
    """Faixa com o nome da variante embaixo do print."""
    out = Image.new("RGB", (img.width, img.height + 44), "#FFFFFF")
    out.paste(img, (0, 0))
    ImageDraw.Draw(out).text((16, img.height + 22), texto, font=ImageFont.truetype(str(FONTES / "trebucbd.ttf"), 18),
                             fill="#111111", anchor="lm")
    return out


def main():
    base = Image.open(BASE).convert("RGB")
    variantes = {
        "A": ("A. Blocos claros sem borda: fundo cinza quente, seções em branco",
              repinta(base, "#E6E1DC", "#FFFFFF")),
        "B": ("B. Topo escuro + blocos claros sem borda",
              topo_escuro(repinta(base, "#E6E1DC", "#FFFFFF"))),
        "C": ("C. Topo escuro + faixas: números numa faixa mais escura, gráficos no claro",
              topo_escuro(repinta(base, "#F5F2EF", "#E9E4DE", faixas=[(0, 140, 1532, 305)]))),
    }
    for k, (texto, img) in variantes.items():
        rotulo(img, texto).save(AQUI / f"visao-geral-{k}.png")
    print("ok")


if __name__ == "__main__":
    main()
