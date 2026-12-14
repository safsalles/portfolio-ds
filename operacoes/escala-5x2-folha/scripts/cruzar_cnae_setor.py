"""Liga cada divisão CNAE (2 primeiros dígitos do V4013) ao grupamento VD4010, lendo os próprios
microdados da PNAD Contínua: conta, nos zips de data/pnadc/bruto, as pessoas ocupadas da amostra
em cada par (divisão, setor). As divisões 46 e 47 da CNAE 2.0 (atacado e varejo, usadas pela
RAIS/CAGED) não existem na CNAE-Domiciliar e entram à mão no comércio, com n_amostra 0. Gera config/setores_cnae.csv.   Uso: py scripts/cruzar_cnae_setor.py
"""
import csv
import io
import pathlib
import zipfile
from collections import Counter

RAIZ = pathlib.Path(__file__).resolve().parent.parent
# seção G da CNAE 2.0 = divisões 45 a 47
SO_NA_CNAE_2 = {("46", "04"): 0, ("47", "04"): 0}


def main():
    pares = Counter()
    zips = sorted((RAIZ / "data" / "pnadc" / "bruto").glob("PNADC_*.zip"))
    for z in zips:
        with zipfile.ZipFile(z) as arq, arq.open(arq.namelist()[0]) as bin_:
            for linha in io.TextIOWrapper(bin_, encoding="latin-1"):
                if linha[409] != "1":          # VD4002: ocupada
                    continue
                divisao, setor = linha[157:159], linha[418:420]   # V4013[:2], VD4010
                if setor.strip():
                    pares[divisao, setor] += 1
        print("ok", z.name, flush=True)
    saida = RAIZ / "config" / "setores_cnae.csv"
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cnae_divisao", "setor_vd4010", "n_amostra"])
        for (divisao, setor), n in sorted({**SO_NA_CNAE_2, **pares}.items()):
            w.writerow([divisao, setor, n])
    print("gravado", saida, len(pares), "pares observados em", len(zips), "trimestres")


if __name__ == "__main__":
    main()
