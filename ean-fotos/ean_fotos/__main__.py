"""Linha de comando: python -m ean_fotos COMANDO --config CAMINHO"""
import argparse
import os
import sys
from pathlib import Path

from ean_fotos import etapas
from ean_fotos.base import carregar_config
from ean_fotos.pagina import Paginas
from ean_fotos.relatorio import ler_csv, medir
from ean_fotos.serper import Serper

RAIZ = Path(__file__).resolve().parent.parent
COMANDOS = ("preparar", "buscar", "pontuar", "baixar", "relatar", "rodar", "medir")


def ler_chave() -> str:
    chave = os.environ.get("SERPER_API_KEY", "")
    arquivo = RAIZ / ".env"
    if not chave and arquivo.exists():
        for linha in arquivo.read_text(encoding="utf-8-sig").splitlines():
            nome, _, valor = linha.partition("=")
            if nome.strip() == "SERPER_API_KEY":
                chave = valor.strip().strip("\"'")
    return chave.strip()


def _imprimir_medidas(saida: Path) -> None:
    arquivo = saida / "resultado.csv"
    if not arquivo.exists():
        raise FileNotFoundError(f"{arquivo} não existe. Rode antes o comando rodar.")
    m = medir(ler_csv(arquivo))
    print(f"Produtos avaliados: {m['total']}")
    print(f"Cobertura (alta ou média): {m['com_foto']} ({m['cobertura']:.0%})")
    for confianca, precisao in m["precisao"].items():
        valor = "sem revisão" if precisao is None else f"{precisao:.0%}"
        print(f"Precisão {confianca}: {valor} ({m['revisadas'][confianca]} revisadas)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ean_fotos", description="EAN → foto do produto")
    parser.add_argument("comando", choices=COMANDOS)
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        cfg = carregar_config(args.config)
        saida = RAIZ / "saida" / cfg.nome_base
        if args.comando == "medir":
            _imprimir_medidas(saida)
            return 0
        serper = Serper(ler_chave(), saida / "cache" / "serper", cfg.limite_buscas)
        paginas = Paginas(saida / "cache" / "paginas")
        passos = {
            "preparar": lambda: etapas.preparar(cfg, saida),
            "buscar": lambda: etapas.buscar(cfg, saida, serper, paginas),
            "pontuar": lambda: etapas.pontuar(cfg, saida, serper, paginas),
            "baixar": lambda: etapas.baixar(cfg, saida),
            "relatar": lambda: etapas.relatar(cfg, saida),
        }
        nomes = list(passos) if args.comando == "rodar" else [args.comando]
        parada = None
        for nome in nomes:
            parada = passos[nome]() or parada
        if parada:
            print(f"Parou antes do fim: {parada}", file=sys.stderr)
            return 2
        return 0
    except PermissionError as erro:
        print(f"Sem permissão para gravar {erro.filename}. Feche o arquivo no Excel "
              "e rode de novo.", file=sys.stderr)
    except (OSError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
    except KeyboardInterrupt:
        print("Interrompido. O que já foi buscado continua em cache.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
