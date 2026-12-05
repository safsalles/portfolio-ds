# Rubrica de avaliação de painéis (Power BI e Tableau)

Objetivo: dizer se um painel parece feito à mão ou parece "feito por IA" (modelo pronto, cartões e ícones em tudo, cores padrão). Este documento é autossuficiente: tudo o que você precisa para avaliar está aqui.

## Padrão de referência

**Fontes:** títulos em **Georgia** (serifada); todo o resto (números, rótulos, eixos, legendas, textos) em **Trebuchet MS** (sem serifa, humanista). Nenhuma outra fonte.

**Paleta (única permitida):**

| nome | hex | uso |
|---|---|---|
| vermelho | #D62828 | só o destaque da página |
| vermelho-claro-1 | #E5605F | escala de intensidade |
| vermelho-claro-2 | #F2A5A2 | escala de intensidade |
| vermelho-escuro | #9E1C1C | escala de intensidade |
| preto | #111111 | títulos e números principais |
| cinza-escuro | #4A4745 | texto secundário |
| cinza-medio | #8A8683 | elementos neutros, rótulos |
| cinza-claro | #C9C5C1 | barras e linhas neutras |
| linha | #E3DFDB | linha fina separadora |
| fundo | #F5F2EF | fundo da página (bege quente muito claro) |
| branco | #FFFFFF | uso pontual |

Azul, roxo, verde, laranja e as cores padrão do programa são fora da paleta.

**Bloco de destaque:** é o único número ou gráfico em vermelho ou ampliado da página. Uma escala de vermelho (claro a escuro) dentro de um gráfico conta como um só destaque. Máximo de um por página.

## Regras

Cada regra vale nota 0, 1 ou 2. Avalie cada página. A nota de cada regra para o painel é a MENOR entre as páginas. Cores: tolere variações de compressão e antialiasing (um tom ligeiramente diferente do hex não é cor fora da paleta).

### R1. Fontes
O que olhar: título e demais textos.
- **2:** títulos em Georgia e todo o resto em Trebuchet MS; nenhuma outra fonte.
- **1:** uma exceção pequena (um rótulo ou eixo em outra fonte, ou um título sem serifa) ou fonte realmente indeterminável no print (texto minúsculo ou borrado). Antes de dar 1 por dúvida, descreva a forma das letras: títulos têm serifa (pés nas letras)? O "g" do texto tem dois andares (Trebuchet MS tem "g" de um andar; Georgia, de dois)? Como são os números (Georgia usa algarismos "antigos", com alturas variadas)? Só dê 1 se, mesmo assim, não der para decidir.
- **0:** fonte padrão do programa (Segoe UI, Arial, DIN, Tableau Book etc.) em partes grandes, ou mais de duas famílias misturadas.
- Exemplo nota 0: título e números em Segoe UI/Arial; eixos em outra família. Exemplo nota 2: título serifado (Georgia), números e rótulos em Trebuchet MS.

### R2. Cartões e retângulos
O que olhar: caixas em volta de números, gráficos e textos.
- **2:** seções em cartões lisos de canto arredondado (branco sobre fundo de página mais escuro), sem borda visível e sem sombra; a linha de números fica num cartão só (preto), com os números soltos dentro; cada gráfico ou tabela pode ser o próprio cartão.
- **1:** cartões com borda visível, ou alguns números em caixinhas separadas, mas sem sombra.
- **0:** um cartão por número (cada KPI numa caixa própria, com ícone ou tarja), sombra, ou borda colorida; grade de "cartõezinhos" cobrindo a página.
- Exemplo nota 0: quatro cartões brancos com sombra lado a lado, cada um com um número e um ícone. Exemplo nota 2: um cartão preto arredondado com quatro números grandes em branco; ao lado e abaixo, gráficos em cartões brancos arredondados, sem borda, separados por 24 px de fundo cinza.

