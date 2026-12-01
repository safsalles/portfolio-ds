# Power Query e Power BI: roteiro

Arquivos desta pasta: uma consulta em M por arquivo (`00` a `10`) e `medidas.dax`. Foram executados no Power BI
Desktop e os totais bateram com o Python (passo 4). Ao montar de novo em outro computador, a conferência dos
totais continua obrigatória.

## 1. Preparar
1. Rode o Python uma vez, para gerar `data\classificacao_produtos.csv` e `data\elasticidades.csv`.
2. Os 9 CSVs da Olist devem estar em `data\raw\`.
3. No Power BI Desktop: **Página Inicial > Transformar dados** (abre o Power Query).

## 2. Criar as consultas, nesta ordem
Para cada arquivo: **Nova Fonte > Consulta em Branco > Editor Avançado**, apague o conteúdo, cole o conteúdo
do arquivo e renomeie a consulta com o nome do arquivo (sem número e sem `.m`).

| Ordem | Consulta | Habilitar carga? |
| --- | --- | --- |
| 00 | `PastaDados` (ajuste o caminho para o seu computador) | não |
| 01 a 05 | `raw_orders`, `raw_items`, `raw_products`, `raw_categorias`, `raw_customers` | não |
| 06 | `dim_regiao` | não |
| 07 | `fato_itens` | **sim** |
| 08 | `dim_mes` | **sim** |
| 09 | `classificacao` | **sim** |
| 10 | `elasticidades` | **sim** |

Desmarcar "Habilitar carga" (botão direito na consulta) deixa o modelo só com as 4 tabelas finais.
Depois, **Fechar e Aplicar**.

## 3. Modelo
Relacionamentos, todos de muitos para um, direção única:
- `fato_itens[mes]` para `dim_mes[mes]`
- `fato_itens[categoria]` para `elasticidades[categoria]`

`classificacao` **fica sem relacionamento**: cada produto aparece até 4 vezes (um recorte por linha), e ligar por
`product_id` multiplicaria os valores. Ela é usada com um segmentador na coluna `recorte`.
Em `dim_mes`, ordene a coluna `mes` por `indice`. Crie as medidas de `medidas.dax`.

## 4. Conferir os totais (obrigatório)
Estes são os números que o Python produz. Se algo diferir, o erro está na consulta, não nos dados.

| O que conferir | Esperado |
| --- | --- |
| Linhas de `fato_itens` | 111.752 |
| Pedidos (medida `Pedidos`) | 97.905 |
| Receita total (medida `Receita total`) | 13.449.529,68 |
| Itens por região | Sudeste 76.763; Sul e Centro-Oeste 22.600; Norte e Nordeste 12.389 |
| Meses em `fato_itens` | 20, de 2017-01 a 2018-08 |
| Receita de `health_beauty` | 1.251.145,54 (a maior categoria) |
| Linhas de `classificacao` | 76.200 |
| Linhas de `elasticidades` | 28 |

Se a receita vier errada por fatores de 10 ou 100, é o separador decimal: confira que as consultas usam a
cultura `en-US` (já está nos arquivos).

## 5. Páginas sugeridas do painel
1. **Visão geral:** cartões (Receita, Pedidos, Ticket médio, Frete % do preço), receita por mês (linha),
   receita por categoria (barras, top 10), segmentador de região.
2. **Prioridade dos produtos:** segmentador `recorte`; matriz 3x2 de `classe_abc` por `frequencia` com
   `Produtos classificados` e `Participação por classe`. Texto na página: "sem classificação" é produto com menos
   de 2 pedidos na região.
3. **Sensibilidade a preço:** barras de `elasticidade` por categoria com `ic_inf` e `ic_sup`, cores por
   `significativa`.
4. **Notas:** o que o painel não mostra (margem, canais, previsão) e por quê. Vale copiar do README do projeto,
   incluindo que nenhum modelo de previsão venceu o baseline.

Guarde capturas das páginas em `docs\` do projeto. O `.pbix` fica fora do git (está no `.gitignore`).
