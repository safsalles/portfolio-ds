"""Novo CAGED (movimentações): para cada mês, baixa CAGEDMOV, extrai (tar do Windows lê 7z),
agrega e apaga o extraído.

Agrega por: competência, divisão CNAE 2.0 (2 primeiros dígitos da subclasse), categoria do
trabalhador, saldo (+1 admissão, -1 desligamento), horas contratuais (inteiras) e unidade do
salário. Soma: nº de movimentações e salário. Gera data/processado/caged_AAAAMM-AAAAMM.csv.
Uso: py rodar_caged.py 202509 202510 ...
"""
import csv
import pathlib
import subprocess
import sys
import urllib.request
from collections import defaultdict

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FTP = "ftp://ftp.mtps.gov.br/pdet/microdados/NOVO%20CAGED/{ano}/{mes}/CAGEDMOV{mes}.7z"


def numero(txt):
    try:
        return float(txt.replace(",", "."))
    except ValueError:
        return 0.0


def agregar(arquivo, acc):
    with open(arquivo, encoding="utf-8", newline="") as f:
        leitor = csv.reader(f, delimiter=";")
        cab = next(leitor)
        ix = {n: cab.index(n) for n in ("competênciamov", "subclasse", "saldomovimentação", "categoria",
                                         "horascontratuais", "salário", "unidadesaláriocódigo")}
        for l in leitor:
            horas = str(int(round(numero(l[ix["horascontratuais"]]))))
            chave = (l[ix["competênciamov"]], l[ix["subclasse"]].zfill(7)[:2], l[ix["categoria"]],
                     l[ix["saldomovimentação"]], horas, l[ix["unidadesaláriocódigo"]])
            a = acc[chave]
            a[0] += 1
            a[1] += numero(l[ix["salário"]])


def main(meses):
    pasta = RAIZ / "data" / "rais_caged" / "caged"
    pasta.mkdir(parents=True, exist_ok=True)
    acc = defaultdict(lambda: [0, 0.0])
    for mes in meses:
        z = pasta / f"CAGEDMOV{mes}.7z"
        if not z.exists():
            print("baixando", z.name, flush=True)
            urllib.request.urlretrieve(FTP.format(ano=mes[:4], mes=mes), z)
        dest = pasta / f"extraido_{mes}"
        dest.mkdir(exist_ok=True)
        subprocess.run(["tar", "-xf", str(z), "-C", str(dest)], check=True)
        for arq in dest.iterdir():
            print("agregando", arq.name, flush=True)
            agregar(arq, acc)
            arq.unlink()
        dest.rmdir()
    saida = RAIZ / "data" / "processado" / f"caged_{meses[0]}-{meses[-1]}.csv"
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["competencia", "cnae_divisao", "categoria", "saldo", "horas_contratuais",
                    "unidade_salario", "movimentacoes", "soma_salario"])
        for chave in sorted(acc):
            w.writerow([*chave, acc[chave][0], round(acc[chave][1], 2)])
    print("gravado", saida, "linhas:", len(acc))


if __name__ == "__main__":
    main(sys.argv[1:])
