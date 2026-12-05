# Fila de correções (proposta, 2026-12-05)

Ordem do pior para o melhor nota "antes". A ordem final é decisão do Sérgio. Cada painel é um trabalho à parte; ao terminar, avaliar de novo (mesmo método) e salvar `<data>-depois.md` em `avaliacoes/<painel>/`.

| # | Painel | Nota antes | Regras a corrigir | Esforço | Observação |
|---|---|---|---|---|---|
| 1 | gestao-estoque-varejo (PT + EN, um item só) | 4 | R1 R2 R3 R4 R5 R6 R7 R8 | Grande | 9 páginas × 2 idiomas. A Início (6 cartões com ícone + fluxograma de 20+ caixas) é a mais pesada. Fazer o PT e replicar no EN. |
| 2 | pricing-olist | 7 | R1 R2 R6 R8 (R5, R9 em ajuste) | Médio | 6 páginas; já tem títulos-conclusão (Preço, Sensibilidade). Curva suavizada só na Receita. |
| 3 | vasco-moda (Tableau) | 7 | R1 R2 R3 R7 R8 | Médio | O `.twb` é gerado por `gerar_twb.py`: corrigir no gerador, não à mão. Refazer as prévias antes de reavaliar. |
| 4 | eficiencia-dea | 9 | R1 R2 R3 (R5 R8 R9 em ajuste) | Médio | 7 páginas; é o mais perto de "ajustar". Rótulos sobrepostos em Clubes e caixas vazias em Método e limites. |

## Ordem sugerida dentro de cada painel
1. Aplicar o tema (`powerbi/tema-vasco.json`) ou a paleta/guia do Tableau: resolve fontes e parte da paleta de uma vez (R1, R5 parcial).
2. Desligar a suavização das linhas (R6), trocar fundo para #F5F2EF, cinzas quentes.
3. Remover cartões, bordas, ícones decorativos e botões cheios; números soltos com rótulo ao lado e linha fina (R2, R3, R4).
4. Um destaque em vermelho por página; enxugar números e reescrever títulos como conclusão (R7, R8).
5. Reavaliar com agente independente e salvar a nota "depois".

## Pendências manuais antes de começar
- Importar `tema-vasco.json` no Power BI Desktop e conferir se os títulos saem em Georgia e o resto em Trebuchet MS (o esquema oficial já validou o arquivo).
- Conferir no Tableau o nome da pasta de preferências e dos menus (marcados "conferir na tela" no GUIA).
- Refazer as prévias do vasco-moda se o `.twb` mudou.
