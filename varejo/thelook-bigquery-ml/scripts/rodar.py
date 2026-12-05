"""Roda os arquivos sql/NN_*.sql no BigQuery, na ordem.

Uso:
    python scripts/rodar.py            # roda tudo
    python scripts/rodar.py 01 03      # roda só os passos 01 e 03
O projeto vem da variável BQ_PROJECT.
"""
import os
import sys
from pathlib import Path

from google.cloud import bigquery

RAIZ = Path(__file__).resolve().parent.parent


def projeto() -> str:
    p = os.environ.get("BQ_PROJECT")
    if not p:
        sys.exit("Defina BQ_PROJECT com o ID do seu projeto do Google Cloud.")
    return p


def rodar(passos: list[str]) -> None:
    proj = projeto()
    client = bigquery.Client(project=proj)
    arquivos = sorted((RAIZ / "sql").glob("*.sql"))
    if passos:
        arquivos = [a for a in arquivos if a.name[:2] in passos]
    for a in arquivos:
        sql = a.read_text(encoding="utf-8").replace("${PROJECT}", proj)
        job = client.query(sql)
        job.result()
        gb = (job.total_bytes_billed or 0) / 1e9
        print(f"{a.name}: ok ({gb:.2f} GB faturados)")


if __name__ == "__main__":
    rodar(sys.argv[1:])
