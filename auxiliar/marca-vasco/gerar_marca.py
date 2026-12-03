"""Gera os arquivos da marca Vasco.

Uso (na pasta marca-vasco):
    py gerar_marca.py --ramo Mercados --simbolo carrinho     -> saida/mercados/ (logo, banner e tema)
    py gerar_marca.py --padrao --pasta saida/padrao          -> só o logo padrão
"""
import argparse
import json
import unicodedata
from pathlib import Path

from marca.desenho import banner_png, logo_png, logo_svg, tema_powerbi

AQUI = Path(__file__).resolve().parent


def salvar_logo(simbolo: str | None, pasta: Path) -> list[Path]:
    """Grava logo.svg e logo-512.png em `pasta`. simbolo=None grava o logo padrão."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    svg = pasta / "logo.svg"
    svg.write_text(logo_svg(simbolo), encoding="utf-8")
    png = pasta / "logo-512.png"
    logo_png(simbolo, 512).save(png)
    return [svg, png]


def pasta_do_ramo(ramo: str) -> str:
    """'Logística' -> 'logistica'."""
    sem_acento = unicodedata.normalize("NFKD", ramo).encode("ascii", "ignore").decode()
    return sem_acento.lower().replace(" ", "-")


def gerar(ramo: str, simbolo: str, pasta: Path) -> list[Path]:
    """Grava em pasta/<ramo>/: logo.svg, logo-512.png, banner-1920.png e Vasco<Ramo>.json."""
    destino = Path(pasta) / pasta_do_ramo(ramo)
    arquivos = salvar_logo(simbolo, destino)
    banner = destino / "banner-1920.png"
    banner_png(ramo, simbolo).save(banner)
    tema = destino / f"Vasco{ramo.replace(' ', '')}.json"
    tema.write_text(json.dumps(tema_powerbi(ramo), ensure_ascii=False, indent=2), encoding="utf-8")
    return arquivos + [banner, tema]


def main():
    ap = argparse.ArgumentParser(description="Gera os arquivos da marca Vasco.")
    ap.add_argument("--ramo", help="ramo da empresa, por exemplo Mercados")
    ap.add_argument("--simbolo", help="símbolo do ramo, por exemplo carrinho")
    ap.add_argument("--padrao", action="store_true", help="só o logo padrão, sem símbolo")
    ap.add_argument("--pasta", type=Path, default=AQUI / "saida")
    args = ap.parse_args()
    if args.padrao:
        arquivos = salvar_logo(None, args.pasta)
    elif args.ramo and args.simbolo:
        arquivos = gerar(args.ramo, args.simbolo, args.pasta)
    else:
        ap.error("use --ramo e --simbolo, ou --padrao")
    for p in arquivos:
        print(p)


if __name__ == "__main__":
    main()
