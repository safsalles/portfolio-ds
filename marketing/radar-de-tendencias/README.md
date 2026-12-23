# Radar de Tendências

*Leia em: [English](README.en.md)*

**O que o Brasil está procurando hoje, e o que disso é novidade de verdade?** O Radar de Tendências junta as buscas em alta no Google e as páginas mais lidas da Wikipédia em português numa medida só, e mostra o resultado num mapa que se atualiza sozinho todo dia. Serve a quem trabalha com conteúdo, marca ou campanha e precisa escolher o assunto do dia com dado, não com palpite.

**[Abrir o painel ao vivo](https://safsalles.github.io/trendzord/)** · **[Ver o código](https://github.com/safsalles/trendzord)**

> O projeto está no ar com o nome **Trendzord** e tem repositório próprio. Esta página só o apresenta: código, dados e testes ficam lá.

![Mapa com os assuntos de 23/12/2026: cada bola é um assunto, o tamanho é a força e a cor é o tema](docs/painel.png)

## O que ele responde

| Pergunta | Onde ver | Como |
| --- | --- | --- |
| Quais são os maiores assuntos do dia? | **Hoje** | Mapa de bolas em 5 temas, que se abrem em subtemas |
| O que está crescendo agora? | **Em alta** | O tamanho vira quantas vezes o assunto passou do normal dele |
| O que durou mais que um dia? | **Semana** | Média por dia dos últimos 7 dias |
| O que dá para postar sobre isso? | **Ideias** | Pauta para design gráfico e análise de dados, com formato e material |
| O que está em alta em vídeo? | **YouTube** | Página à parte, com as visualizações originais |

## Grande não é o mesmo que novo

Em 23/12/2026, o maior assunto foi o Natal, com 254 pontos, 11 vezes o normal dele. O novo arcebispo de São Paulo fez 52 pontos, bem menos, mas isso é 100 vezes o normal. Numa lista comum de "mais buscados", o Natal ficaria bem à frente. A aba **Em alta** inverte a ordem e põe o arcebispo no centro:

![Mapa dos assuntos em alta em 23/12/2026, com o novo arcebispo de São Paulo no centro](docs/em_alta.png)

## Do assunto à pauta

A aba **Ideias** transforma o que passou do normal em sugestão de post: o que fazer, em que formato e onde achar o material. São regras fixas, sem inteligência artificial, e o tipo do assunto (filme, marca, imposto, partida) define o ângulo. Mortes, crimes e doenças não viram pauta quando as regras conseguem reconhecê-los; na lista ao lado, que só mostra o que está em alta, eles aparecem.

![Ideias de post para design gráfico em 23/12/2026, cada uma ligada a um assunto do dia](docs/ideias.png)

## Como a medida funciona

- **100 pontos = o líder de um dia típico.** Equivale a 200.000 buscas no Google ou a 19.338 acessos na Wikipédia. Não há teto, e por isso um dia pode ser comparado com outro.
- **O normal de cada assunto** é a mediana de 60 dias da página na Wikipédia. No Google, sai do crescimento que ele informa.
- **Termos do mesmo assunto viram uma bola só**, para a mesma notícia não aparecer várias vezes.

## Como se atualiza

O GitHub Actions coleta os dados de madrugada, guarda os números originais num arquivo por dia e publica as páginas no GitHub Pages. Não há servidor nem custo mensal.

## Limites

- O Google informa só a faixa mínima de buscas ("mais de 100 mil"), não o número exato.
- Assunto que quase ninguém lê num dia comum é comparado com um piso de 100 acessos, para algo pequeno não parecer explosão. É o caso do arcebispo: 100 vezes é a conta com o piso.
- A base começou em 23/12/2026. Até completar 7 dias, a Semana usa os dias que tem.
- Tema e subtema saem de regras automáticas e erram em alguns casos.
- As regras do YouTube não deixam somar os números dele aos de outras fontes, por isso ele fica numa página separada.

A lista completa está no [README do projeto](https://github.com/safsalles/trendzord#limites).

**Tecnologias:** Python (só a biblioteca padrão), JavaScript, GitHub Actions, GitHub Pages, pytest.
**Fontes:** Google Trends (https://www.google.com/trends), Wikimedia Pageviews, Wikipédia em português, Wikidata e YouTube.
