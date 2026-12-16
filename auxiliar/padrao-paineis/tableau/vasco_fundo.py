"""Fundo das páginas dos painéis Tableau no padrão visual A (auxiliar/padrao-paineis/PADRAO.md).

O Tableau desenha só os dados (gráficos, tabelas, números e filtros); o resto da página (topo escuro com logo e
menu, pergunta, resposta, cartões brancos arredondados, cartão preto da linha de números, rótulos fixos e rodapé)
vem de uma imagem de fundo desenhada aqui.

Uso (num gerador de painel):
    from vasco_fundo import Pagina
    p = Pagina("inicio", marca, menu)         # marca: Marca(...); menu: [(chave, nome)]
    p.titulo("Pergunta?", "Resposta em uma linha.")
    p.cartao(20, 150, 690, 500, "Título do gráfico", "subtítulo")
    p.faixa_kpi(20, 150, 1380, 240, ["rótulo 1", "rótulo 2"])   # números vêm do Tableau
    p.salvar(pasta)
"""
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, S = 1400, 800, 2  # tamanho do painel no Tableau e fator de nitidez
PRETO, VERMELHO = "#111111", "#D62828"
FUNDO, LINHA, CINZA_TXT, CINZA_MED, CINZA_CLARO = "#E3DFDB", "#E3DFDB", "#4A4745", "#8A8683", "#C9C5C1"
FONTES = {"r": "C:/Windows/Fonts/trebuc.ttf", "b": "C:/Windows/Fonts/trebucbd.ttf",
          "g": "C:/Windows/Fonts/georgia.ttf", "gb": "C:/Windows/Fonts/georgiab.ttf"}
RAIO = 20
TOPO = 72


@dataclass
class Marca:
    nome: str            # "Vasco Scout"
    logo: Path           # PNG quadrado
    rodape: str          # texto do rodapé
    sub: str = ""        # linha pequena embaixo do nome (ex.: "M O D A")
    x_menu: int = 520    # onde começa o menu no topo
    tam_menu: float = 13     # letra do menu
    tam_rodape: float = 10.5


def fonte(tam, peso="r"):
    return ImageFont.truetype(FONTES[peso], int(tam * S))


def z(*v):
    return [int(round(x * S)) for x in v]


def menu_caixas(menu, x0):
    """Retângulo (x0, y0, x1, y1) de cada item do menu no topo, na ordem de menu."""
    larg = (W - 20 - x0) / len(menu)
    return [(x0 + larg * i, 0, x0 + larg * (i + 1), TOPO) for i in range(len(menu))]


