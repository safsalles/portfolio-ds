"""Gera as figuras do README em português e inglês. Para rodar: python exemplos/gerar_figuras.py"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ.parent / "auxiliar"))
import estilo_graficos as eg  # noqa: E402

from memga.problema import normalize  # noqa: E402

INGLES = {
    "Planejamento": "Planning", "Logística": "Logistics", "Qualidade": "Quality", "Custos": "Costs",
    "Pessoas": "People", "Faltas": "Few absences",
    "sql": "SQL", "estatistica": "Statistics", "visualizacao": "Visualization", "programacao": "Programming",
    "comunicacao": "Communication", "lideranca": "Leadership", "negociacao": "Negotiation",
    "organizacao": "Organization",
}
PORTUGUES = {
    "Faltas": "Poucas faltas", "sql": "SQL", "estatistica": "Estatística", "visualizacao": "Visualização",
    "programacao": "Programação", "comunicacao": "Comunicação", "lideranca": "Liderança",
    "negociacao": "Negociação", "organizacao": "Organização",
}


def exemplo(pasta):
    spec = importlib.util.spec_from_file_location(pasta.replace("-", "_"), AQUI / pasta / "exemplo.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def comparar(problema, tradicional, mem, titulo, sub, nomes, arquivo):
    """Média de cada conjunto por critério, do que o MEM mais ganha ao que ele mais cede."""
    normal = normalize(problema.values, problema.direction)
    antes, depois = normal[tradicional].mean(axis=0), normal[mem].mean(axis=0)
    ordem = np.argsort(antes - depois, kind="stable")
    for en in (False, True):
        criterios = [(INGLES if en else PORTUGUES).get(problema.criteria[i], problema.criteria[i]) for i in ordem]
        destino = RAIZ / "images" / f"{arquivo}{'-en' if en else ''}.png"
        eg.pares(titulo[en], sub[en], criterios, antes[ordem], depois[ordem], nomes[en][0], nomes[en][1], destino,
                 maximo=1.02, casas=2, en=en, esquerda=0.18)


def main():
    pequeno = exemplo("recrutamento-pequeno").load_problem()
    indice = {str(nome): i for i, nome in enumerate(pequeno.alternatives)}
    comparar(
        pequeno, [indice["A1"], indice["A2"]], [indice["A1"], indice["A3"]],
        ("A dupla do MEM não deixa nenhum critério perto de zero", "The MEM pair leaves no criterion near zero"),
        ("Média da dupla em cada critério, de 0 (pior dos 8 candidatos) a 1 (melhor)",
         "Pair average on each criterion, from 0 (worst of the 8 candidates) to 1 (best)"),
        (("os dois de maior média: A1 e A2", "escolha do MEM: A1 e A3"),
         ("the two highest averages: A1 and A2", "the MEM choice: A1 and A3")),
        "duplas",
    )
    modulo = exemplo("recrutamento-grande")
    grande = modulo.load_problem()
    equipes, _ = modulo.build_teams(grande, modulo.DEFAULT_SEED)
    comparar(
        grande, equipes["Escolha tradicional"], equipes["Regra minimo"],
        ("A equipe do MEM troca técnica por comunicação e organização",
         "The MEM team trades technical skill for communication and organization"),
        ("Média da equipe de 4 em cada critério, de 0 (pior dos 300 candidatos) a 1 (melhor)",
         "Average of the 4-person team on each criterion, from 0 (worst of the 300 candidates) to 1 (best)"),
        (("escolha tradicional", "MEM, regra minimo"), ("traditional choice", "MEM, minimo rule")),
        "equipes",
    )


if __name__ == "__main__":
    main()
    print("figuras ok")
