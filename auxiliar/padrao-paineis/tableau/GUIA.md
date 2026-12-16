# Guia Tableau: aplicar o padrão Vasco

Padrão completo em `../PADRAO.md` (paleta e fontes). Este guia só diz como pôr isso no Tableau.

## 1. Instalar a paleta

Nomes de menu e de pasta em português podem variar conforme a versão; conferir na tela.

1. Feche o Tableau.
2. Copie `paleta-vasco.tps` para `Preferences.tps` dentro da pasta Preferences do repositório do Tableau. A documentação oficial (em inglês) usa `My Tableau Repository\Preferences\Preferences.tps`. A pasta localizada (por exemplo "Meu Repositório do Tableau") e a subpasta podem ter outro nome; o arquivo é sempre `Preferences.tps`. Confira a pasta real na tela: Arquivo > Repositório... ou a pasta em Documentos.
3. Se já existir um `Preferences.tps`, não sobrescreva: copie apenas os blocos `<color-palette>` para dentro do `<preferences>` existente.
4. Abra o Tableau. Em Cor > Editar cores, as paletas "Vasco categorica", "Vasco vermelho" e "Vasco divergente" devem aparecer na lista.
5. Tableau Public: a documentação oficial não cobre o caminho; conferir na tela. Plano B: se a paleta não aparecer, aplique as cores à mão em Cor > Editar cores, com os hex da tabela de `../PADRAO.md`.

Paleta categórica: cinzas primeiro e vermelho por último, de propósito. O Tableau dá a primeira cor à primeira categoria, e o vermelho não deve ir para uma categoria qualquer. Atribua o vermelho à mão só à categoria destacada. Com mais de 5 categorias, agrupe o resto em "Outros".

## 2. Fontes

- Títulos: Georgia.
- Todo o resto: Trebuchet MS.

Passos:
1. Formatar > Fonte (menu do Tableau Desktop): na aba Planilha, defina "Trebuchet MS" para Padrão, Rótulos, Painel e Cabeçalhos; na aba Título/Descrição, defina "Georgia" para Título de planilha e Título de painel.
2. No painel (dashboard): Formatar > Painel > Fonte, Trebuchet MS; selecione cada objeto de título e ajuste para Georgia.
3. Confira legendas, dicas de ferramenta (Dica de ferramenta > Fonte) e títulos de eixo: nenhum pode ficar em Tableau Book/Medium.

## 3. Sem sombra, sem borda, fundo e linhas

- Fundo: em Formatar > Sombreamento, defina o fundo da planilha e o fundo do painel (dashboard) como `#F5F2EF`.
- Bordas: Formatar > Bordas > Padrão = Nenhum (planilha, painel e cabeçalho de linha/coluna). Nos objetos do painel, tire a borda e deixe o "Fundo" em Nenhum ou `#F5F2EF`.
- Sem sombra: o Tableau não aplica sombra por conta própria; não adicione nenhuma.
- Linhas de grade: Formatar > Linhas > desligue Linhas de grade de coluna e Linhas de zero; mantenha, no máximo, a linha de grade de linha em `#E3DFDB`, fina.
- Linhas de separação de seção: use um objeto "Linha" ou espaço em branco, cor `#E3DFDB`.
- Rótulos de dados direto no gráfico, sem legenda quando possível.

## 4. Conferir no Tableau Public

O Tableau Public só garante a lista oficial de fontes, e Georgia e Trebuchet MS estão nela. Mesmo assim, não confie no que aparece no Desktop:

1. Publique o painel e abra a versão JÁ PUBLICADA no navegador (não o arquivo local).
2. Confirme que títulos estão em Georgia e o resto em Trebuchet MS, sem troca por fonte padrão do navegador (serifa/sem serifa genérica).
3. Confirme também que o fundo `#F5F2EF`, as cores da paleta e a ausência de bordas/sombras sobreviveram.
4. Se alguma fonte foi trocada, volte ao passo 2, republique e confira de novo.

## Parâmetro e filtro sem "(Tudo)"
- `Parametro` + `Painel.parametro` + `Painel.acao`: clicar numa marca troca o parâmetro (a página de detalhe filtra por um `Calc` que usa `param.ref`).
- `Painel.filtro(..., tudo=False)`: tira o "(Tudo)". Use sempre que somar as opções der número errado.

## Link, eixo contínuo e planilhas lado a lado
- `Painel.link(planilha, fonte.d("url"), "Abrir")`: clicar na marca abre o endereço. O campo da URL precisa estar na
  planilha (ponha em `detalhe`). Gera `<action><link expression='<campo>' .../></action>`.
- `fonte.continua("ano")`: dimensão contínua (eixo de anos numa linha), sem virar soma.
- `Planilha(cabecalho=False)`: esconde os rótulos das linhas. Use para pôr duas planilhas lado a lado com a mesma
  ordem (ex.: % e R$ do mesmo ranking); só a da esquerda mostra os nomes.
- Os rótulos das linhas saem em cinza-texto (#4A4745) em todas as planilhas que não são KPI nem tabela.

## Texto que muda com o filtro, linha sobre colunas e cabeçalho escondido
Exemplo completo: `varejo/open-to-buy/tableau/gerar_tableau.py`.
- Título, aviso e número grande que acompanham o filtro: `Calc(tipo="string", papel="measure")` com `fonte.texto("nome")`
  num `kpi(...)`. O `STR` do Tableau corta o zero final e não troca o ponto: monte o número com `INT` e `RIGHT`.
- `kpi(..., letra="Georgia", alinha="left", cor_campo=...)`: título à esquerda, com cor por valor (vermelho só no alerta).
- `camada2={"escopo": "rows", "marca": "Line", "texto": ...}`: linha sobre colunas. O Tableau não suaviza linhas.
- `cabecalho=False` esconde os rótulos campo a campo (elemento `label`) e tira a moldura. Nomes longos ou muitos meses:
  esconda e escreva no fundo da página, centrados em cada coluna.
- Linha zerada numa barra empilhada desenha um fio colorido, e vazia mostra o aviso "nulos": não grave a linha.
