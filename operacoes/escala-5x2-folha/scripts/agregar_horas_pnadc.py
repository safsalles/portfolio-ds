"""Agrega os microdados da PNAD Contínua: pessoas ocupadas por setor, posição na
ocupação e faixa de horas habituais no trabalho principal (ponderado pelo peso V1028).

Só biblioteca padrão. Lê o arquivo de largura fixa linha a linha.
Uso: py agregar_horas_pnadc.py <PNADC_AAAATT.txt> <saida.csv>
Posições (base 1) conforme input_PNADC_trimestral.txt do IBGE.
"""
import csv
import sys
from collections import defaultdict

# (nome, inicio base 1, largura)
CAMPOS = {
    "ano": (1, 4),
    "tri": (5, 1),
    "peso": (50, 15),      # V1028
    "horas": (241, 3),     # V4039 horas habituais no trabalho principal
    "ocup": (410, 1),      # VD4002: 1 = ocupada
    "posicao": (417, 2),   # VD4009
    "setor": (419, 2),     # VD4010
}

FAIXAS = [(1, 39, "1-39"), (40, 40, "40"), (41, 43, "41-43"), (44, 44, "44"),
          (45, 48, "45-48"), (49, 999, "49+")]


def faixa(h):
    for lo, hi, nome in FAIXAS:
        if lo <= h <= hi:
            return nome
    return None


def campo(linha, nome):
    ini, larg = CAMPOS[nome]
    return linha[ini - 1: ini - 1 + larg]


def agregar(caminho):
    pessoas = defaultdict(float)
    amostra = defaultdict(int)
    ano_tri = None
    with open(caminho, encoding="latin-1") as f:
        for linha in f:
            if campo(linha, "ocup") != "1":
                continue
            horas = campo(linha, "horas").strip()
            setor = campo(linha, "setor").strip()
            if not setor:
                continue
            # Ocupado sem horas informadas fica numa faixa própria: nada é descartado
            # em silêncio, e o total por setor continua batendo com o IBGE.
            fx = faixa(int(horas)) if horas else None
            fx = fx or "sem_informacao"
            ano_tri = (campo(linha, "ano"), campo(linha, "tri"))
            chave = (setor, campo(linha, "posicao").strip(), fx)
            pessoas[chave] += float(campo(linha, "peso"))
            amostra[chave] += 1
    return ano_tri, pessoas, amostra


def main(entrada, saida):
    ano_tri, pessoas, amostra = agregar(entrada)
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ano", "tri", "setor_vd4010", "posicao_vd4009", "faixa_horas",
                    "pessoas", "n_amostra"])
        for chave in sorted(pessoas):
            w.writerow([*ano_tri, *chave, round(pessoas[chave]), amostra[chave]])
    print(f"{len(pessoas)} linhas em {saida}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
