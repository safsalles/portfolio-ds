"""Gera a versão em inglês do painel Power BI a partir do PBIP em português.

Copia powerbi/ para powerbi-en/ e traduz os textos do relatório (títulos, rótulos, notas), do modelo (nomes e
descrições das medidas) e os valores de texto dos CSV. A lógica (relações, DAX, colunas) não muda.
Os dicionários abaixo também servem ao tableau/gerar_tableau.py (versão EN do Tableau).

Uso: py powerbi/gerar_pbip.py  e depois  py powerbi/traduzir_en.py   (com o Power BI fechado)
     --publicar grava o caminho genérico da pasta de dados, como no gerar_pbip.py.
Sai com erro se sobrar algum texto da tela sem tradução.
"""
import csv
import json
import re
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
DESTINO = RAIZ / "powerbi-en"
NOME = "vasco-politica"
MODELO, RELATORIO = f"{NOME}.SemanticModel", f"{NOME}.Report"

# ---------- valores de texto dos dados (CSV e literais do relatório) ----------
TEMAS = {"teto de gastos": "spending cap", "prorrogação da DRU": "DRU extension", "dívida dos estados": "state debt",
         "pré-sal": "pre-salt oil", "reforma do ensino médio": "high school reform"}
DADOS = {"Sim": "Yes", "Não": "No"}

# ---------- nomes das medidas ----------
MEDIDAS = {
    "Acerto com 25 grupos": "Accuracy with 25 groups", "Acerto na validação": "Validation accuracy",
    "Acerto no treino": "Training accuracy", "Acerto só com a PEC 241": "Accuracy with PEC 241 alone",
    "Blocos de voto": "Voting blocs", "Cor da proposição": "Bill color", "Cor da votação": "Vote color",
    "Cor do k": "k color", "Deputados": "Deputies", "Deputados do bloco": "Deputies in bloc",
    "Deputados no G1": "Deputies in G1", "Deputados no G2": "Deputies in G2",
    "Diferença abaixo de 10 pontos": "Gap below 10 points",
    "Diferença acima de 50 pontos": "Gap above 50 points", "Diferença média": "Average gap",
    "Importância": "Importance", "Menos de 10% de sim": "Less than 10% yes",
    "No bloco do partido": "In party majority bloc", "PEC 241 sim no G1": "PEC 241 yes in G1",
    "PT no G2": "PT in G2", "Partido mais dividido": "Most split party", "Partidos": "Parties",
    "Partidos inteiros em um bloco": "Parties entirely in one bloc", "Silhueta com 2 blocos": "Silhouette with 2 blocs",
    "Silhueta média": "Average silhouette", "Sim no G1": "Yes in G1", "Soma da variância": "Sum of variance",
    "Top 12 da PEC 241": "Top 12 from PEC 241", "Votações": "Votes", "Votações na faixa": "Votes in band",
}

