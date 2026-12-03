"""Filtra a exportação completa do Open Food Facts enquanto baixa, sem gravá-la inteira.

Alternativa a obter.py para quando a API de busca está fora do ar. Trafega cerca de
1,5 GB e grava só código, nome, tamanho e marca dos produtos brasileiros.
"""
import csv
import gzip
import importlib.util
import io
from pathlib import Path

import requests

URL = "https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz"
PREFIXOS = ("789", "790")  # códigos emitidos no Brasil

_spec = importlib.util.spec_from_file_location(
    "obter_api", Path(__file__).with_name("obter.py"))
_comum = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_comum)


def filtrar(linhas):
    """Produtos do Brasil, com código brasileiro, nome e marca."""
    csv.field_size_limit(10_000_000)
    # o arquivo é separado por tabulação e não usa aspas para agrupar campos
    for p in csv.DictReader(linhas, delimiter="\t", quoting=csv.QUOTE_NONE):
        codigo = _comum._limpo(p.get("code"))
        nome = _comum._limpo(p.get("product_name"))
        marca = _comum._limpo(p.get("brands")).split(",")[0].strip()
        paises = (p.get("countries_tags") or "").split(",")
        if "en:brazil" in paises and codigo.startswith(PREFIXOS) and nome and marca:
            yield {"EAN": codigo, "NOME": nome,
                   "TAMANHO": _comum._limpo(p.get("quantity")), "MARCA": marca}


def main() -> None:
    produtos = []
    with requests.get(URL, stream=True, timeout=120,
                      headers={"User-Agent": "ean-fotos/0.1"}) as resposta:
        resposta.raise_for_status()
        texto = io.TextIOWrapper(gzip.GzipFile(fileobj=resposta.raw),
                                 encoding="utf-8", errors="replace", newline="")
        for produto in filtrar(texto):
            produtos.append(produto)
            if len(produtos) % 1000 == 0:
                print(f"{len(produtos)} produtos...", flush=True)
    _comum.gravar(produtos, _comum.DESTINO)


if __name__ == "__main__":
    main()
