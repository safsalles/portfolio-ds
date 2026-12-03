# Fotos de produtos pelo código de barras

*Leia em: [English](README.en.md)*

Recebe uma base de produtos com códigos de barras, procura a foto de cada um na internet
(busca de imagens da [Serper](https://serper.dev)) e grava o vínculo EAN → imagem, com a
página de origem e o grau de confiança.

## Para que serve

Supermercados, e-commerces e aplicativos próprios de CRM conhecem seus produtos por
códigos internos e pelo EAN, mas muitas vezes não têm a foto de cada um para mostrar na
loja, no app ou na oferta personalizada. A saída costuma ser montar uma base própria que
ligue o código à imagem, e fazer isso à mão não acompanha o tamanho do catálogo.

Este projeto automatiza o primeiro passo: procura a foto, diz o quanto confia nela e
separa o que precisa de revisão humana. Para usar com códigos internos, a base precisa ter
também o EAN; o resultado sai por EAN e se cruza com o cadastro por essa coluna.

Antes de publicar as fotos em um app ou loja, é preciso ter o direito de usá-las: elas são
de terceiros.

## Como funciona

```mermaid
flowchart LR
    classDef fonte fill:#1f3a5f,stroke:#7aa2d6,color:#ffffff
    classDef etapa fill:#2f2f2f,stroke:#9a9a9a,color:#ffffff
    classDef extra fill:#3d3d3d,stroke:#9a9a9a,stroke-dasharray:4 3,color:#e6e6e6

    BASE["Sua base (CSV ou XLSX)<br/>Dá: EAN, nome, marca e tamanho<br/>Não tem: a foto"]:::fonte
    WEB["Busca de imagens (Serper)<br/>Dá: fotos candidatas,<br/>com título e página de origem"]:::fonte

    PREP["Preparar<br/>valida o EAN, filtra<br/>e sorteia a amostra"]:::etapa
    EAN["1ª busca<br/>pelo EAN"]:::etapa
    NOME["2ª busca por nome, tamanho<br/>e marca, se nada bastar"]:::extra
    PONT["Pontuar<br/>confere EAN, nome,<br/>medidas e marca"]:::etapa
    CORTE["Barra o que engana<br/>caixa genérica, kit, banner,<br/>foto repetida"]:::extra
    BAIXA["Baixar<br/>a melhor foto de cada EAN"]:::etapa
    SAIDA["Planilha e página<br/>EAN, foto, origem<br/>e confiança"]:::etapa
    REV["Revisão humana<br/>certa, errada ou dúvida"]:::etapa
    MED["Medir<br/>cobertura e precisão"]:::etapa
    CACHE["Cache<br/>repetir não gasta cota"]:::extra

    BASE --> PREP --> EAN --> PONT --> BAIXA --> SAIDA --> REV --> MED
    WEB --> EAN
    PONT -. "faltou foto" .-> NOME -.-> PONT
    WEB -.-> NOME
    CORTE -.-> PONT
    EAN -. "guarda" .-> CACHE
```

Caixas azuis são fontes; tracejadas, caminhos que só entram quando preciso ou que conferem
o resultado.

| Confiança | O que fazer com a foto |
|---|---|
| `alta` | candidata a aceitar direto, ainda com erros (ver abaixo) |
| `media` | conferir antes de usar |
| `baixa` ou `sem_foto` | procurar de outro jeito |

## Resultados em resumo

![O que aconteceu com cada produto em cada teste](docs/destino.svg)

![Percentual de fotos certas por nível de confiança](docs/acerto.svg)

- **Supermercado foi o melhor caso**, mas se apoia no catálogo Cosmos: sem ele, as fotos
  certas caem de 44 para 34 em 60.
- **Remédios são o limite:** com receita, as lojas mostram caixa genérica.
- Os recortes são diferentes (o de supermercado só tem produtos bem cadastrados), cada
  teste tem 60 produtos e a conferência foi visual, feita pelo assistente. Detalhes em
  [Testes reais](#testes-reais-30112026).

Os gráficos saem de `resultados/testes.csv` com `python scripts/gerar_figuras.py`.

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
| `alta` | o EAN aparece no título ou no endereço da imagem, sem medida divergente |
| `media` | nome bate e há o EAN na página (texto ou endereço), ou as medidas batem (sem medida para comparar, a marca) |
| `baixa` | só o nome ou só o EAN da página, ou não há nome para comparar: precisa de revisão |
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

- [Supermercado (Open Food Facts)](exemplos/supermercado/README.md): principal
- [Cosméticos e higiene (Open Beauty Facts)](exemplos/cosmeticos/README.md)
- [Remédios sem receita (lista CMED/Anvisa)](exemplos/sem-receita/README.md)
- [Todos os medicamentos](exemplos/medicamentos/README.md): mostra o limite do método

## Testes reais (30/11/2026)

### Supermercado (60 produtos)

Open Food Facts, recorte de 19.582 produtos com código brasileiro (789 ou 790), nome e
marca. 72 buscas, 51 fotos aceitas (85%). Conferência visual, em miniaturas, feita pelo
assistente que escreveu o código; a revisão do dono ainda não foi feita.

| O que a foto mostra | `alta` | `media` |
|---|---|---|
| Embalagem do produto | 36 | 8 |
| Dúvida (variante não informada ou só o verso) | 3 | 1 |
| Mesmo produto, outro tamanho | 1 | 0 |
| Outro produto | 2 | 0 |
| **Total** | **42** | **9** |

Na confiança alta, 86% certas (36 em 42), ou 93% se as dúvidas contarem como certas.

Das 51 fotos, 30 (todas `alta`, 27 certas) vieram do catálogo Cosmos (Bluesoft), que já
liga código de barras a foto, e 4 (todas `media`) do próprio site do Open Food Facts. O
resultado se apoia nessas duas fontes.

O recorte escolhe produtos bem cadastrados, então os números não se comparam diretamente
com os das outras bases.

#### Sem o Cosmos

A mesma amostra, descartando todo resultado do Cosmos antes de pontuar (13 buscas a mais):

| | Com o Cosmos | Sem o Cosmos |
|---|---|---|
| Produtos com foto | 51 (85%) | 44 (73%) |
| Fotos certas nos 60 produtos | 44 | 34 |
| `alta` certas | 36 em 42 (86%) | 20 em 25 (80%) |
| `alta` certas, contando dúvidas | 93% | 92% |
| `media` certas | 8 em 9 | 14 em 19 |

| O que a foto mostra, sem o Cosmos | `alta` | `media` |
|---|---|---|
| Embalagem do produto | 20 | 14 |
| Dúvida | 3 | 3 |
| Mesmo produto, outro tamanho ou variante | 2 | 1 |
| Outro produto | 0 | 1 |
| **Total** | **25** | **19** |

O método se sustenta sem o Cosmos, com menos cobertura e mais fotos na confiança `media`.
Ainda restam 7 fotos aceitas do próprio Open Food Facts, que não foram bloqueadas nesta
medição. O filtro foi um experimento avulso; o programa não tem opção para bloquear sites.

### Remédios

60 produtos sorteados em cada recorte da lista da CMED. A conferência foi visual, em
miniaturas, feita pelo assistente que escreveu o código; a revisão do dono ainda não foi
feita.

Remédios sem receita (67 buscas, 54 fotos aceitas, 90%):

| O que a foto mostra | `alta` | `media` |
|---|---|---|
| Embalagem do produto | 28 | 5 |
| Dúvida (unidade, propaganda, rótulo ou fabricante incerto) | 5 | 1 |
| Mesmo produto, outra dose, tamanho ou sabor | 2 | 2 |
| Outro produto ou outro fabricante | 0 | 10 |
| Caixa genérica | 1 | 0 |
| **Total** | **36** | **18** |

Todos os medicamentos (99 buscas, 33 fotos aceitas, 55%):

| O que a foto mostra | `alta` | `media` |
|---|---|---|
| Embalagem do produto | 4 | 2 |
| Outro produto ou outra apresentação | 0 | 5 |
| Caixa genérica ou ilustração | 8 | 14 |
| **Total** | **12** | **21** |

A meta de 95% de acerto na confiança alta **não foi atingida** em nenhuma base. Nos
remédios, 78% no recorte sem
receita (28 em 36; 92% se as dúvidas contarem como certas). Na tabela dos medicamentos
o fabricante não foi conferido.

Antes de a regra exigir o EAN junto da foto, o recorte sem receita tinha 52 fotos `alta`
com cerca de 29 certas (56%): a página certa também traz fotos de produtos relacionados.

### Só a primeira imagem

Pegar a 1ª imagem da busca pelo EAN, sem filtro, deu a embalagem certa em 34 de 52 fotos
(65%) no recorte sem receita; com o nome no título, em 31 de 42 (74%). Em 5 EANs
conferidos no Google Imagens, a primeira imagem era a mesma devolvida pela Serper.

O programa usa esse sinal só para preferir a foto entre as de confiança `media` e elevar
de `baixa` para `media`. No recorte testado isso quase não mudou o resultado (1 foto
trocada, as duas certas). Dar `alta` a ela traria 4 certas a mais e 3 de outro produto.

Conferir o fabricante pelo título não resolve: há loja com o título do fabricante certo e
a foto de outro.

Nos remédios com receita as lojas mostram caixa genérica (várias citam a restrição da
RDC 96/2008 da Anvisa). O filtro por endereço pega só parte delas.

### Cosméticos (60 produtos)

Open Beauty Facts, 82 buscas, 43 fotos aceitas (72%). Mesma conferência visual.

| O que a foto mostra | `alta` | `media` |
|---|---|---|
| Embalagem do produto | 25 | 5 |
| Dúvida (nome vago, propaganda ou tamanho incerto) | 7 | 2 |
| Mesmo produto, outro tamanho | 3 | 0 |
| Outro produto | 1 | 0 |
| **Total** | **36** | **7** |

Na confiança alta, 69% certas (25 em 36), ou 89% se as dúvidas contarem como certas.
Comparando com os remédios sem receita, houve menos foto errada na confiança média, mas
menos produtos com foto (72% contra 90%). Muitas dúvidas vêm da própria base, que não diz
qual é a variante ou o tamanho.

Das 36 fotos `alta`, 16 vieram de páginas ou imagens do catálogo Cosmos (Bluesoft), que já
liga código de barras a foto; 12 delas mostram o produto certo. As amostras são de 60
produtos e não bastam para comparar fontes com precisão.

## Limites

- A cota da Serper é finita; confira o saldo no painel.
- As fotos são de terceiros. Servem para estudo local; não as publique sem ter o direito.
- A nota se baseia em texto: ninguém olha o conteúdo da imagem, só a revisão manual.

## Testes

```
python -m pytest
```

Nenhum teste acessa a internet nem gasta cota.
