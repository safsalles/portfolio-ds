# EAN → foto: desenho do projeto

Data: 2026-11-29. Situação: aprovado.

## Intenção

Partir de qualquer base com EANs de produtos, sem fotos, e construir um processo que ache na internet a foto de cada um e grave o vínculo EAN → imagem, com a origem e o grau de confiança. O projeto traz exemplos prontos, mas não depende deles.

Premissa (a confirmar): é um projeto de portfólio.

## Objetivos

- Rodar por linha de comando, sem intervenção, sobre uma amostra de EANs.
- Para cada EAN, entregar a melhor foto, ou dizer que não achou nada confiável.
- Medir cobertura (quantos EANs ganharam foto) e precisão (quantas fotos estão certas).

## Fora do escopo

- Rodar a base inteira nesta primeira versão.
- Interface gráfica ou painel.
- Raspar a página de resultados do Google ou consultar lojas por EAN.
- Comparar o conteúdo das imagens com modelos de visão.

## O que seria um fracasso

Fotos erradas marcadas como confiança alta, mesmo que a cobertura seja boa.

## Restrições

- Busca pela API da Serper, só com a cota grátis do cadastro (cerca de 2.500 buscas segundo blogs comparativos; confirmar no painel).
- O cadastro e a chave são do dono do projeto. A chave fica em `.env`, fora do git.
- Imagens são de terceiros: ficam na máquina e não vão para o GitHub.
- Windows, Python.

## Caminhos considerados

| Caminho | Ganho | Custo |
|---|---|---|
| API de busca de imagens (Serper) | cobre quase qualquer produto, roda sozinho | cota limitada, foto errada é comum |
| Consulta por EAN em lojas online | grátis, vínculo mais confiável | só o que as lojas vendem; não testado |
| Cascata dos dois | melhor cobertura e custo | mais trabalho |
| Busca manual pelo assistente no navegador | sem chave | não escala, CAPTCHA, gasta tokens |

**Escolhido: Serper.** A cascata era a recomendação; a escolha do dono foi a Serper, mais simples. A consulta em lojas pode entrar depois como outra fonte.

## Entrada

Qualquer arquivo CSV ou XLSX. Um arquivo de configuração por base diz qual coluna é cada campo:

| Campo | Obrigatório | Uso |
|---|---|---|
| `ean` (uma ou mais colunas) | sim | busca e confirmação |
| `nome` | não | busca e pontuação |
| `detalhe` (apresentação, tamanho, sabor) | não | busca e comparação de medidas |
| `marca` (ou fabricante) | não | pontuação |
| `termos_extras` (ex.: substância) | não | contam como nome alternativo |

Também dá para informar a aba e as linhas de cabeçalho a pular. Sem coluna de nome, a busca é só pelo EAN e a confiança máxima depende de o EAN ser confirmado; sem isso, o candidato fica como baixa, para revisão.

## Exemplos

1. **Medicamentos:** lista de preços da CMED/Anvisa: https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/cmed/precos. Nome, formato e colunas serão confirmados no arquivo real.
2. **Supermercado:** amostra pequena (EAN, nome, marca, tamanho) de uma fonte pública a escolher, sem usar as fotos dela. Os EANs vêm da fonte, nunca inventados.

Cada exemplo é uma configuração mais as instruções para obter o arquivo. Os arquivos de origem não vão para o git sem conferir a licença.

## Fluxo

Cada etapa lê e grava arquivos, para poder repetir uma sem refazer as outras.

1. **Preparar:** ler a base conforme a configuração, ficar com EAN-8, UPC-12, EAN-13 ou GTIN-14 de dígito verificador válido (lidos como texto, preservando zeros), listar os rejeitados, remover repetidos e sortear a amostra com semente fixa (padrão: 100; pode ser a base toda, respeitando o limite de buscas).
2. **Buscar:** consultar o endpoint de imagens da Serper (`gl=br`, `hl=pt-br`, 10 resultados), primeiro pelo EAN. Se nenhum candidato atingir confiança média, buscar de novo por nome + detalhe + marca, se existirem. Guardar a resposta bruta em cache; nunca repetir uma busca já feita. Parar ao atingir um limite configurável (padrão: 250 buscas).
3. **Pontuar:** para cada candidato, verificar:
   - EAN presente no título, no endereço ou na página de origem;
   - nome do produto (ou termo extra) no título;
   - medidas iguais às do nome e detalhe, como mg, g, kg, ml, L e unidades, com conversão entre elas (divergência elimina o candidato);
   - marca no título ou na página;
   - tamanho mínimo de 300 px no menor lado.
4. **Classificar:**
   - **alta:** EAN no título ou no endereço da imagem, sem divergência (revisto em 30/11/2026: EAN só na página não garante que a foto seja do produto);
   - **média:** nome bate e há EAN na página, ou nome e medidas batem (sem medida para comparar, nome e marca);
   - **baixa:** só o nome ou só o EAN da página, vai para revisão; também caixa genérica e foto repetida entre produtos;
   - **sem foto:** nada passou.
   A 1ª imagem da busca pelo EAN, com o nome no título, vale ao menos média e tem preferência entre as médias (30/11/2026).
5. **Baixar:** salvar a melhor imagem como `imagens/<EAN>.<ext>`, conferindo se é mesmo uma imagem. Se falhar, tentar o próximo candidato.
6. **Relatar:** gerar `resultado.csv` (EAN, nome, detalhe, confiança, motivos, URL da imagem, página de origem, arquivo, data) e uma página HTML local com as fotos lado a lado dos dados, para revisão.

## Erros

- Falha de rede ou da API: até três tentativas; depois o EAN fica como erro e entra na próxima execução.
- Chave inválida ou cota esgotada: parar com mensagem clara, preservando o que já foi feito.
- Página de origem bloqueada: seguir sem essa evidência.
- Pausa entre acessos ao mesmo site.

## Medição

Revisão manual das fotos dos dois exemplos (certa / errada / dúvida); as 250 buscas se dividem entre eles. Meta proposta: precisão de pelo menos 95% na confiança alta. A cobertura é só medida nesta rodada.

## Testes

Testes automáticos para validação do EAN, leitura de dosagem e quantidade e pontuação, com respostas gravadas. Nenhum teste gasta cota.

## Onde fica

Pasta nova `portfolio-ds/ean-fotos`, com README. Publicar no GitHub é decisão à parte.

## Decisões deixadas ao construtor

Bibliotecas, organização dos módulos e pesos da pontuação, desde que as regras de classificação acima valham.
