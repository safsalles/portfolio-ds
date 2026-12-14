"""Refaz a análise inteira, dos dados processados até os painéis e o README.

Sem argumento, parte de data/processado (agregados já gerados) e refaz: horas de contrato por setor, custo, dados e
arquivos do Tableau e do Power BI, bloco de resultados do README e testes.
Com --baixar, antes disso baixa e agrega as fontes públicas (PNAD Contínua, RAIS 2025, CAGED, SIDRA e OWID):
leva horas e precisa de uns 10 GB livres de passagem (cada arquivo é apagado depois de agregado).

Uso (na pasta do projeto): py src/rodar_tudo.py [--baixar]
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TRIMESTRES = ["012025", "022025", "032025", "042025", "012026", "022026", "032026"]
MESES_CAGED = ["202509", "202510", "202511", "202512", "202601", "202602", "202603", "202604", "202605", "202606",
               "202607", "202608"]

BAIXAR = [
    ["scripts/rodar_trimestres.py", *TRIMESTRES],
    ["scripts/rodar_rais.py", "2025"],
    ["scripts/rodar_caged.py", *MESES_CAGED],
    ["scripts/baixar_horas_paises.py"],
    *[["scripts/baixar_sidra_ref.py", f"{t[2:]}{t[:2]}"] for t in TRIMESTRES],
    ["scripts/cruzar_cnae_setor.py"],
    ["scripts/extrair_renda_pnadc.py"],
]
CALCULAR = [
    ["scripts/calcular_clt_44h.py"],
    ["scripts/calcular_custo.py"],
    ["tableau/gerar_tableau.py"],
    ["powerbi/gerar_pbip.py"],
    ["scripts/atualizar_readme.py"],
]


def rodar(passo):
    print(">>", " ".join(passo), flush=True)
    subprocess.run([sys.executable, *passo], cwd=RAIZ, check=True)


def main():
    passos = (BAIXAR if "--baixar" in sys.argv else []) + CALCULAR
    for passo in passos:
        rodar(passo)
    subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=RAIZ, check=True)


if __name__ == "__main__":
    main()
