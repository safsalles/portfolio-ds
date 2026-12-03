"""Gera os gráficos do README (SVG) a partir de resultados/testes.csv.

Os números são a conferência visual publicada no README. Rodar de dentro de fotos-por-codigo-de-barras/:
python scripts/gerar_figuras.py
"""
import csv
from functools import partial
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parent.parent
AMOSTRA = 60  # produtos sorteados em cada teste
LARGURA = 860
ROTULO = 200  # coluna dos nomes das bases
BARRA = 600
# rótulo, cor, cor do número dentro da barra
DESTINOS = [("Foto certa", "#0a7d0a", "#ffffff"),
            ("Dúvida", "#fab219", "#0b0b0b"),
            ("Foto errada", "#c23030", "#ffffff"),
            ("Sem foto aceita", "#e1e0d9", "#0b0b0b")]
NIVEIS = [("alta", "Confiança alta", "#1c5cab"), ("media", "Confiança média", "#86b6ef")]
INGLES = {
    "Supermercado": "Supermarket",
    "Supermercado sem Cosmos": "Supermarket without Cosmos",
    "Cosméticos": "Cosmetics",
    "Remédios sem receita": "Over-the-counter drugs",
    "Todos os medicamentos": "All medicines",
    "Foto certa": "Right photo",
    "Dúvida": "Unsure",
    "Foto errada": "Wrong photo",
    "Sem foto aceita": "No accepted photo",
    "Confiança alta": "High confidence",
    "Confiança média": "Medium confidence",
    "O que aconteceu com cada produto": "What happened to each product",
    "{n} produtos sorteados por teste; fotos aceitas são as de confiança alta ou média":
        "{n} products sampled per test; accepted photos are high or medium confidence",
    "Quanto dá para confiar em cada nível": "How far to trust each level",
    "Fotos certas entre as aceitas; dúvidas não contam como certas":
        "Right photos among accepted ones; unsure ones do not count as right",
    "{parte:.0%} ({certas} de {total})": "{parte:.0%} ({certas} of {total})",
    "sem fotos": "no photos",
}


def _t(texto: str, idioma: str) -> str:
    # nome de base fora da tabela aparece como veio do arquivo
    return INGLES.get(texto, texto) if idioma == "en" else texto


def ler(caminho: Path) -> dict:
    """{base: {confianca: (certa, duvida, errada)}}, na ordem do arquivo."""
    dados: dict = {}
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        for linha in csv.DictReader(f, delimiter=";"):
            dados.setdefault(linha["base"], {})[linha["confianca"]] = tuple(
                int(linha[c]) for c in ("certa", "duvida", "errada"))
    return dados


def destino(base: dict) -> list[int]:
    """Certas, dúvidas, erradas e sem foto aceita, somando a amostra inteira."""
    soma = [sum(valores) for valores in zip(*base.values())]
    return [*soma, AMOSTRA - sum(soma)]


def _texto(x, y, conteudo, tamanho=13, cor="#0b0b0b", extra=""):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{tamanho}" fill="{cor}"{extra}>'
            f"{escape(str(conteudo))}</text>")


def _retangulo(x, y, largura, altura, cor, classe="legenda"):
    return (f'<rect class="{classe}" x="{x:g}" y="{y:g}" width="{largura:g}" '
            f'height="{altura:g}" rx="2" fill="{cor}"/>')


def _svg(altura, titulo, subtitulo, legenda, corpo):
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" height="{altura}" '
              f'viewBox="0 0 {LARGURA} {altura}" role="img" '
              f'font-family="Segoe UI, Arial, sans-serif">',
              f"<title>{escape(titulo)}</title>",
              f'<rect width="{LARGURA}" height="{altura}" rx="6" fill="#fcfcfb"/>',
              _texto(20, 28, titulo, 17, extra=' font-weight="600"'),
              _texto(20, 48, subtitulo, 12, "#52514e")]
    x = 20
    for nome, cor in legenda:
        partes += [_retangulo(x, 62, 12, 12, cor), _texto(x + 18, 72, nome, 12)]
        x += 40 + 7 * len(nome)
    return "\n".join([*partes, *corpo, "</svg>", ""])


def svg_destino(dados: dict, idioma: str = "pt") -> str:
    corpo, y = [], 92
    for nome, base in dados.items():
        corpo.append(_texto(20, y + 17, _t(nome, idioma)))
        x = ROTULO
        for valor, (_, cor, cor_numero) in zip(destino(base), DESTINOS):
            if not valor:
                continue
            largura = BARRA * valor / AMOSTRA
            # 2 px de respiro entre os segmentos
            corpo.append(_retangulo(x, y, largura - 2, 24, cor, "barra"))
            if largura >= 18:
                corpo.append(_texto(x + (largura - 2) / 2, y + 17, valor, 12, cor_numero,
                                    ' text-anchor="middle"'))
            x += largura
        y += 34
    subtitulo = _t("{n} produtos sorteados por teste; fotos aceitas são as de confiança "
                   "alta ou média", idioma).format(n=AMOSTRA)
    return _svg(y + 8, _t("O que aconteceu com cada produto", idioma), subtitulo,
                [(_t(nome, idioma), cor) for nome, cor, _ in DESTINOS], corpo)


def svg_acerto(dados: dict, idioma: str = "pt") -> str:
    corpo, y = [], 92
    maximo = BARRA - 140  # sobra espaço para o número depois da barra
    for nome, base in dados.items():
        corpo.append(_texto(20, y + 22, _t(nome, idioma)))
        for chave, _, cor in NIVEIS:
            certas, total = base[chave][0], sum(base[chave])
            parte = certas / total if total else 0
            corpo.append(_retangulo(ROTULO, y, max(maximo * parte, 1), 16, cor, "barra"))
            rotulo = (_t("{parte:.0%} ({certas} de {total})", idioma).format(
                parte=parte, certas=certas, total=total) if total else _t("sem fotos", idioma))
            corpo.append(_texto(ROTULO + maximo * parte + 8, y + 13, rotulo, 12))
            y += 18
        y += 14
    return _svg(y + 4, _t("Quanto dá para confiar em cada nível", idioma),
                _t("Fotos certas entre as aceitas; dúvidas não contam como certas", idioma),
                [(_t(nome, idioma), cor) for _, nome, cor in NIVEIS], corpo)


FIGURAS = {"destino.svg": svg_destino, "acerto.svg": svg_acerto,
           "destino.en.svg": partial(svg_destino, idioma="en"),
           "acerto.en.svg": partial(svg_acerto, idioma="en")}


def main() -> None:
    dados = ler(RAIZ / "resultados" / "testes.csv")
    (RAIZ / "docs").mkdir(exist_ok=True)
    for nome, gerar in FIGURAS.items():
        (RAIZ / "docs" / nome).write_text(gerar(dados), encoding="utf-8", newline="\n")
        print(f"docs/{nome}")


if __name__ == "__main__":
    main()