# ---------- textos inteiros da tela (Power BI e Tableau) ----------
TEXTOS = {
    "Vasco Política": "Vasco Politics", "P   O   L   Í   T   I   C   A": "P   O   L   I   T   I   C   S",
    "Início": "Home", "Blocos": "Blocs", "Partidos": "Parties", "Votações": "Votes", "Árvore": "Tree",
    "Método e limites": "Method and limits",
    "Próximo: Blocos »": "Next: Blocs »", "Próximo: Partidos »": "Next: Parties »",
    "Próximo: Votações »": "Next: Votes »", "Próximo: Árvore »": "Next: Tree »",
    "Próximo: Método e limites »": "Next: Method and limits »", "Voltar ao início »": "Back to home »",
    "Empresa fictícia. Dados públicos da Câmara dos Deputados, votações em plenário de 2016. Análise refeita do artigo do XXII ENMC (2019).":
        "Fictional company. Public data from Brazil's Chamber of Deputies, 2016 floor votes. Analysis redone from the XXII ENMC (2019) paper.",
    # Início
    "Os 25 partidos votam como 25 grupos?": "Do the 25 parties vote as 25 groups?",
    "Não. Os votos de 498 deputados em 195 votações de 2016 formam 2 blocos, separados sobretudo pela PEC 241 (teto de gastos).":
        "No. The votes of 498 deputies in 195 roll calls of 2016 form 2 blocs, split mainly by PEC 241 (spending cap).",
    "Deputados": "Deputies", "Votações em plenário": "Floor votes", "Blocos de voto": "Voting blocs",
    "Silhueta média do k-means por número de grupos (maior é melhor): o pico está em 2 blocos":
        "K-means average silhouette by number of groups (higher is better): the peak is at 2 blocs",
    "Silhueta média do k-means por número de grupos (maior é melhor)":
        "K-means average silhouette by number of groups (higher is better)",
    "O pico está em 2 blocos.": "The peak is at 2 blocs.",
    "Por onde começar": "Where to start",
    "1. Blocos: quantos grupos o voto sustenta  »": "1. Blocs: how many groups the votes support  »",
    "2. Partidos: quem fica em cada bloco  »": "2. Parties: who ends up in each bloc  »",
    "3. Votações: o que separa os blocos  »": "3. Votes: what separates the blocs  »",
    "4. Árvore: as votações-chave  »": "4. Tree: the key votes  »",
    "5. Método e limites  »": "5. Method and limits  »",
    "Em uma linha": "In one line",
    "dos deputados estão no bloco da maioria do seu partido": "of deputies are in their party's majority bloc",
    "do G1 votou sim na PEC 241, contra 3,2% do G2": "of G1 voted yes on PEC 241, against 3.2% of G2",
    "de acerto da árvore de decisão em validação cruzada": "decision tree accuracy in cross-validation",
    # Blocos
    "Quantos blocos de voto existem?": "How many voting blocs are there?",
    "Dois. A silhueta média é máxima com 2 grupos (0,20) e cai para 0,13 com 3; a soma da variância também para de cair rápido depois de 2.":
        "Two. The average silhouette peaks with 2 groups (0.20) and drops to 0.13 with 3; the sum of variance also stops falling fast after 2.",
    "Silhueta com 2 blocos (com 3: 0,13)": "Silhouette with 2 blocs (with 3: 0.13)",
    "Deputados no G1 (75,1%)": "Deputies in G1 (75.1%)", "Deputados no G2 (24,9%)": "Deputies in G2 (24.9%)",
    "Votos sim no G1 (G2: 31,0%)": "Yes votes in G1 (G2: 31.0%)",
    "Cotovelo: soma da variância dentro dos grupos, de 1 a 25 grupos":
        "Elbow: within-group sum of variance, from 1 to 25 groups",
    "Silhueta média por número de grupos": "Average silhouette by number of groups",
    "Como ler": "How to read",
    "Cada deputado é uma linha com 195 votos (sim = 1; não ou ausente = 0). O k-means junta quem vota parecido. No cotovelo, a curva despenca de 1 para 2 grupos e depois desce devagar: grupos extras quase não explicam nada. Na silhueta, perto de 1 é grupo bem separado; o maior valor aparece com 2.":
        "Each deputy is a row with 195 votes (yes = 1; no or absent = 0). K-means groups those who vote alike. In the elbow, the curve plunges from 1 to 2 groups and then falls slowly: extra groups explain almost nothing. In the silhouette, close to 1 means a well-separated group; the highest value comes with 2.",
    "Número de grupos (k)": "Number of groups (k)", "Soma da variância": "Sum of variance",
    "Silhueta média": "Average silhouette",
    # Partidos
    "Os partidos se dividem entre os blocos?": "Do parties split between the blocs?",
    "Pouco. 11 dos 25 partidos ficam inteiros em um bloco. O G2 reúne PT, PCdoB, PSOL, REDE e quase todo o PDT; o G1 reúne o resto.":
        "Not much. 11 of the 25 parties stay entirely in one bloc. G2 gathers PT, PCdoB, PSOL, REDE and almost all of PDT; G1 gathers the rest.",
    "Partidos inteiros em um bloco": "Parties entirely in one bloc",
    "Deputados no bloco da maioria do partido": "Deputies in their party's majority bloc",
    "Deputados do PT no G2": "PT deputies in G2",
    "AVANTE no seu bloco maior (o mais dividido)": "AVANTE in its larger bloc (the most split)",
    "Deputados de cada partido por bloco (G1 em cinza, G2 em vermelho)":
        "Deputies of each party by bloc (G1 in grey, G2 in red)",
    "Deputados de cada partido por bloco": "Deputies of each party by bloc", "Cinza: G1. Vermelho: G2.": "Grey: G1. Red: G2.",
    "Partidos que se dividem entre os blocos": "Parties split between the blocs",
    "Partido": "Party", "Bloco": "Bloc", "No bloco maior": "In larger bloc", "% no bloco maior": "% in larger bloc",
    # Votações
    "Que votações separam os blocos?": "Which votes separate the blocs?",
    "As do ajuste fiscal de 2016: as 12 votações que mais separam os blocos são da PEC 241. Em 76 das 195, porém, os blocos votam parecido.":
        "The 2016 fiscal adjustment ones: the 12 votes that most separate the blocs are all on PEC 241. In 76 of the 195, however, the blocs vote alike.",
    "Das 12 que mais separam são da PEC 241": "Of the 12 that separate most are on PEC 241",
    "Votações com mais de 50 pontos de diferença": "Votes with a gap of more than 50 points",
    "Votações com menos de 10 pontos de diferença": "Votes with a gap of less than 10 points",
    "Votações com menos de 10% de sim": "Votes with less than 10% yes",
    "Proposições que mais separam: diferença média no % de sim entre G1 e G2":
        "Bills that separate most: average gap in % yes between G1 and G2",
    "Proposições que mais separam": "Bills that separate most",
    "Diferença média no % de sim entre G1 e G2.": "Average gap in % yes between G1 and G2.",
    "Votações por diferença entre os blocos (pontos percentuais)": "Votes by gap between the blocs (percentage points)",
    "As 10 votações que mais separam os blocos": "The 10 votes that most separate the blocs",
    "Proposição": "Bill", "Diferença média": "Average gap", "Diferença (pontos)": "Gap (points)",
    "Votação": "Vote", "Descrição": "Description", "Sim no G1": "Yes in G1", "Sim no G2": "Yes in G2",
    # Árvore
    "Quais votações bastam para dizer o bloco de um deputado?": "Which votes are enough to tell a deputy's bloc?",
    "Uma só já acerta 90,8%: quem votou sim na PEC 241 está no G1. A árvore completa usa 9 votações e acerta 94,2% em validação cruzada.":
        "A single one already gets 90.8% right: whoever voted yes on PEC 241 is in G1. The full tree uses 9 votes and gets 94.2% right in cross-validation.",
    "Acerto só com a PEC 241": "Accuracy with PEC 241 alone",
    "Acerto da árvore no treino (2 erros)": "Tree accuracy on training data (2 errors)",
    "Acerto em validação cruzada (10 partes)": "Cross-validation accuracy (10 folds)",
    "Acerto com 25 grupos (54 erros)": "Accuracy with 25 groups (54 errors)",
    "Acerto na validação": "Validation accuracy",
    "Árvore de decisão: cada pergunta é um voto sim ou não": "Decision tree: each question is a yes-or-no vote",
    "Peso de cada votação na árvore": "Weight of each vote in the tree", "Importância": "Importance",
    "Caixas com borda perguntam se o deputado votou sim. Pretas terminam no G2; cinza, no G1. V85 é o 2º turno da PEC 241, V100 o da PEC 4/2015 (DRU), V105 e V107 o PL do pré-sal.":
        "Outlined boxes ask whether the deputy voted yes. Black ones end in G2; grey ones in G1. V85 is the 2nd round of PEC 241, V100 that of PEC 4/2015 (DRU), V105 and V107 the pre-salt oil bill.",
    # Método
    "Como o projeto foi feito e o que ele não permite dizer": "How the project was built and what it does not let us say",
    "Análise refeita do zero a partir do artigo do XXII ENMC (2019); um script refaz tudo e um teste confere cada número do README.":
        "Analysis redone from scratch from the XXII ENMC (2019) paper; a script rebuilds everything and a test checks every number in the README.",
    "Do dado bruto ao painel": "From raw data to dashboard",
    "Coleta": "Collection",
    "Relatório de votações em plenário por deputado, site da Câmara, só 2016 (2015 fica de fora por causa do impeachment).":
        "Report of floor votes by deputy, from the Chamber's website, 2016 only (2015 is left out because of the impeachment).",
    "Matriz de votos": "Vote matrix",
    "498 deputados × 195 votações; sim = 1, não ou ausente = 0; sem nomes, só id e partido.":
        "498 deputies × 195 votes; yes = 1, no or absent = 0; no names, only id and party.",
    "Quantos grupos": "How many groups",
    "K-means de 1 a 25 grupos; cotovelo e silhueta média escolhem k = 2.":
        "K-means from 1 to 25 groups; elbow and average silhouette choose k = 2.",
    "Blocos × partidos": "Blocs × parties",
    "Quantos deputados de cada partido caem em cada bloco.": "How many deputies of each party fall in each bloc.",
    "Árvore de decisão": "Decision tree",
    "Quais votações separam os blocos; acerto medido também em validação cruzada.":
        "Which votes separate the blocs; accuracy also measured with cross-validation.",
    "Conferência": "Check",
    "Um script refaz tabelas e figuras; um teste confere cada número do README.":
        "A script rebuilds tables and figures; a test checks every number in the README.",
    "Limites": "Limits",
    "•  Ausência vale \"não\": a matriz não separa votar contra de faltar.":
        "•  Absence counts as \"no\": the matrix does not tell voting against from being absent.",
    "•  O voto mede semelhança de comportamento, não ideologia. Ler o G2 como oposição ao governo é interpretação, apoiada nos partidos que o formam.":
        "•  Votes measure similar behaviour, not ideology. Reading G2 as the opposition to the government is an interpretation, backed by the parties that form it.",
    "•  Só 2016, uma legislatura.": "•  Only 2016, within a single legislature.",
    "•  A árvore acerta mais no treino do que em validação cruzada; vale o segundo número.":
        "•  The tree scores higher on training data than in cross-validation; the second number is the one that counts.",
    "•  Votos repetidos somados na planilha original foram contados como 1 (sim).":
        "•  Repeated votes summed in the original spreadsheet were counted as 1 (yes).",
    "Como reproduzir": "How to reproduce",
    "Código no GitHub: pasta setor-publico/votacao-camara-kmeans do portfolio-ds. No Power BI, aponte o parâmetro PastaDados para a pasta powerbi/dados. Há uma versão igual deste painel no Tableau.":
        "Code on GitHub: folder setor-publico/votacao-camara-kmeans in portfolio-ds. In Power BI, point the PastaDados parameter to the powerbi-en/dados folder (built by powerbi/traduzir_en.py). There is an identical version of this dashboard in Tableau.",
    "Código no GitHub: pasta setor-publico/votacao-camara-kmeans do portfolio-ds. Há uma versão igual deste painel no Power BI.\nArtigo: Salles, Almeida, Gualhano, Erthal Junior e da Hora, XXII ENMC (2019).":
        "Code on GitHub: folder setor-publico/votacao-camara-kmeans in portfolio-ds. There is an identical version of this dashboard in Power BI.\nPaper: Salles, Almeida, Gualhano, Erthal Junior and da Hora, XXII ENMC (2019).",
    "Artigo: Salles, Almeida, Gualhano, Erthal Junior e da Hora, XXII ENMC (2019).":
        "Paper: Salles, Almeida, Gualhano, Erthal Junior and da Hora, XXII ENMC (2019).",
}
# variantes que o Tableau usa: itens sem "  »" e limites sem o marcador "•  "
for _pt, _en in list(TEXTOS.items()):
    if _pt.endswith("  »") and _pt[0].isdigit():
        TEXTOS[_pt[:-3]] = _en[:-3]
    if _pt.startswith("•  "):
        TEXTOS[_pt[3:]] = _en[3:]

