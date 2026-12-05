# Padrão visual dos painéis

Vale para Power BI e Tableau. Objetivo: painel com cara de trabalho feito à mão, não de modelo pronto.

## Fontes

- Títulos: `Georgia`.
- Todo o resto (números, rótulos, eixos, legendas): `Trebuchet MS`.
- Nenhuma outra fonte. Ambas existem no Power BI Desktop e na lista do Tableau Public.

## Paleta

Vermelho Vasco como base, preto e cinzas com um leve calor. Vermelho só no que importa. Nos painéis, esta paleta prevalece sobre os neutros frios de `marca-vasco/marca/cores.py` (cinzas e fundo mais quentes); o logo continua o da marca.

| nome | hex |
|---|---|
| vermelho | #D62828 |
| vermelho-claro-1 | #E5605F |
| vermelho-claro-2 | #F2A5A2 |
| vermelho-escuro | #9E1C1C |
| preto | #111111 |
| cinza-escuro | #4A4745 |
| cinza-medio | #8A8683 |
| cinza-claro | #C9C5C1 |
| fundo da página / linha | #E3DFDB |
| fundo claro | #F5F2EF |
| branco | #FFFFFF |

## Regras de layout

- No máximo um bloco de destaque por página. Bloco de destaque é o único número ou gráfico em vermelho ou ampliado da página; uma escala de vermelho (claro a escuro) dentro de um gráfico conta como um só destaque.
- **Estrutura (escolhida pelo Sérgio em 2026-12-05, rodada 3 de amostras, "A"):** topo escuro (faixa #111111 com logo, nome em Georgia e menu claro, sublinhado vermelho na página atual); fundo da página #E3DFDB; cada seção num **cartão branco de canto arredondado (raio 20 px), sem borda visível e sem sombra**, com 24 px entre cartões. Reprovados antes: página toda lisa ("folha de papel"), blocos de canto reto ("feio") e página branca com régua.
- A linha de números grandes fica num **cartão preto** único (números em branco, rótulo #C9C5C1); o número de destaque, se houver, em vermelho.
- Dentro de um bloco, partes separadas por espaço ou uma linha fina (cor `fundo da página / linha`).
- Sem cartão dentro de cartão e sem sombra.
- Sem ícone em todo número e sem etiqueta colorida em todo percentual.
- Sem curva suavizada em dado discreto (mensal etc.): use linha reta entre pontos ou barras.
- Cor neutra por padrão; vermelho marca só o destaque da página.

## O que é permitido

- Barras e linhas simples em cinza, com um elemento em vermelho.
- Número grande solto com rótulo pequeno ao lado.
- Linha fina horizontal para separar partes dentro de um bloco.
- Cartões brancos lisos de canto arredondado (sem borda visível nem sombra) sobre o fundo #E3DFDB; um cartão preto para a linha de números.
- Tons de vermelho para uma escala de intensidade (claro a escuro).
- Títulos em Georgia, com texto curto e direto.
- Rótulos de dados diretamente nos gráficos, no lugar de legenda.

## O que é proibido

- Qualquer fonte além de Georgia e Trebuchet MS.
- Cartões com borda arredondada e sombra.
- Cartão dentro de cartão.
- Ícone ao lado de todo número.
- Etiqueta colorida em todo percentual.
- Curva suavizada em dado discreto.
- Mais de um bloco de destaque na mesma página.
- Cores fora da paleta (azul, roxo, verde padrão do programa).
- Gradientes e fundos coloridos em blocos de texto.
