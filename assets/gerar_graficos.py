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
    "estudos": ("educacao/plataforma-de-estudos/docs/torre-pt.png", (0, 0, 1, 1)),
}
SEM_INVERTER = {"radar", "estudos"}  # imagens que ficam com as cores originais
# versão em inglês; sem recorte próprio, vale o mesmo do português
EM_INGLES = {
    "6x1": ("setor-publico/escala-5x2-folha/docs/painel-setores-en.jpg", None),
    "otb": ("varejo/open-to-buy/docs/dashboard-1-summary.jpg", None),
    "ruptura": ("varejo/gestao-estoque-varejo/docs/telas-en/painel-0-inicio.jpg", None),
    "futebol": ("futebol-analytics/escalacao-e-contratacoes/escalacao/images/times-en.png", None),
    "preco": ("varejo/pricing-olist/docs/en/home.jpg", (.012, .315, .99, .849)),
    "clientes": ("varejo/thelook-bigquery-ml/imagens/en/repurchase.png", (.015, .32, .64, .935)),
    "dea": ("futebol-analytics/eficiencia-dea/figuras/en/eficientes_por_posicao.png", None),
    "camara": ("setor-publico/votacao-camara-kmeans/data/partidos_por_grupo_en.png", None),
    "atendentes": ("operacoes/dimensionamento-equipe/docs/en/previsto_realizado.png", None),
    "radar": ("marketing/radar-de-tendencias/docs/em_alta-en.png", None),
    "estudos": ("educacao/plataforma-de-estudos/docs/torre-en.png", None),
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
        arquivo, corte = EM_INGLES.get(nome, (caminho, None)) if idioma == "en" else (caminho, None)
        corte = corte or caixa
        original = Image.open(RAIZ / arquivo).convert("RGB")
        w, h = original.size
        grafico = original.crop((int(corte[0] * w), int(corte[1] * h), int(corte[2] * w), int(corte[3] * h)))
        if nome not in SEM_INVERTER:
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
