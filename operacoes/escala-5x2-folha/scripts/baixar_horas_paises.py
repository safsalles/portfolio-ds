"""Horas anuais por trabalhador, por país (Our World in Data, a partir da Penn World Table).
Grava data/paises/horas_anuais.csv.   Uso: py scripts/baixar_horas_paises.py"""
import pathlib
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
URL = ("https://ourworldindata.org/grapher/annual-working-hours-per-worker.csv"
       "?v=1&csvType=full&useColumnShortNames=true")


def main():
    pasta = RAIZ / "data" / "paises"
    pasta.mkdir(parents=True, exist_ok=True)
    pedido = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        (pasta / "horas_anuais.csv").write_bytes(r.read())


if __name__ == "__main__":
    main()
