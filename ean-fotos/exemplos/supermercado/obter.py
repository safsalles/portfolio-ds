"""Baixa uma amostra de produtos (só EAN e texto, sem fotos) do Open Food Facts."""
import csv
import time
from pathlib import Path

import requests

URL = "https://world.openfoodfacts.org/api/v2/search"
DESTINO = Path(__file__).resolve().parents[2] / "dados" / "supermercado.csv"
POR_PAGINA = 100
PAUSA = 7  # a API limita as buscas a cerca de 10 por minuto
COLUNAS = ["EAN", "NOME", "TAMANHO", "MARCA"]


def _limpo(valor) -> str:
    return " ".join(str(valor or "").split())


def coletar(maximo: int, sessao=None, esperar=time.sleep, url=URL) -> list[dict]:
    sessao = sessao or requests.Session()
    linhas, pagina = [], 1
    while len(linhas) < maximo:
        if pagina > 1:
            esperar(PAUSA)
        resposta = sessao.get(
            url, timeout=60, headers={"User-Agent": "ean-fotos/0.1"},
            params={"countries_tags_en": "brazil", "page": pagina,
                    "fields": "code,product_name,brands,quantity",
                    "page_size": POR_PAGINA})
        if resposta.status_code != 200:
            raise OSError(f"{url} respondeu HTTP {resposta.status_code}")
        produtos = resposta.json().get("products") or []
        if not produtos:
            break
        for p in produtos:
            if _limpo(p.get("code")) and _limpo(p.get("product_name")):
                linhas.append({
                    "EAN": _limpo(p["code"]),
                    "NOME": _limpo(p["product_name"]),
                    "TAMANHO": _limpo(p.get("quantity")),
                    "MARCA": _limpo(p.get("brands")).split(",")[0].strip()})
        pagina += 1
    return linhas[:maximo]


def gravar(linhas: list[dict], destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.DictWriter(f, COLUNAS, delimiter=";")
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"{len(linhas)} produtos em {destino}")


def main() -> None:
    gravar(coletar(500), DESTINO)


if __name__ == "__main__":
    main()
