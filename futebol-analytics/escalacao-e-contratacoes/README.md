# Escalação e contratações ideais

*Leia em: [English](README.en.md)*

**Pergunta:** os melhores jogadores, somados um a um, formam o melhor time?

**Resposta:** não. No 4-4-2, o time de jogadores que se completam tira nota 0,96 de 1, contra 0,80 do time com os mais fortes de cada posição, e os dois só têm 3 jogadores em comum.

[Como o time é montado](escalacao/README.md) · [Quem o seu clube deveria contratar](contratacoes/README.md) · [Como rodar](#como-rodar)

![O 4-4-2 que mais se completa no Brasileirão de 2017](escalacao/images/time-442.png)

**Ferramentas:** Python, com o [memga](../../metodo-formacao-grupos/README.md), pacote do Método de Escolha Múltipla · **Dados:** Campeonato Brasileiro de 2017, do WhoScored

| Projeto | O que faz | Como rodar |
| --- | --- | --- |
| [Escalação (MEM-GA)](escalacao/README.md) | Monta o time de 10 jogadores de linha que mais se completa numa formação, como 4-4-2, com um algoritmo genético | `python -m escalacao` |
| [Contratações (GA-MEM)](contratacoes/README.md) | Parte do time atual de um clube e lista as contratações que mais melhoram a complementação dele | `python -m contratacoes` |

A [análise completa](escalacao/analise.ipynb) mostra os times de cada formação e por que o time mais complementar não é o dos 10 jogadores mais fortes.

## Instalação

Na pasta `escalacao-e-contratacoes`:

```bash
pip install -r requirements.txt
```

Isso instala o `memga` da pasta vizinha, em modo editável, junto com NumPy, Matplotlib e pytest.

## Como rodar

Os dois programas rodam a partir da pasta `escalacao-e-contratacoes` e perguntam o que falta: a formação, no caso da escalação, e o clube e a posição, no caso das contratações. Para pular as perguntas:

```bash
python -m escalacao --formation 4-4-2 --seed 2017
python -m contratacoes --club VAS --position ata --options 3
```

As opções de cada um aparecem com `--help`. `python gerar_figuras.py` refaz os gráficos destas páginas. Para rodar os testes:

```bash
python -m pytest
```

## Organização

```text
escalacao-e-contratacoes/
├── comum/                  leitura dos dados, nota do time, goleiros, campo no terminal
├── escalacao/              MEM-GA: montar o time
├── contratacoes/           GA-MEM: sugerir contratações
├── dados/
│   └── brasileirao-2017/   estatísticas do WhoScored e o formato dos arquivos
└── tests/
```

Um projeto novo entra como uma pasta ao lado de `escalacao/` e `contratacoes/`, usando o que estiver em `comum/`, e ganha uma linha na tabela acima. Uma base de dados nova entra em `dados/<fonte>/`, com os mesmos arquivos e um `FONTE.md` dizendo de onde veio, e os programas a usam com `--data dados/<fonte>`.

## Dados

As estatísticas dos jogadores foram coletadas manualmente do [WhoScored](https://www.whoscored.com/) em 2017, com autorização do site para uso na pesquisa. O [FONTE.md](dados/brasileirao-2017/FONTE.md) descreve os arquivos e as colunas.

## Fonte

Os projetos partem da minha dissertação *MEM-GA: Método de Escolha Múltipla com Algoritmo Genético aplicado à formação de equipes de futebol* (Sérgio Augusto Faria Salles, Instituto Federal Fluminense, 2018). O MEM foi proposto na tese de Henrique Rego Monteiro da Hora (Universidade Federal Fluminense, 2013).

O método aplicado ao futebol está descrito no artigo: Salles, S. A. F., da Hora, H. R. M., Erthal Júnior, M., Velasco, A. S. e Croce, P. R. (2022). Multiple Choice Method with Genetic Algorithm for the Formation of Soccer Teams. *Pesquisa Operacional*, 42, e243537. <https://doi.org/10.1590/0101-7438.2022.042.00243537>
