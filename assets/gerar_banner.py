"""Gera o cabeçalho do README, no mesmo desenho do perfil."""
from pathlib import Path

SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
SERIFA = "Georgia,'Times New Roman',serif"
for idioma, sub in (("pt", "Perguntas de negócio com resposta que você confere"),
                    ("en", "Business questions with answers you can check")):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 180" width="880" height="180" role="img"><title>portfolio-ds: {sub}</title>
<clipPath id="c"><rect width="880" height="180" rx="12"/></clipPath><g clip-path="url(#c)"><rect width="880" height="180" fill="#111111"/>
<polygon points="670,0 770,0 650,180 550,180" fill="#ffffff"/><polygon points="796,0 820,0 700,180 676,180" fill="#d62828"/>
<text x="40" y="84" font-family="{SERIFA}" font-size="44" fill="#ffffff">portfolio-ds</text>
<rect x="42" y="102" width="56" height="4" fill="#d62828"/>
<text x="42" y="138" font-family="{SANS}" font-size="18" fill="#c9c6c0">{sub}</text></g></svg>
'''
    (Path(__file__).parent / f"banner-{idioma}.svg").write_text(svg, encoding="utf-8")
