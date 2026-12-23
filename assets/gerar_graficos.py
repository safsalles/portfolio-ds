"""Cartões da capa: recorta o gráfico principal de cada projeto e o passa para o fundo escuro."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import textos_cartoes as gc

RAIZ = Path(__file__).parent.parent
FUNDO = (17, 17, 17)
# nome: (imagem, recorte em fração: esquerda, topo, direita, base)
FONTES = {
    "6x1": ("setor-publico/escala-5x2-folha/docs/painel-setores.jpg", (.015, .35, .59, .96)),
    "otb": ("varejo/open-to-buy/docs/painel-1-resumo.jpg", (.235, .2, .995, .53)),
    "futebol": ("futebol-analytics/escalacao-e-contratacoes/escalacao/images/times.png", (0, 0, 1, .245)),
    "preco": ("varejo/pricing-olist/docs/painel-0-inicio.jpg", (.015, .34, .985, .93)),
    "ruptura": ("varejo/gestao-estoque-varejo/docs/telas/painel-0-inicio.jpg", (.015, .19, .61, .96)),
    "clientes": ("varejo/thelook-bigquery-ml/imagens/painel-recompra.png", (.015, .32, .64, .98)),
    "atendentes": ("operacoes/dimensionamento-equipe/docs/previsto_realizado.png", (0, 0, 1, 1)),
    "dea": ("futebol-analytics/eficiencia-dea/figuras/eficientes_por_posicao.png", (0, 0, 1, 1)),
    "camara": ("setor-publico/votacao-camara-kmeans/data/partidos_por_grupo.png", (0, 0, 1, 1)),
    "radar": ("marketing/radar-de-tendencias/docs/em_alta.png", (.04, .28, .96, .95)),
}
JA_ESCUROS = {"radar"}  # imagens que já têm fundo escuro
# recortes iguais, com o painel em inglês onde ele existe
EM_INGLES = {
    "6x1": "setor-publico/escala-5x2-folha/docs/painel-setores-en.jpg",
    "otb": "varejo/open-to-buy/docs/dashboard-1-summary.jpg",
    "ruptura": "varejo/gestao-estoque-varejo/docs/telas-en/painel-0-inicio.jpg",
}


def escurecer(img):
    """Inverte só a luminosidade: branco vira o fundo, e as cores (o vermelho) continuam."""
    a = np.asarray(img.convert("RGB"), dtype=float)
    soma = a.max(axis=2) + a.min(axis=2)
    a = a + (255 - soma)[..., None]  # mesma matiz, luminosidade invertida
    a = 17 + np.clip(a, 0, 255) * (255 - 17) / 255
    return Image.fromarray(a.astype("uint8"))


def fonte(nome, tam):
    return ImageFont.truetype(f"C:/Windows/Fonts/{nome}", tam)


for nome, (caminho, caixa) in FONTES.items():
    for idioma, (titulo, numero, l1, l2, _) in zip(("pt", "en"), gc.CARTOES[nome]):
        fonte_img = EM_INGLES.get(nome, caminho) if idioma == "en" else caminho
        original = Image.open(RAIZ / fonte_img).convert("RGB")
        w, h = original.size
        grafico = original.crop((int(caixa[0] * w), int(caixa[1] * h), int(caixa[2] * w), int(caixa[3] * h)))
        if nome not in JA_ESCUROS:
            grafico = escurecer(grafico)
        fator = min(840 / grafico.width, 620 / grafico.height)
        grafico = grafico.resize((int(grafico.width * fator), int(grafico.height * fator)), Image.LANCZOS)
        card = Image.new("RGB", (880, 165 + grafico.height + 24), FUNDO)
        d = ImageDraw.Draw(card)
        d.text((30, 24), titulo, font=fonte("georgia.ttf", 36), fill="#ffffff")
        d.rectangle((30, 76, 100, 81), fill="#d62828")
        d.text((30, 96), f"{numero}  {l1} {l2}", font=fonte("segoeui.ttf", 26), fill="#c9c6c0")
        card.paste(grafico, ((880 - grafico.width) // 2, 165))
        card.save(RAIZ / "assets" / f"{nome}-{idioma}.png", optimize=True)