### R3. Cartão aninhado e sombra
O que olhar: caixas dentro de caixas, sombras, bordas arredondadas, gradientes, fundos coloridos em blocos de texto.
- **2:** nenhum cartão dentro de cartão, nenhuma sombra, gradiente ou fundo colorido em texto.
- **1:** um caso isolado (uma sombra leve, um bloco de texto com fundo colorido).
- **0:** cartão dentro de cartão, ou sombras e gradientes em vários elementos.
- Exemplo nota 0: cartão com sombra contendo outro cartão com um número e uma etiqueta colorida. Exemplo nota 2: superfícies planas, sem sombra, sem caixas empilhadas.

### R4. Ícones decorativos
O que olhar: ícones, símbolos e etiquetas coloridas ao lado de números.
- **2:** nenhum ícone decorativo e nenhuma etiqueta colorida em percentuais; só dados e rótulos.
- **1:** um ou dois ícones ou etiquetas sem função clara.
- Não contam como ícone decorativo: logo da marca e setas ou controles funcionais (filtros, navegação).
- **0:** ícone ao lado de (quase) todo número, ou etiqueta colorida (verde/vermelho, seta, "pílula") em todo percentual.
- Exemplo nota 0: cada indicador com um ícone (carrinho, cifrão, seta) e um percentual em pílula verde. Exemplo nota 2: números e rótulos de texto, sem ícones.

