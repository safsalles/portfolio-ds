"""Gera o cabeçalho do README, no mesmo desenho do perfil: versão larga e versão de celular, com letra maior."""
from pathlib import Path

SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
SERIFA = "Georgia,'Times New Roman',serif"
TEXTOS = {"pt": ("Projetos de dados", ("Perguntas de negócio com resposta", "que você confere")),
          "en": ("Data projects", ("Business questions with answers", "you can check"))}


def faixa(x, h, e):
    """Faixa diagonal branca com o filete vermelho, a partir de x no topo."""
    d = h * 2 / 3
    return "".join(f'<polygon points="{x + a},0 {x + b},0 {x + b - d:.0f},{h} {x + a - d:.0f},{h}" fill="{cor}"/>'
                   for a, b, cor in ((0, 100 * e, "#ffffff"), (126 * e, 150 * e, "#d62828")))


for idioma, (titulo, sub) in TEXTOS.items():
    for sufixo, w, h, x, t1, t2, linhas in (("", 880, 180, 670, 46, 19, (" ".join(sub),)), ("-cel", 480, 200, 478, 42, 21, sub)):
        y = 84 if not sufixo else 74
        texto = "".join(f'<text x="{40 if not sufixo else 28}" y="{y + 54 + 28 * i}" font-family="{SANS}" font-size="{t2}" fill="#c9c6c0">{l}</text>'
                        for i, l in enumerate(linhas))
        x0 = 40 if not sufixo else 28
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img"><title>{titulo}: {" ".join(sub)}</title>
<clipPath id="c"><rect width="{w}" height="{h}" rx="12"/></clipPath><g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="#111111"/>
{faixa(x, h, .4 if sufixo else 1)}<text x="{x0}" y="{y}" font-family="{SERIFA}" font-size="{t1}" fill="#ffffff">{titulo}</text>
<rect x="{x0 + 2}" y="{y + 18}" width="56" height="4" fill="#d62828"/>{texto}</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="#30363d"/></svg>
'''
        (Path(__file__).parent / f"banner{sufixo}-{idioma}.svg").write_text(svg, encoding="utf-8")