class Pagina:
    def __init__(self, chave, marca: Marca, menu, proximo=None):
        """menu: [(chave, nome no menu)]; proximo: texto do canto inferior direito (None = automático)."""
        self.chave, self.marca, self.menu = chave, marca, menu
        self.img = Image.new("RGB", (W * S, H * S), FUNDO)
        self.d = ImageDraw.Draw(self.img)
        self._topo()
        chaves = [c for c, _ in menu]
        i = chaves.index(chave)
        if proximo is None:
            proximo = "Voltar ao início »" if i == len(menu) - 1 else f"Próximo: {menu[i + 1][1]} »"
        self.texto(24, 776, marca.rodape, marca.tam_rodape, "r", CINZA_TXT, "lm")
        self.texto(1380, 776, proximo, 13, "r", PRETO, "rm")

    # ---------- desenho básico
    def texto(self, x, y, txt, tam=13, peso="r", cor=PRETO, ancora="la"):
        self.d.text(z(x, y), txt, font=fonte(tam, peso), fill=cor, anchor=ancora)

    def largura(self, txt, tam=13, peso="r"):
        return self.d.textlength(txt, font=fonte(tam, peso)) / S

    def texto_quebrado(self, x, y, txt, largura, tam=13, peso="r", cor=PRETO, entre=1.45, centro=False):
        """Quebra em linhas que cabem na largura; \n começa parágrafo novo. Devolve o y depois do texto.
        centro=True: x é o meio da caixa e cada linha sai centralizada."""
        f = fonte(tam, peso)
        ancora = "ma" if centro else "la"
        for par in txt.split("\n"):
            linha = ""
            for palavra in par.split(" "):
                teste = (linha + " " + palavra).strip()
                if self.d.textlength(teste, font=f) / S > largura and linha:
                    self.texto(x, y, linha, tam, peso, cor, ancora)
                    y += tam * entre
                    linha = palavra
                else:
                    linha = teste
            self.texto(x, y, linha, tam, peso, cor, ancora)
            y += tam * entre + (tam * 0.6 if par else 0)
        return y

    def linha(self, x0, y, x1, cor=LINHA):
        self.d.line(z(x0, y, x1, y), fill=cor, width=S)

    # ---------- partes do padrão
    def _topo(self):
        m = self.marca
        self.d.rectangle(z(0, 0, W, TOPO), fill=PRETO)
        logo = Image.open(m.logo).convert("RGBA").resize((52 * S, 52 * S))
        self.img.paste(logo, z(22, 10)[0:2], logo)
        if m.sub:
            self.texto(86, 9, m.nome, 24, "g", "white")
            self.texto(88, 44, m.sub, 11, "r", "#BBBBBB")
        else:
            self.texto(86, 36, m.nome, 22, "g", "white", "lm")
        for (c, nome), (x0, _, x1, _) in zip(self.menu, menu_caixas(self.menu, m.x_menu)):
            cx = (x0 + x1) / 2
            ativo = c == self.chave
            self.texto(cx, 36, nome, m.tam_menu, "b" if ativo else "r", "white" if ativo else CINZA_CLARO, "mm")
            if ativo:
                meio = min(60, (x1 - x0) / 2 - 6)
                self.d.rectangle(z(cx - meio, 68, cx + meio, 72), fill=VERMELHO)

    def titulo(self, titulo, subtitulo="", largura=1350):
        """largura: do subtítulo (menor quando há um filtro à direita do título)."""
        self.texto(24, 86, titulo, 22, "g")
        if subtitulo:
            self.texto_quebrado(24, 122, subtitulo, largura, 13.5, "r", CINZA_TXT, 1.3)

    def botao(self, x0, y0, x1, y1, rotulo):
        """Botão preto desenhado (o clique vem de um botão transparente do Tableau por cima)."""
        self.d.rounded_rectangle(z(x0, y0, x1, y1), radius=6 * S, fill=PRETO)
        self.texto((x0 + x1) / 2, (y0 + y1) / 2, rotulo, 12.5, "b", "white", "mm")

    def cartao(self, x0, y0, x1, y1, titulo=None, sub=None, cor="white"):
        """Cartão arredondado sem borda nem sombra; título em Georgia, subtítulo em cinza."""
        self.d.rounded_rectangle(z(x0, y0, x1, y1), radius=RAIO * S, fill=cor)
        if titulo:
            self.texto(x0 + 20, y0 + 14, titulo, 15, "g", PRETO if cor == "white" else "white")
        if sub:
            self.texto(x0 + 20, y0 + 38, sub, 11.5, "r", CINZA_TXT if cor == "white" else CINZA_CLARO)

    def faixa_kpi(self, x0, y0, x1, y1, rotulos):
        """Cartão preto da linha de números: só os rótulos (os números vêm das planilhas do Tableau).
        Devolve a caixa (x0, y0, x1, y1) do número de cada item, para posicionar as planilhas."""
        self.d.rounded_rectangle(z(x0, y0, x1, y1), radius=RAIO * S, fill=PRETO)
        n = len(rotulos)
        caixas = []
        for i, rot in enumerate(rotulos):
            a = x0 + (x1 - x0) * i / n
            b = x0 + (x1 - x0) * (i + 1) / n
            self.texto((a + b) / 2, y0 + (y1 - y0) * 0.78, rot, 12, "r", CINZA_CLARO, "mm")
            caixas.append((a + 8, y0 + 10, b - 8, y0 + (y1 - y0) * 0.64))
        return caixas

    def salvar(self, pasta: Path):
        pasta.mkdir(parents=True, exist_ok=True)
        self.img.save(pasta / f"{self.chave}.png")
        return pasta / f"{self.chave}.png"
