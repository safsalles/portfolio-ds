"""RAIS (vínculos), ano-base AAAA: para cada arquivo regional do FTP do Ministério do
Trabalho, baixa o .7z, extrai (tar do Windows lê 7z), agrega e apaga o extraído (vários GB).

Agrega por: divisão CNAE 2.0 (2 primeiros dígitos da classe), natureza jurídica (1º dígito),
tipo de vínculo, vínculo ativo em 31/12, estabelecimento no Simples, isenção do art. 8 da EC 141 e horas contratuais semanais (Qtd Hora Contr).
Vínculos marcados como abandonados ficam de fora, como no total oficial da RAIS.
Soma: nº de vínculos, remuneração média nominal e remuneração de dezembro nominal.
Gera data/processado/rais_AAAA.csv e rais_perfil_AAAA.csv (só CLT privado ativo com horas informadas, uma
dimensão por vez: sexo, raça, escolaridade, tamanho do estabelecimento, UF e faixa de salário mínimo; soma também
as horas de contrato).   Uso: py rodar_rais.py 2025
"""
import csv
import pathlib
import re
import subprocess
import sys
import urllib.request
from collections import defaultdict

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src.custo import vinculo_valido  # noqa: E402
FTP = "ftp://ftp.mtps.gov.br/pdet/microdados/RAIS/{ano}/{nome}"
REGIOES = ["CENTRO_OESTE", "MG_ES_RJ", "NI", "NORDESTE", "NORTE", "SP", "SUL"]
COL = {
    "cnae": "CNAE 2.0 Classe - Código",
    "natureza": "Natureza Jurídica - Código",
    "tipo": "Tipo Vínculo - Código",
    "ativo": "Ind Vínculo Ativo 31/12 - Código",
    "horas": "Qtd Hora Contr",
    "rem_media": "Vl Rem Média Nom",
    "rem_dez": "Vl Rem Dezembro Nom",
    "escolaridade": "Escolaridade Após 2005 - Código",
    "simples": "Ind Estabelecimento Participante SIMPLES - Código",
    "abandonado": "Ind Vínculo Abandonado - Código",
    "sexo": "Sexo - Código",
    "raca": "Raça Cor - Código",
    "tamanho": "Tamanho Estabelecimento - Código",
    "municipio": "Município - Código",
    "municipio_trab": "Município Trab - Código",
    "rem_sm": "Vl Rem Média (SM)",
}


def numero(txt):
    try:
        return float(txt)
    except ValueError:
        return 0.0


SUPERIOR = {"9", "10", "11"}  # superior completo, mestrado, doutorado


def limite_isencao():
    texto = (RAIZ / "config" / "premissas.yaml").read_text(encoding="utf-8")
    p = {k: float(v) for k, v in re.findall(r"^(\w+): ([\d.]+)", texto, re.M)}
    return p["teto_rgps"] * p["multiplo_teto_isencao"]


FAIXAS_SM = ((1.5, "ate1.5"), (2, "1.5-2"), (3, "2-3"), (5, "3-5"), (10, "5-10"))


def faixa_sm(txt):
    """Remuneração média em salários mínimos -> faixa; zero ou vazio -> "0"."""
    v = numero(txt)
    if v <= 0:
        return "0"
    return next((nome for teto, nome in FAIXAS_SM if v <= teto), "10+")


def agregar(arquivo, acc, perfil, limite):
    with open(arquivo, encoding="latin-1", newline="") as f:
        leitor = csv.reader(f)
        cab = next(leitor)
        ix = {k: cab.index(v) for k, v in COL.items()}
        for linha in leitor:
            if linha[ix["abandonado"]].strip() == "1":
                continue
            cnae = linha[ix["cnae"]].strip().zfill(5)
            chave = (cnae[:2], linha[ix["natureza"]].strip()[:1], linha[ix["tipo"]].strip(),
                     linha[ix["ativo"]].strip(), linha[ix["horas"]].strip(),
                     linha[ix["simples"]].strip())
            media = numero(linha[ix["rem_media"]])
            isento = linha[ix["escolaridade"]].strip() in SUPERIOR and media >= limite
            a = acc[chave + ("1" if isento else "0",)]
            a[0] += 1
            a[1] += media
            a[3] += media > 0
            a[2] += numero(linha[ix["rem_dez"]])
            if not vinculo_valido({"ativo_3112": chave[3], "tipo_vinculo": chave[2], "natureza_1dig": chave[1],
                                   "horas_contratuais": chave[4]}):
                continue
            municipio = linha[ix["municipio_trab"]].strip()
            if not municipio or municipio.startswith("99"):
                municipio = linha[ix["municipio"]].strip()
            grupo = "44+" if int(chave[4]) >= 44 else "ate43"
            for dim, valor in (("sexo", linha[ix["sexo"]]), ("raca", linha[ix["raca"]]),
                               ("escolaridade", linha[ix["escolaridade"]]), ("tamanho", linha[ix["tamanho"]]),
                               ("uf", municipio[:2]), ("faixa_sm", faixa_sm(linha[ix["rem_sm"]]))):
                b = perfil[(dim, valor.strip(), chave[0], grupo, chave[5], "1" if isento else "0")]
                b[0] += 1
                b[1] += media
                b[2] += media > 0
                b[3] += int(chave[4])


def main(ano):
    pasta = RAIZ / "data" / "rais_caged" / "rais"
    pasta.mkdir(parents=True, exist_ok=True)
    acc = defaultdict(lambda: [0, 0.0, 0.0, 0])
    perfil = defaultdict(lambda: [0, 0.0, 0, 0])
    for reg in REGIOES:
        nome = f"RAIS_VINC_PUB_{reg}.7z"
        z = pasta / f"{ano}_{nome}"
        if not z.exists():
            print("baixando", nome, flush=True)
            urllib.request.urlretrieve(FTP.format(ano=ano, nome=nome), z)
        dest = pasta / f"extraido_{ano}_{reg}"
        dest.mkdir(exist_ok=True)
        subprocess.run(["tar", "-xf", str(z), "-C", str(dest)], check=True)
        for arq in dest.iterdir():
            print("agregando", arq.name, flush=True)
            agregar(arq, acc, perfil, limite_isencao())
            arq.unlink()
        dest.rmdir()
    saida = RAIZ / "data" / "processado" / f"rais_{ano}.csv"
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ano", "cnae_divisao", "natureza_1dig", "tipo_vinculo", "ativo_3112",
                    "horas_contratuais", "simples", "isento", "vinculos", "soma_rem_media_nom", "soma_rem_dez_nom",
                    "vinculos_com_rem"])
        for chave in sorted(acc):
            v = acc[chave]
            w.writerow([ano, *chave, v[0], round(v[1], 2), round(v[2], 2), v[3]])
    print("gravado", saida, "linhas:", len(acc))
    saida = RAIZ / "data" / "processado" / f"rais_perfil_{ano}.csv"
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["dimensao", "valor", "cnae_divisao", "horas", "simples", "isento", "vinculos",
                    "soma_rem_media_nom", "vinculos_com_rem", "soma_horas"])
        for chave in sorted(perfil):
            v = perfil[chave]
            w.writerow([*chave, v[0], round(v[1], 2), v[2], v[3]])
    print("gravado", saida, "linhas:", len(perfil))


if __name__ == "__main__":
    main(sys.argv[1])