# ---------- descrições das medidas no modelo (///) ----------
DESCRICOES = {
    "Acerto da regra: votou sim na PEC 241 = G1, senão G2.": "Accuracy of the rule: voted yes on PEC 241 = G1, otherwise G2.",
    "Acerto da árvore nos dados em que foi treinada.": "Tree accuracy on the data it was trained on.",
    "Acerto da árvore quando o k-means usa 25 grupos.": "Tree accuracy when k-means uses 25 groups.",
    "Acerto médio em validação cruzada de 10 partes.": "Average accuracy in 10-fold cross-validation.",
    "Deputados com votos em 2016.": "Deputies with votes in 2016.",
    "Deputados do PT no G2, do total do partido.": "PT deputies in G2, out of the party total.",
    "Deputados do partido no bloco.": "Party deputies in the bloc.",
    "Deputados no bloco maior.": "Deputies in the larger bloc.", "Deputados no bloco menor.": "Deputies in the smaller bloc.",
    "Deputados que estão no bloco onde está a maioria do seu partido.": "Deputies in the bloc where most of their party is.",
    "Diferença média entre G1 e G2 no percentual de sim, nas votações da proposição.":
        "Average gap between G1 and G2 in the share of yes votes, across the bill's votes.",
    "Número de grupos com a maior silhueta média.": "Number of groups with the highest average silhouette.",
    "Parcela do AVANTE no seu bloco majoritário (o menor valor entre partidos com 5+ deputados).":
        "AVANTE's share in its majority bloc (the lowest value among parties with 5+ deputies).",
    "Parte da separação feita pela votação na árvore.": "Share of the split made by the vote in the tree.",
    "Partidos com deputados na base.": "Parties with deputies in the data.",
    "Partidos com todos os deputados no mesmo bloco.": "Parties with all deputies in the same bloc.",
    "Percentual médio de votos sim no G1.": "Average share of yes votes in G1.",
    "Quantas das 12 votações que mais separam os blocos são da PEC 241/2016.":
        "How many of the 12 votes that most separate the blocs are on PEC 241/2016.",
    "Silhueta média (de -1 a 1; maior é melhor).": "Average silhouette (from -1 to 1; higher is better).",
    "Silhueta média do k-means com k = 2.": "K-means average silhouette with k = 2.",
    "Sim do G1 no 2º turno da PEC 241.": "G1 yes votes in the 2nd round of PEC 241.",
    "Soma da variância dentro dos grupos.": "Within-group sum of variance.",
    "Vermelho em k = 2.": "Red at k = 2.", "Vermelho na proposição que mais separa.": "Red on the bill that separates most.",
    "Vermelho na votação principal.": "Red on the main vote.",
    "Votações com menos de 10% de sim no total.": "Votes with less than 10% yes overall.",
    "Votações em que o percentual de sim difere mais de 50 pontos entre os blocos.":
        "Votes where the share of yes differs by more than 50 points between the blocs.",
    "Votações em que os blocos votam parecido (menos de 10 pontos).": "Votes where the blocs vote alike (less than 10 points).",
    "Votações nominais em plenário em 2016.": "Roll-call floor votes in 2016.",
    "Votações por faixa de diferença entre os blocos (pontos percentuais).":
        "Votes by band of gap between the blocs (percentage points).",
}
DAX = {" de ": " of ", " de 12": " of 12"}


