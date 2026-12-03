# Identidade visual dos painéis

*Leia em: [English](README.en.md)*

Sistema de marca das **empresas fictícias** usadas nos painéis deste portfólio. Toda empresa se chama **Vasco** mais o ramo (Vasco Mercados, Vasco Logística…) e usa o mesmo logo: só muda o símbolo do centro.

![Banner da Vasco Mercados](saida/mercados/banner-1920.png)

> **Empresa fictícia.** A marca é uma homenagem às cores e à faixa diagonal do Vasco da Gama, sem ligação com o clube: não usa escudo, cruz nem o nome do clube. Os dados de cada painel vêm de bases públicas, citadas no próprio projeto.

## O logo

| Padrão | Vasco Mercados | Vasco Logística |
| :---: | :---: | :---: |
| <img src="saida/padrao/logo-512.png" width="160"> | <img src="saida/mercados/logo-512.png" width="160"> | <img src="saida/logistica/logo-512.png" width="160"> |
| base de toda empresa | carrinho | caminhão (exemplo) |

**Construção** (quadrado de lado 100):

- Fundo preto `#111111`.
- Faixa branca do canto superior direito ao inferior esquerdo, a **60° com a horizontal** (o mesmo ângulo da faixa da camisa do Vasco, medido em 60,5°), com **largura horizontal 44**.
- Símbolo vermelho `#D62828` no centro, encaixado automaticamente numa área de 60 × 60, com contorno preto de 3 que o separa da faixa.
- Contorno branco de 5 por dentro e fio preto de 2 por fora: em fundo escuro o contorno branco destaca o quadrado; em fundo claro o fio preto mantém a forma.

**Nome:** "VASCO" em Segoe UI Bold e, embaixo, o ramo em maiúsculas, menor, cinza claro e espaçado.

## Cores

| Uso | Cor |
| --- | --- |
| Preto (banner, série principal) | `#111111` |
| Branco (faixa, cartões) | `#FFFFFF` |
| Vermelho (único destaque: símbolo, fio, página atual, o que a frase do gráfico diz) | `#D62828` |
| Fundo da página | `#F2F2F2` |
| Borda dos cartões | `#E0E0E0` |
| Cinza claro (contexto, "sem evidência") | `#BDBDBD` |
| Cinza (categorias secundárias) | `#6C757D` |
| Texto secundário | `#495057` |

Nos gráficos, o vermelho marca **uma** coisa e o resto fica em preto e cinza. A combinação passou no teste de daltonismo (separação mínima entre o vermelho e o preto: ΔE 28,7; o mínimo aceitável é 8). O cinza claro tem pouco contraste com o fundo, então sempre vem com rótulo de valor.

## No Power BI

- **Banner** (`banner-1920.png`, 1920 × 108): faixa preta com logo, nome e fio vermelho; a parte da direita fica livre para o navegador de páginas.
- **Tema** (`Vasco<Ramo>.json`): cores, fundo da página, cartões brancos com borda arredondada, títulos e tabelas com cabeçalho preto.
- Toda página mostra o aviso "Empresa fictícia" e a origem dos dados.

Exemplo em uso: [pricing-olist](../../varejo/pricing-olist/).

## Pode e não pode

- **Pode:** trocar o ramo e o símbolo; usar o logo em fundo claro ou escuro; usar o banner no topo de painéis e documentos do portfólio.
- **Não pode:** escudo, cruz de malta ou o nome do clube; outra cor de destaque além do vermelho; esticar ou girar o logo; mudar o ângulo da faixa; usar a marca sem o aviso de empresa fictícia.

## Como criar um ramo novo

1. Desenhe o símbolo em `marca/simbolos.py` com linhas e círculos num quadrado 0–100 (ele é centralizado e redimensionado sozinho).
2. Na pasta `marca-vasco`, rode:

```
pip install -r requirements.txt
py gerar_marca.py --ramo Logística --simbolo caminhao
py -m pytest tests -q
```

Os arquivos saem em `saida/<ramo>/`: `logo.svg`, `logo-512.png`, `banner-1920.png` e `Vasco<Ramo>.json`. Para o logo padrão: `py gerar_marca.py --padrao --pasta saida/padrao`.

## Estrutura

```
marca/          cores, símbolos e desenho (logo, banner, tema do Power BI)
gerar_marca.py  gera os arquivos de um ramo
tests/          ângulo da faixa, contornos, símbolo centralizado, banner, tema
saida/          arquivos gerados (padrão, mercados, logística)
```
