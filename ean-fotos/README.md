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

## Revisar e medir

Abra `revisao.html`, preencha a coluna `revisao` do `resultado.csv` com `certa`,
`errada` ou `duvida` e rode:

```
python -m ean_fotos medir --config caminho/config.toml
```

## Exemplos

- [Medicamentos (lista CMED/Anvisa)](exemplos/medicamentos/README.md)
- [Supermercado (Open Food Facts)](exemplos/supermercado/README.md)

## Limites

- A cota da Serper é finita; confira o saldo no painel.
- As fotos são de terceiros. Servem para estudo local; não as publique sem ter o direito.
- A nota se baseia em texto: ninguém olha o conteúdo da imagem, só a revisão manual.

## Testes

```
python -m pytest
```

Nenhum teste acessa a internet nem gasta cota.