def tema_en(rotulo):
    """'PEC 241/2016 (teto de gastos)' -> 'PEC 241/2016 (spending cap)'."""
    for pt, en in TEMAS.items():
        rotulo = rotulo.replace(f"({pt})", f"({en})")
    return rotulo


# ---------------------------------------------------------------- tradução do PBIP
def traduz_csv():
    pasta = DESTINO / "dados"
    for nome, col, fn in (("partidos", "dividido", lambda v: DADOS.get(v, v)), ("proposicoes", "rotulo", tema_en)):
        f = pasta / f"{nome}.csv"
        with f.open(encoding="utf-8", newline="") as h:
            leitor = csv.DictReader(h)
            campos, linhas = leitor.fieldnames, list(leitor)
        for l in linhas:
            l[col] = fn(l[col])
        with f.open("w", encoding="utf-8", newline="") as h:
            w = csv.DictWriter(h, fieldnames=campos, lineterminator="\n")
            w.writeheader()
            w.writerows(linhas)


faltas = set()


def troca_json(o, chave=None):
    if isinstance(o, dict):
        return {k: troca_json(v, k) for k, v in o.items()}
    if isinstance(o, list):
        return [troca_json(v, chave) for v in o]
    if not isinstance(o, str):
        return o
    if chave == "Property":
        return MEDIDAS.get(o, o)
    if chave in ("queryRef", "metadata", "Name") and "." in o:
        t, _, m = o.partition(".")
        return f"{t}.{MEDIDAS.get(m, m)}"
    if chave == "nativeQueryRef" and o in MEDIDAS:
        return MEDIDAS[o]
    aspas = len(o) > 2 and o[0] == o[-1] == "'"
    s = o[1:-1] if aspas else o
    for d in (TEXTOS, DADOS):
        if s in d:
            return f"'{d[s]}'" if aspas else d[s]
    if re.search(r"[ãõçáéíóúâêôàÁÉÍÓÚÂÊÔÃÕÇ]", s) and chave not in ("ItemName", "name", "path"):
        faltas.add(s)
    return o


