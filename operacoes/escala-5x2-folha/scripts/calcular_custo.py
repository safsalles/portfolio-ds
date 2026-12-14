"""Gera data/processado/custo_por_setor.csv (privado + domésticos, horas de contrato
da RAIS: resultado principal), custo_por_setor_pnad.csv (horas habituais da PNAD: piso) e
custo_setor_publico.csv.   Uso: py scripts/calcular_custo.py"""
import csv
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from src import custo  # noqa: E402
from src.clt_44h import arquivos_pnadc  # noqa: E402


def gravar(nome, linhas):
    with open(RAIZ / "data" / "processado" / nome, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)


def mostrar(titulo, todas, h):
    linhas = [l for l in todas if l["jornada_h"] == h]
    print(f"\n== {titulo} — {h}h")
    for l in linhas:
        print(f"{l['setor']} {l['setor_nome'][:28]:28} 44h+ {l['com_44h_ou_mais'] / 1e6:5.2f} mi  "
              f"contratar {l['extra_contratar'] / 1e9:5.2f} bi ({l['pct_contratar']:.1%})  "
              f"HE {l['extra_hora_extra'] / 1e9:5.2f} bi ({l['pct_hora_extra']:.1%})")
    folha = sum(l["folha_atual"] for l in linhas)
    for e in ("contratar", "hora_extra"):
        x = sum(l[f"extra_{e}"] for l in linhas)
        print(f"total {e}: R$ {x / 1e9:.2f} bi/mês ({x / folha:.2%} da folha)")


def main():
    p = custo.ler_premissas(RAIZ / "config" / "premissas.yaml")
    dados = RAIZ / "data" / "processado"
    arqs = arquivos_pnadc(RAIZ)
    renda = custo.ler_csv(dados / "renda_pnadc.csv")
    rais = custo.ler_csv(dados / "rais_2025.csv")
    tabela = custo.ler_csv(RAIZ / "config" / "setores_cnae.csv")
    sal = custo.salarios(rais, tabela, p)

    qtd = custo.pessoas(arqs)
    dom = custo.salarios_pnadc(renda, "03", custo.multiplicador(p, "domestico"))
    domesticos = custo.calcular({k: v for k, v in custo.pessoas(arqs, "03").items() if k == custo.DOMESTICOS}, dom, p)
    principal = custo.calcular(custo.pelo_contrato(qtd, rais, tabela), sal, p) + domesticos
    piso = custo.calcular(qtd, sal, p) + domesticos
    teto = custo.calcular(custo.pelos_vinculos(rais, tabela), sal, p) + domesticos
    gravar("custo_por_setor.csv", principal)
    gravar("custo_por_setor_vinculos.csv", teto)
    gravar("custo_por_setor_pnad.csv", piso)
    for titulo, linhas in (("Principal: horas de contrato (RAIS)", principal), ("Piso: horas habituais (PNAD)", piso),
                           ("Teto: vínculos da RAIS", teto)):
        for h in (int(p[f]) for f in custo.FASES):
            mostrar(titulo, linhas, h)

    publico = []
    for posicao, nome in (("05", "Público com carteira"), ("07", "Militar e estatutário")):
        linhas = custo.calcular(custo.pessoas(arqs, posicao),
                                custo.salarios_pnadc(renda, posicao, custo.provisoes(p)), p)
        publico += [{"posicao": posicao, "posicao_nome": nome, **l} for l in linhas]
    gravar("custo_setor_publico.csv", publico)
    for h in (int(p[f]) for f in custo.FASES):
        mostrar("Setor público (cenário à parte, só salário)", publico, h)


if __name__ == "__main__":
    main()
