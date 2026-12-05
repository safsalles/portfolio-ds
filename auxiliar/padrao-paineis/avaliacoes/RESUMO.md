# Resumo das avaliações "antes" (2026-12-05)

Avaliação independente: cada avaliador viu só os prints do painel e a `RUBRICA.md`. Notas na escala normalizada de 20. Detalhe e evidência em `<painel>/2026-12-05-antes.md`.

| Painel | Páginas | Nota | Faixa | Piores regras (nota 0) |
|---|---|---|---|---|
| gestao-estoque-varejo (PT) | 9 | 4 | Refazer | R1 fontes, R2 cartões, R3 aninhado, R4 ícones, R6 curva, R7 números, R8 hierarquia |
| gestao-estoque-varejo-en | 9 | 4 | Refazer | R1, R2, R3, R4, R5 paleta, R6, R8 |
| pricing-olist | 6 | 7 | Refazer | R1, R2, R6, R8 |
| vasco-moda (Tableau) | 5 | 7 | Refazer | R1, R2, R3, R7, R8 |
| eficiencia-dea | 7 | 9 | Refazer | R1, R2, R3 (R6 não se aplica, fora do total) |

## Depois da correção (2026-12-05)

Mesma regra: avaliador novo, só os prints de `depois/` e a `RUBRICA.md`. Detalhe em `<painel>/2026-12-05-depois.md`.

| Painel | Antes | Depois | Faixa | O que ainda pesa |
|---|---|---|---|---|
| gestao-estoque-varejo (PT) | 4 | 14 | Ajustar | R7 = 0: títulos são perguntas, sem a conclusão em número; Fornecedores sem destaque; tabelas com a última linha cortada |
| gestao-estoque-varejo-en | 4 | 15 | Ajustar | R7/R8 = 1: mesma falta de conclusão; tabelas densas; mapa Bing com rótulos em português |

R1 (fontes), R2 (cartões), R3 (aninhado), R4 (ícones) e R6 (curva) passaram de 0 para 2 no EN. O próximo salto pede reescrever os títulos como conclusões ("Fornecedor responde por 30% dos zerados"), o que estava fora do escopo desta rodada.

## O que se repete nos cinco
- **R1 fontes = 0 em todos.** Todos usam sans-serif padrão (parece Segoe UI). Esperado: o padrão Georgia + Trebuchet MS ainda não foi aplicado.
- **R2 cartões = 0 em todos.** Grade de cartões brancos com borda em quase toda página. É o ponto que mais denuncia "cara de IA" e o que você já tinha apontado.
- **R3 aninhado = 0 em quatro de cinco.** KPI com tarja ou ícone dentro de cartão, tabela dentro de cartão, botões pretos/vermelhos cheios.
- **R5 paleta = 1 em quase todos.** Fundo cinza neutro (~#F2F2F2) em vez do bege #F5F2EF, cinzas azulados fora da paleta, vermelho em vários elementos por página, faixa preta de cabeçalho pesada.
- **R6 curva suavizada = 0 nos três painéis Power BI com linha** (pricing-olist, estoque PT e EN). O vasco-moda tira 2 (linhas retas).
- **R8 hierarquia fraca**: vários números e barras em vermelho disputando atenção, em vez de um destaque por página.
- **Ponto forte comum: R10 coerência = 2 em todos** e títulos em forma de pergunta com subtítulo-conclusão nos painéis de pricing, DEA e moda.

## Ressalvas
- Uma única passada de um avaliador por painel. A divergência entre rodadas não foi medida.
- Prints com 1532x862 px; fonte e cor foram julgadas a olho, com a tolerância prevista na rubrica.
- As prévias do Tableau (vasco-moda) são anteriores à última modificação do `.twb`; podem estar desatualizadas.
- O eficiencia-dea foi fotografado numa cópia temporária com o caminho dos CSVs ajustado (o original não foi aberto nem alterado).
- Comparação de notas: o eficiencia-dea foi normalizado por 18 (R6 fora do total); os outros, por 20.
