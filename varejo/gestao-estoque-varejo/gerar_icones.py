"""Gera as imagens da página Início: ícones das áreas e o fluxograma de responsabilidade.

Precisa do Windows (Trebuchet MS e Georgia; os ícones usam Segoe Fluent Icons). Uso: python gerar_icones.py
O fluxograma segue auxiliar/padrao-paineis/PADRAO.md: sem caixas, sem ícones, fundo transparente.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PASTA = Path(__file__).resolve().parent / "assets" / "icones"
FONTES = Path(r"C:\Windows\Fonts")
ICONES = {"compras": 0xE7BF, "supply": 0xE895, "logistica": 0xE806, "fornecedor": 0xE7B8, "loja": 0xE719}

ESC = 2                      # desenha em 2x para ficar nítido
W, H = 1250, 880             # tamanho do visual na página (px do relatório)
PRETO, VERMELHO, CINZA, BORDA = "#111111", "#D62828", "#4A4745", "#C9C5C1"
CINZA_MEDIO = "#8A8683"


def fonte(nome, pt):
    return ImageFont.truetype(str(FONTES / nome), pt * ESC)


def icone(nome, lado):
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, lado - 1, lado - 1), fill=VERMELHO)
    d.text((lado / 2, lado / 2), chr(ICONES[nome]), font=ImageFont.truetype(str(FONTES / "SegoeIcons.ttf"), lado // 2),
           fill="white", anchor="mm")
    return im


def gerar_icones():
    PASTA.mkdir(parents=True, exist_ok=True)
    for nome in ICONES:
        icone(nome, 240).save(PASTA / f"icone-{nome}.png")


EN = {
    "Produto ativo\nzerado na loja": "Product out\nof stock\nin the store",
    "Entregue direto\nna loja?": "Delivered\ndirect to\nthe store?",
    "Tem mercadoria\nem trânsito\npara a loja?": "Is there stock\nin transit\nto the store?",
    "O pedido tem mais\ndias que o prazo\nCD–loja?": "Is the order older\nthan the DC–store\nlead time?",
    "O CD tem estoque\ndo produto?": "Does the DC have\nthe product in stock?",
    "O pedido de reposição\nfoi digitado?": "Was the replenishment\norder entered?",
    "Outra loja da região\ntem excedente?": "Surplus in another\nstore of the region?",
    "Pedido de compra\nalém do prazo\ndo fornecedor?": "Purchase order\npast the supplier\nlead time?",
    "Pedido da loja ao\nfornecedor aberto?": "Store order to the\nsupplier open?",
    "Aberto há mais dias\nque o prazo do\nfornecedor?": "Open for more days\nthan the supplier\nlead time?",
    "Sim": "Yes", "Não": "No", "Logística": "Logistics", "Supply": "Supply", "Fornecedor": "Supplier",
    "Compras": "Purchasing", "trânsito demorado": "slow transit", "pedido tardio": "late order",
    "sem despacho": "not dispatched", "sem pedido": "no order", "desbalanceamento": "imbalance",
    "entrega atrasada": "late delivery", "sem pedido ou tardio": "no order or late",
    "Entrega direta na loja (não passa pelo CD)": "Direct store delivery (does not go through the DC)",
}


def fluxograma(en=False):
    t = (lambda x: EN.get(x, x)) if en else (lambda x: x)
    img = Image.new("RGBA", (W * ESC, H * ESC), (0, 0, 0, 0))   # transparente: fica sobre o fundo da página
    d = ImageDraw.Draw(img)
    f_q, f_b, f_s, f_lbl = fonte("trebuc.ttf", 14), fonte("trebucbd.ttf", 15), fonte("trebuc.ttf", 12), \
        fonte("trebucbd.ttf", 11)
    f_raiz = fonte("georgia.ttf", 16)
    s = lambda *v: [x * ESC for x in v]

    def caixa(x, y, w, h, texto, tipo="q"):
        """x, y = canto esquerdo e centro vertical."""
        r = (x, y - h / 2, x + w, y + h / 2)
        if tipo == "q":       # pergunta: só o texto, sem caixa
            d.multiline_text(s(x + w / 2, y), t(texto), font=f_q, fill=PRETO, anchor="mm", align="center", spacing=4)
        elif tipo == "raiz":  # ponto de partida, em Georgia
            d.multiline_text(s(x + w / 2, y), t(texto), font=f_raiz, fill=PRETO, anchor="mm", align="center", spacing=4)
        return r

    def folha(x, y, area, nome, detalhe):
        # área responsável: nome e detalhe, sem caixa e sem ícone
        d.text(s(x + 6, y - 9), t(nome), font=f_b, fill=PRETO, anchor="lm")
        d.text(s(x + 6, y + 11), t(detalhe), font=f_s, fill=CINZA_MEDIO, anchor="lm")
        return (x, y)

    def liga(r_pai, alvo, rotulo):
        """Seta em cotovelo da borda direita do pai até a borda esquerda do alvo (x, y)."""
        x0, y0 = r_pai[2], (r_pai[1] + r_pai[3]) / 2
        x1, y1 = alvo
        xm = x0 + 10
        pts = [(x0, y0), (xm, y0), (xm, y1), (x1 - 2, y1)]
        d.line([tuple(s(*p)) for p in pts], fill=BORDA, width=ESC + 1, joint="curve")
        d.polygon([tuple(s(x1, y1)), tuple(s(x1 - 8, y1 - 4)), tuple(s(x1 - 8, y1 + 4))], fill=CINZA_MEDIO)
        cor = CINZA
        d.text(s(xm + 4, y1 - 4), t(rotulo), font=f_lbl, fill=cor, anchor="ld")

    # colunas e linhas (em px do relatório); em cima o fluxo do CD, embaixo o da entrega direta
    xL = W - 202                                  # folhas
    ys = [48, 120, 200, 272, 352, 432, 504]       # folhas do CD
    yd = [604, 676, 756, 828]                     # folhas da entrega direta
    raiz = caixa(4, 494, 114, 84, "Produto ativo\nzerado na loja", "raiz")
    q0 = caixa(146, 494, 118, 64, "Entregue direto\nna loja?")
    q1 = caixa(306, 276, 124, 74, "Tem mercadoria\nem trânsito\npara a loja?")
    q2 = caixa(472, 84, 150, 74, "O pedido tem mais\ndias que o prazo\nCD–loja?")
    q3 = caixa(472, 352, 150, 64, "O CD tem estoque\ndo produto?")
    q4 = caixa(664, 236, 162, 64, "O pedido de reposição\nfoi digitado?")
    q5 = caixa(664, 392, 162, 64, "Outra loja da região\ntem excedente?")
    q6 = caixa(868, 468, 124, 92, "Pedido de compra\nalém do prazo\ndo fornecedor?")
    q7 = caixa(472, 716, 150, 64, "Pedido da loja ao\nfornecedor aberto?")
    q8 = caixa(664, 640, 162, 74, "Aberto há mais dias\nque o prazo do\nfornecedor?")
    q9 = caixa(664, 792, 162, 64, "Outra loja da região\ntem excedente?")

    liga(raiz, (146, 494), "")
    liga(q0, (306, 276), "Não")
    liga(q0, (472, 716), "Sim")
    liga(q1, (472, 84), "Sim")
    liga(q1, (472, 352), "Não")
    liga(q2, (xL, ys[0]), "Sim")
    liga(q2, (xL, ys[1]), "Não")
    liga(q3, (664, 236), "Sim")
    liga(q3, (664, 392), "Não")
    liga(q4, (xL, ys[2]), "Sim")
    liga(q4, (xL, ys[3]), "Não")
    liga(q5, (xL, ys[4]), "Sim")
    liga(q5, (868, 468), "Não")
    liga(q6, (xL, ys[5]), "Sim")
    liga(q6, (xL, ys[6]), "Não")
    liga(q7, (664, 640), "Sim")
    liga(q7, (664, 792), "Não")
    liga(q8, (xL, yd[0]), "Sim")
    liga(q8, (xL, yd[1]), "Não")
    liga(q9, (xL, yd[2]), "Sim")
    liga(q9, (xL, yd[3]), "Não")

    folha(xL, ys[0], "logistica", "Logística", "trânsito demorado")
    folha(xL, ys[1], "supply", "Supply", "pedido tardio")
    folha(xL, ys[2], "logistica", "Logística", "sem despacho")
    folha(xL, ys[3], "supply", "Supply", "sem pedido")
    folha(xL, ys[4], "supply", "Supply", "desbalanceamento")
    folha(xL, ys[5], "fornecedor", "Fornecedor", "entrega atrasada")
    folha(xL, ys[6], "compras", "Compras", "sem pedido ou tardio")
    folha(xL, yd[0], "fornecedor", "Fornecedor", "entrega atrasada")
    folha(xL, yd[1], "compras", "Compras", "pedido tardio")
    folha(xL, yd[2], "supply", "Supply", "desbalanceamento")
    folha(xL, yd[3], "compras", "Compras", "sem pedido")
    # separa os dois fluxos
    d.line([tuple(s(470, 560)), tuple(s(W - 4, 560))], fill="#E3DFDB", width=ESC)
    d.text(s(472, 572), t("Entrega direta na loja (não passa pelo CD)"), font=f_lbl, fill=CINZA_MEDIO, anchor="lt")
    img.save(PASTA / ("fluxograma-en.png" if en else "fluxograma.png"))


def main():   # os ícones das áreas saíram do painel (padrão sem ícones); gerar_icones() fica para referência
    fluxograma()
    fluxograma(en=True)


if __name__ == "__main__":
    main()
