"""Baixa os cosméticos do Brasil (só EAN e texto, sem fotos) do Open Beauty Facts."""
import importlib.util
from pathlib import Path

URL = "https://world.openbeautyfacts.org/api/v2/search"
DESTINO = Path(__file__).resolve().parents[2] / "dados" / "cosmeticos.csv"

# a API é a mesma do Open Food Facts: reaproveita a coleta do outro exemplo
_spec = importlib.util.spec_from_file_location(
    "obter_openfacts", Path(__file__).resolve().parents[1] / "supermercado" / "obter.py")
_comum = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_comum)


def coletar(maximo: int, sessao=None, **opcoes) -> list[dict]:
    return _comum.coletar(maximo, sessao, url=URL, **opcoes)


def main() -> None:
    _comum.gravar(coletar(1000), DESTINO)


if __name__ == "__main__":
    main()
