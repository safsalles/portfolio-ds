# EAN → foto

Recebe uma base de produtos com códigos de barras, procura a foto de cada um na internet
(busca de imagens da [Serper](https://serper.dev)) e grava o vínculo EAN → imagem, com a
página de origem e o grau de confiança.

## Instalação (Windows, Python 3.12)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Crie uma conta na Serper, copie `.env.example` para `.env` e preencha `SERPER_API_KEY`.

## Usar com a sua base

Aceita CSV ou XLSX. Crie um `config.toml`:

```toml
nome_base = "minha_base"         # nome da pasta em saida/
arquivo = "produtos.xlsx"        # caminho relativo a este config
aba = "Plan1"                    # opcional (XLSX)
linhas_pular = 0                 # linhas antes do cabeçalho
separador = ";"                  # CSV
codificacao = "utf-8-sig"        # CSV; use "cp1252" se os acentos vierem errados
amostra = 100                    # 0 = todos
semente = 42
limite_buscas = 250              # máximo de buscas por execução

[colunas]
ean = ["EAN"]                    # obrigatório; pode listar várias colunas
nome = "PRODUTO"                 # daqui para baixo, tudo opcional
detalhe = ["APRESENTACAO"]       # tamanho, dosagem, sabor
marca = "FABRICANTE"
extras = ["SUBSTANCIA"]          # nomes alternativos

[filtro]                         # opcional: usa só as linhas com estes valores
CATEGORIA = ["Higiene"]
```

```
python -m ean_fotos rodar --config caminho/config.toml
```

Também dá para rodar uma etapa por vez: `preparar`, `buscar`, `pontuar`, `baixar`,
`relatar`. As respostas ficam em cache, então repetir não gasta cota. Se o limite ou a
cota acabar, rode de novo depois: continua de onde parou.

## Resultado

Em `saida/<nome_base>/`:

| Arquivo | Conteúdo |
|---|---|
| `resultado.csv` | EAN, confiança, motivos, endereço da foto, página e arquivo |
| `revisao.html` | fotos lado a lado com os dados, para conferir |
| `imagens/<EAN>.jpg` | a foto escolhida |
| `rejeitados.csv` | códigos inválidos, com o motivo |
| `erros.csv` | buscas que falharam nesta execução |

| Confiança | Significa |
|---|---|
| `alta` | o EAN aparece no título, no endereço ou na página, sem medida divergente |
| `media` | nome e medidas batem (sem medida para comparar, nome e marca) |
| `baixa` | só o nome bate, ou não há nome para comparar: precisa de revisão |
| `sem_foto` | nada passou, ou a busca ainda está pendente |

Foto com dosagem, peso, volume ou quantidade diferente da do produto é descartada.
Imagem muito alongada (um lado mais de 1,6 vez o outro) vai para `baixa`: no teste real,
eram capas de bula e de artigo com foto genérica de remédio.
Também vão para `baixa` a foto cujo endereço indica caixa genérica (`tarja`, `mockup`,
`sem-imagem`...) e a mesma foto usada em produtos de nomes diferentes.

## Revisar e medir

Abra `revisao.html`, preencha a coluna `revisao` do `resultado.csv` com `certa`,
`errada` ou `duvida` e rode:

```
python -m ean_fotos medir --config caminho/config.toml
```

## Exemplos

- [Remédios sem receita (lista CMED/Anvisa)](exemplos/sem-receita/README.md): principal
- [Todos os medicamentos](exemplos/medicamentos/README.md): mostra o limite do método
- [Supermercado (Open Food Facts)](exemplos/supermercado/README.md): ainda não testado,
  a fonte respondeu com erro 503

## Testes reais (30/11/2026)

60 produtos sorteados em cada recorte da lista da CMED. A conferência foi visual, em
miniaturas, feita pelo assistente que escreveu o código; a revisão do dono ainda não foi
feita.

| O que a foto aceita (`alta` ou `media`) mostra | Sem receita | Todos |
|---|---|---|
| Embalagem do produto | 31 | 3 |
| Embalagem certa, unidade ou quantidade em dúvida | 3 | 0 |
| Mesmo produto, outra dose, tamanho ou sabor | 8 | |
| Outro produto | 11 | |
| Outro produto ou outra apresentação (somados) | | 6 |
| Caixa genérica ou ilustração | 1 | 24 |
| **Fotos aceitas** | **54 (90%)** | **33 (55%)** |
| Buscas gastas | 67 | 99 |

A meta de 95% de acerto na confiança alta **não foi atingida**: 29 em 52 no recorte sem
receita (56%).

O acerto depende de onde o EAN foi achado (sem receita, confiança alta):

| EAN achado | Fotos | Embalagem do produto |
|---|---|---|
| No endereço da imagem | 20 | 17 |
| Só no texto da página | 32 | 12 |

A página certa também traz fotos de produtos relacionados, e a nota por texto não as
distingue.

Nos remédios com receita as lojas mostram caixa genérica (várias citam a restrição da
RDC 96/2008 da Anvisa). O filtro por endereço pega só parte delas.

## Limites

- A cota da Serper é finita; confira o saldo no painel.
- As fotos são de terceiros. Servem para estudo local; não as publique sem ter o direito.
- A nota se baseia em texto: ninguém olha o conteúdo da imagem, só a revisão manual.

## Testes

```
python -m pytest
```

Nenhum teste acessa a internet nem gasta cota.
