"""Rendimento habitual do trabalho principal (VD4016) de quem a RAIS não cobre bem: domésticos com
carteira (VD4009 = 03) e setor público (05 com carteira, 07 militar/estatutário), com e sem 44h+.
Lê os zips de data/pnadc/bruto dos mesmos trimestres da série.   Uso: py scripts/extrair_renda_pnadc.py
"""
import csv
import io
import pathlib
import zipfile
from collections import defaultdict

RAIZ = pathlib.Path(__file__).resolve().parent.parent
POSICOES = {"03", "05", "07"}


def main():
    series = sorted((RAIZ / "data" / "processado").glob("horas_por_setor_*.csv"))
    # horas_por_setor_2025T1.csv -> PNADC_012025.zip
    zips = [RAIZ / "data" / "pnadc" / "bruto" / f"PNADC_0{a.stem[-1]}{a.stem[-6:-2]}.zip" for a in series]
    acc = defaultdict(lambda: [0.0, 0.0])      # pessoas com renda, massa de renda
    for z in zips:
        with zipfile.ZipFile(z) as arq, arq.open(arq.namelist()[0]) as bin_:
            for linha in io.TextIOWrapper(bin_, encoding="latin-1"):
                posicao = linha[416:418]                       # VD4009
                if linha[409] != "1" or posicao not in POSICOES:
                    continue
                horas, renda = linha[240:243].strip(), linha[426:434].strip()
                if not horas or not renda:
                    continue
                peso = float(linha[49:64])
                a = acc[posicao, linha[418:420], "44+" if int(horas) >= 44 else "ate43"]
                a[0] += peso
                a[1] += peso * float(renda)
        print("ok", z.name, flush=True)
    with open(RAIZ / "data" / "processado" / "renda_pnadc.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["posicao_vd4009", "setor_vd4010", "horas", "pessoas_media", "renda_media"])
        for chave, (n, massa) in sorted(acc.items()):
            w.writerow([*chave, round(n / len(zips)), round(massa / n, 2)])
    print("gravado renda_pnadc.csv com", len(zips), "trimestres")


if __name__ == "__main__":
    main()