def main():
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    shutil.copytree(AQUI, DESTINO, ignore=shutil.ignore_patterns(".pbi", "cache.abf", "*.py", "arvore-en.png",
                                                                 "__pycache__"))
    traduz_csv()
    shutil.copy(AQUI / "arvore-en.png", DESTINO / "dados" / "arvore.png")
    shutil.copy(AQUI / "arvore-en.png", DESTINO / RELATORIO / "StaticResources" / "RegisteredResources" / "arvore.png")

    for f in (DESTINO / RELATORIO).rglob("*.json"):
        if "StaticResources" in f.parts:
            continue
        dado = json.loads(f.read_text(encoding="utf-8"))
        if f.name == "report.json":   # números no formato dos EUA (ponto decimal), seja qual for o Windows
            dado.setdefault("settings", {})["locale"] = "en-US"
        if f.parent.name == "p1blocosv15cot":   # o Power BI em português escreve "16 Mil" no eixo; aqui sai 16,000
            for item in dado["visual"]["objects"].get("valueAxis", []):
                item["properties"]["labelDisplayUnits"] = {"expr": {"Literal": {"Value": "1D"}}}
        f.write_text(json.dumps(troca_json(dado), ensure_ascii=False, indent=2), encoding="utf-8")

    for f in (DESTINO / MODELO).rglob("*.tmdl"):
        saida = []
        for l in f.read_text(encoding="utf-8").split("\n"):
            m = re.match(r"(\s*///\s)(.*)$", l)
            if m:
                d = m.group(2).rstrip()
                if d not in DESCRICOES:
                    faltas.add("descrição: " + d)
                l = m.group(1) + DESCRICOES.get(d, d)
            else:
                m = re.match(r"(\s*measure\s+)'?([^'=]+?)'?(\s*=.*)$", l)
                if m:
                    l = f"{m.group(1)}'{MEDIDAS.get(m.group(2), m.group(2))}'{m.group(3)}"
                l = re.sub(r"\[([^\]]+)\]", lambda g: "[" + MEDIDAS.get(g.group(1), g.group(1)) + "]", l)
                l = re.sub(r'"([^"\n]+)"', lambda g: '"' + DAX.get(g.group(1), g.group(1)) + '"', l)
            saida.append(l)
        txt = "\n".join(saida).replace("culture: pt-BR", "culture: en-US")
        f.write_text(txt, encoding="utf-8")

    # caminho dos dados: esta máquina, ou o genérico para publicar
    exp = DESTINO / MODELO / "definition" / "expressions.tmdl"
    pasta = r"C:\caminho\para\votacao-camara-kmeans\powerbi-en\dados" if "--publicar" in sys.argv else str(DESTINO / "dados")
    txt = exp.read_text(encoding="utf-8")
    txt = re.sub(r'expression PastaDados = "[^"]*"', lambda _: f'expression PastaDados = "{pasta}\\"', txt, count=1)
    exp.write_text(txt, encoding="utf-8")
    if faltas:
        print("SEM TRADUÇÃO:", *sorted(faltas), sep="\n  ")
        sys.exit(1)
    print("ok:", DESTINO)


if __name__ == "__main__":
    main()