### R5. Paleta e uso do vermelho
O que olhar: as cores do painel contra a tabela de hex acima.
- **2:** só cores da paleta; cinzas e preto por padrão; vermelho (#D62828 e seus tons) marca somente o destaque; fundo bege quente (#F5F2EF) ou branco.
- **1:** quase tudo na paleta, mas vermelho em excesso (usado em elementos que não são o destaque) ou uma cor fora da paleta em um elemento pequeno.
- **0:** cores fora da paleta em destaque (azul, roxo, verde, laranja padrão do programa), gradientes, ou vermelho espalhado por toda a página sem hierarquia.
- Exemplo nota 0: barras em azul padrão e uma série verde e laranja. Exemplo nota 2: barras cinza-claro (#C9C5C1) com uma única barra em #D62828.

### R6. Curvas suavizadas
O que olhar: gráficos de linha e área com dados discretos (mensais, por categoria).
- **2:** dados discretos em barras ou em linha reta entre pontos; nenhuma curva suavizada. Se não houver gráfico de linha, a regra não se aplica (sai do total).
- **1:** uma curva suavizada em um gráfico secundário.
- **0:** curvas suavizadas (spline) em dado mensal ou discreto, ou áreas suavizadas com preenchimento em gradiente.
- Exemplo nota 0: linha mensal com curvas arredondadas entre os pontos. Exemplo nota 2: linha com segmentos retos entre os meses, ou barras.

### R7. Números sem conclusão
O que olhar: quantidade de números e se a página diz o que concluir.
- **2:** poucos números, cada um com rótulo claro; título ou texto curto que diz a conclusão (o que o leitor deve entender); rótulos nos próprios gráficos, sem legenda desnecessária.
- **1:** números demais (6 a 8 indicadores) ou título só descritivo ("Visão geral"), mas a leitura ainda é possível.
- **0:** 9 ou mais indicadores numa página, ou muitos números e gráficos sem hierarquia nem conclusão; o leitor não sabe o que olhar.
- Exemplo nota 0: dez indicadores e seis gráficos sob o título "Dashboard". Exemplo nota 2: três números e um gráfico sob um título como "A ruptura concentra-se em 12 produtos".

### R8. Hierarquia (um foco por página)
O que olhar: o que chama a atenção primeiro em cada página.
- **2:** cada página tem exatamente um bloco de destaque (único número ou gráfico em vermelho ou ampliado); o resto é neutro e menor.
- **1:** o destaque existe mas é fraco ou disputado (dois elementos quase iguais), ou alguma página não tem destaque.
- **0:** mais de um bloco de destaque na mesma página (vários números em vermelho ou vários gráficos grandes e coloridos), ou tudo com o mesmo peso.
- Exemplo nota 0: três números grandes em vermelho e dois gráficos coloridos na mesma página. Exemplo nota 2: um número grande em vermelho; todo o resto em cinza e menor.

### R9. Alinhamento e espaçamento
O que olhar: bordas, margens, distâncias entre elementos e linhas separadoras.
- **2:** elementos alinhados à esquerda e ao topo; margens e espaços consistentes; seções separadas por espaço em branco e linha fina cor #E3DFDB; página respira.
- **1:** pequenos desalinhamentos ou espaços irregulares, ou página apertada em uma região.
- **0:** elementos desalinhados, sobrepostos ou cortados; espaços muito diferentes; página abarrotada.
- Exemplo nota 0: gráficos de larguras diferentes sem alinhar, texto cortado, nenhum espaço entre seções. Exemplo nota 2: colunas alinhadas, mesma margem em todos os lados, uma linha fina entre seções.

### R10. Coerência entre páginas
O que olhar: comparar as páginas entre si.
- **2:** mesmas fontes, cores, posição de título e estilo de gráfico em todas as páginas; parece um conjunto. Com uma só página, a regra não se aplica (sai do total).
- **1:** diferenças pequenas (posição do título varia, uma página com estilo de gráfico distinto).
- **0:** páginas com estilos claramente diferentes (cores, fontes ou layout mudam).
- Exemplo nota 0: página 1 com fundo bege e gráficos cinza; página 2 com fundo branco, cartões e gráficos azuis. Exemplo nota 2: mesmo título em Georgia no mesmo lugar, mesma paleta e mesmo tipo de gráfico nas páginas.

## Nota total e faixa

Total máximo: 20 pontos (10 regras x 2). Uma regra só sai do total do painel se for n/a em TODAS as páginas (R10 sai quando o painel tem uma só página). Se for n/a só em algumas páginas, a nota do painel nessa regra é a menor entre as páginas em que ela se aplica. Nota total (escala 20) = soma obtida / máximo aplicável x 20, arredondada meio ponto para cima. As faixas valem para o total normalizado (escala 20):

- **Passa:** 17 a 20 pontos, sem nenhuma regra com nota 0 (R2 = 0 ou R3 = 0 já impede "passa" por esta condição).
- **Ajustar:** 12 a 16 pontos, ou 17 a 20 com alguma regra com nota 0.
- **Refazer:** 11 pontos ou menos.

## Instruções ao avaliador

- Você só vê prints do painel e este documento. Não tem acesso ao arquivo, ao código nem a outras regras. Julgue só o que aparece nos prints.
- Comece dizendo quantas páginas viu e avise se parecem faltar páginas (numeração, abas ou navegação indicando mais).
- Ignore elementos nativos do programa (barra de título, menus, tooltips). Ignore qualquer código, nome de arquivo ou dado extra que receber junto com os prints, e avise que ignorou.
- Avalie cada página separadamente; a nota de cada regra para o painel é a MENOR entre as páginas.
- Antes de pontuar, escreva a primeira impressão em uma frase: "Parece feito por IA? sim / não / em parte, e por quê."
- Cite, para cada nota, o elemento específico que a motivou (por exemplo, "título da página 2 em Segoe UI", "linha suavizada no gráfico mensal", "três números em vermelho na página 1"). Nota sem evidência é inválida.
- Considere que um bloco de destaque é o único número ou gráfico em vermelho ou ampliado da página; uma escala de vermelho em um gráfico conta como um destaque só.
- Para fontes, descreva a forma das letras (ver R1); só dê 1 por indeterminação se realmente não der para decidir.
- Regra não aplicável em uma página (R6 sem gráfico de linha; R10 com uma só página): marque "n/a" na tabela página x regra. A regra só sai do total do painel se for n/a em todas as páginas; senão, a nota do painel é a menor entre as páginas em que se aplica.
- Devolva, nesta ordem:
  1. Número de páginas vistas e a primeira impressão ("parece feito por IA?").
  2. Uma tabela página x regra (nota de cada regra em cada página) e uma tabela `regra | nota | evidência` (nota = menor entre as páginas; cite a página na evidência), com as linhas R1 a R10 (n/a quando não se aplica).
  3. A nota total normalizada para 20 (soma obtida / máximo aplicável x 20, arredondada meio ponto para cima; mostre a conta) e a faixa (passa / ajustar / refazer) pelo total normalizado.
  4. Até três ajustes mais importantes, em ordem de impacto.
