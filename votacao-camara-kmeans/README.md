[English](README.en.md) · **Português**

# Votação na Câmara dos Deputados: os partidos refletem o jeito de votar?

Artigo publicado no **XXII ENMC (2019)**: *Agremiação política por afinidade ideológica: modelagem decisória das sessões deliberativas da Câmara Federal* (Salles, Almeida, Gualhano, Erthal Junior e da Hora, IFFluminense). Este repositório refaz a análise do zero, com um comando, a partir dos votos de 2016.

**Pergunta:** o padrão de votação dos deputados federais corresponde ao partido a que pertencem?

![Cotovelo e silhueta](data/cotovelo_silhueta.png)

## Resposta em uma página

| O que | Resultado |
|---|---|
| Base | 498 deputados, 25 partidos, 195 votações de 2016 (sim = 1, não ou ausente = 0) |
| Número de grupos pelo cotovelo e pela silhueta | 2 (silhueta de 0,22; a melhor entre k = 2 e k = 25) |
| Tamanho dos grupos | G1 com 370 deputados (74,3%) e G2 com 128 (25,7%) |
| Partidos inteiros em um só grupo | 10 dos 25 |
| Deputados no grupo majoritário do seu partido | 93,2% |
| Árvore de decisão (2 grupos) | acerta 99,8% (1 erro), com 11 folhas; votação principal: V85 (PEC 241/2016, novo regime fiscal) |
| Árvore com 25 grupos | acerta 89,8% (51 erros) |

**Leitura:** os votos se dividem em dois blocos, e não em 25 partidos. A pluralidade partidária não aparece como pluralidade de comportamento no plenário.

## Comparação com o artigo

O artigo reporta G1 com 367 e G2 com 131 deputados. Aqui o k-means deu 370 e 128, e os rótulos coincidem com os do artigo em 99,4% dos deputados (3 trocaram de grupo). O artigo usou R e Weka (J48); aqui são scikit-learn (k-means com 25 inicializações, árvore CART por entropia), por isso pequenas diferenças são esperadas. O artigo informa 99,39% de acerto na árvore; esta árvore acerta 99,8% nos dados de treino, mas em validação cruzada de 10 partes cai para 96,4%. A soma de variância com 1 grupo (17.784) é idêntica à do artigo, e com 2 grupos é 14.423.

## Avisos

- Ausência conta como voto "não" (0), como no artigo; isso mistura quem votou contra com quem faltou.
- A árvore é avaliada nos mesmos dados em que foi treinada; o número de validação cruzada é o mais honesto.
- Só o ano de 2016 (o artigo exclui 2015 por causa do impeachment). Não há inferência sobre ideologia: o que se mede é semelhança de voto.
- A planilha original do artigo tem versões ligeiramente diferentes da matriz de votos entre arquivos. Foi usada a da planilha `Resultados`, cujo k = 2 mais se aproxima do artigo.

## Como rodar

```powershell
pip install -r requirements.txt
py src/rodar_tudo.py      # refaz tabelas, figura e data/resultados.json
py -m pytest -q           # confere que todo número deste README vem do json
```

`src/preparar_dados.py` gerou `data/votacoes_2016.csv` a partir da planilha original (os nomes dos deputados foram retirados; ficam só id, partido e votos).

## Estrutura

```
data/        votos, descrições das votações, tabelas e resultados.json
notebooks/   analise.ipynb (passo a passo com gráficos)
src/         analise.py (funções), rodar_tudo.py, preparar_dados.py
tests/       test_readme.py
```

Fonte dos votos: Câmara dos Deputados (dados públicos). Artigo: ENMC 2019.
