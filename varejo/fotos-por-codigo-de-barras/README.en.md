# Product Photos from Barcodes

*Read in: [Português](README.md)*

Takes a list of products with barcodes (EAN), searches the web for a photo of each one
([Serper](https://serper.dev) image search) and records the EAN → image link, with the
source page and a confidence level.

The code, command names, output columns and example guides are in Portuguese.

## What it is for

Supermarkets, e-commerce sites and in-house CRM apps know their products by internal codes
and by EAN, but often lack a photo of each one to show in the store, the app or a
personalised offer. The usual answer is to build their own database linking code to image,
and doing that by hand does not keep up with the size of the catalogue.

This project automates the first step: it finds a photo, says how much it trusts it and
sets aside what needs human review. To use it with internal codes, the product list must
also have the EAN; results come out by EAN and join your records on that column.

Before publishing the photos in an app or store, you need the right to use them: they
belong to third parties.

## How it works

```mermaid
flowchart LR
    classDef fonte fill:#1f3a5f,stroke:#7aa2d6,color:#ffffff
    classDef etapa fill:#2f2f2f,stroke:#9a9a9a,color:#ffffff
    classDef extra fill:#3d3d3d,stroke:#9a9a9a,stroke-dasharray:4 3,color:#e6e6e6

    BASE["Your list (CSV or XLSX)<br/>Gives: EAN, name, brand and size<br/>Lacks: the photo"]:::fonte
    WEB["Image search (Serper)<br/>Gives: candidate photos,<br/>with title and source page"]:::fonte

    PREP["Prepare<br/>validate the EAN, filter<br/>and sample"]:::etapa
    EAN["1st search<br/>by EAN"]:::etapa
    NOME["2nd search by name, size<br/>and brand, if nothing is enough"]:::extra
    PONT["Score<br/>check EAN, name,<br/>measures and brand"]:::etapa
    CORTE["Block what misleads<br/>generic box, kit, banner,<br/>repeated photo"]:::extra
    BAIXA["Download<br/>the best photo per EAN"]:::etapa
    SAIDA["Spreadsheet and page<br/>EAN, photo, source<br/>and confidence"]:::etapa
    REV["Human review<br/>right, wrong or unsure"]:::etapa
    MED["Measure<br/>coverage and precision"]:::etapa
    CACHE["Cache<br/>reruns cost no quota"]:::extra

    BASE --> PREP --> EAN --> PONT --> BAIXA --> SAIDA --> REV --> MED
    WEB --> EAN
    PONT -. "no photo yet" .-> NOME -.-> PONT
    WEB -.-> NOME
    CORTE -.-> PONT
    EAN -. "stores" .-> CACHE
```

Blue boxes are sources; dashed ones are paths used only when needed, or checks on the
result.

| Confidence (value in the output) | What to do with the photo |
|---|---|
| `alta` (high) | candidate to accept as is, still with errors (see below) |
| `media` (medium) | check before using |
| `baixa` (low) or `sem_foto` (no photo) | look for it another way |

## Results at a glance

![What happened to each product in each test](docs/destino.en.svg)

![Share of right photos by confidence level](docs/acerto.en.svg)

- **Supermarket was the best case**, but it leans on the Cosmos catalogue: without it, right
  photos drop from 44 to 34 out of 60.
- **Medicines are the limit:** for prescription drugs, stores show a generic box.
- The samples differ (the supermarket one only has well-filled records), each test has 60
  products, and the check was visual, done by the AI assistant that wrote the code. Details
  in [Real tests](#real-tests-30-nov-2026).

The charts are built from `resultados/testes.csv` with `python scripts/gerar_figuras.py`.

## Install (Windows, Python 3.12)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a Serper account, copy `.env.example` to `.env` and fill in `SERPER_API_KEY`.

## Use it with your own list

CSV or XLSX. Create a `config.toml` (key names must stay as below):

```toml
nome_base = "my_list"            # folder name inside saida/
arquivo = "products.xlsx"        # path relative to this config
aba = "Sheet1"                   # optional (XLSX)
linhas_pular = 0                 # rows before the header
separador = ";"                  # CSV
codificacao = "utf-8-sig"        # CSV; use "cp1252" if accents come out wrong
amostra = 100                    # sample size, 0 = all
semente = 42                     # random seed
limite_buscas = 250              # maximum searches per run

[colunas]
ean = ["EAN"]                    # required; may list several columns
nome = "PRODUCT"                 # name; from here down, all optional
detalhe = ["SIZE"]               # size, dosage, flavour
marca = "MAKER"                  # brand
extras = ["SUBSTANCE"]           # alternative names

[filtro]                         # optional: keep only rows with these values
CATEGORY = ["Hygiene"]
```

```
python -m ean_fotos rodar --config path/config.toml
```

`rodar` runs everything. You can also run one step at a time: `preparar` (prepare),
`buscar` (search), `pontuar` (score), `baixar` (download), `relatar` (report). Responses are
cached, so rerunning costs no quota. If the limit or the quota runs out, run it again
later: it picks up where it stopped.

## Output

In `saida/<nome_base>/`:

| File | Content |
|---|---|
| `resultado.csv` | EAN, confidence, reasons, photo address, page and file |
| `revisao.html` | photos side by side with the data, for review |
| `imagens/<EAN>.jpg` | the chosen photo |
| `rejeitados.csv` | invalid codes, with the reason |
| `erros.csv` | searches that failed in this run |

| Confidence | Meaning |
|---|---|
| `alta` | the EAN appears in the title or in the image address, with no conflicting measure |
| `media` | the name matches and the EAN is on the page (text or address), or the measures match (with no measure to compare, the brand) |
| `baixa` | only the name, or only the EAN from the page, or no name to compare: needs review |
| `sem_foto` | nothing passed, or the search is still pending |

A photo with a dosage, weight, volume or count different from the product's is discarded.
A very elongated image (one side over 1.6 times the other) goes to `baixa`: in the real
test these were leaflet and article covers with a generic medicine photo. So do photos
whose address suggests a generic box (`tarja`, `mockup`, `sem-imagem`...) and the same
photo used for products with different names.

## Review and measure

Open `revisao.html`, fill the `revisao` column of `resultado.csv` with `certa` (right),
`errada` (wrong) or `duvida` (unsure) and run:

```
python -m ean_fotos medir --config path/config.toml
```

## Examples

- [Supermarket (Open Food Facts)](exemplos/supermercado/README.md): main one
- [Cosmetics and hygiene (Open Beauty Facts)](exemplos/cosmeticos/README.md)
- [Over-the-counter drugs (Brazilian CMED/Anvisa price list)](exemplos/sem-receita/README.md)
- [All medicines](exemplos/medicamentos/README.md): shows the limit of the method

## Real tests (30 Nov 2026)

All checks below were visual, on thumbnails, done by the AI assistant that wrote the code;
the owner's own review has not been done yet.

### Supermarket (60 products)

Open Food Facts, a subset of 19,582 products with a Brazilian barcode (789 or 790), name
and brand. 72 searches, 51 accepted photos (85%).

| What the photo shows | `alta` | `media` |
|---|---|---|
| The product's packaging | 36 | 8 |
| Unsure (variant not stated, or back of pack only) | 3 | 1 |
| Same product, another size | 1 | 0 |
| Another product | 2 | 0 |
| **Total** | **42** | **9** |

At high confidence, 86% right (36 of 42), or 93% if unsure ones count as right.

Of the 51 photos, 30 (all `alta`, 27 right) came from the Cosmos catalogue (Bluesoft),
which already links barcode to photo, and 4 (all `media`) from the Open Food Facts site
itself. The result leans on these two sources.

The subset picks well-filled records, so the numbers do not compare directly with the other
lists.

#### Without Cosmos

Same sample, dropping every Cosmos result before scoring (13 more searches):

| | With Cosmos | Without Cosmos |
|---|---|---|
| Products with a photo | 51 (85%) | 44 (73%) |
| Right photos out of 60 products | 44 | 34 |
| `alta` right | 36 of 42 (86%) | 20 of 25 (80%) |
| `alta` right, counting unsure | 93% | 92% |
| `media` right | 8 of 9 | 14 of 19 |

| What the photo shows, without Cosmos | `alta` | `media` |
|---|---|---|
| The product's packaging | 20 | 14 |
| Unsure | 3 | 3 |
| Same product, another size or variant | 2 | 1 |
| Another product | 0 | 1 |
| **Total** | **25** | **19** |

The method holds up without Cosmos, with lower coverage and more photos at `media`. 7
accepted photos still come from the Open Food Facts site, which was not blocked in this
measurement. The filter was a one-off experiment; the program has no option to block sites.

### Medicines

60 products sampled from each subset of the CMED list.

Over-the-counter (67 searches, 54 accepted photos, 90%):

| What the photo shows | `alta` | `media` |
|---|---|---|
| The product's packaging | 28 | 5 |
| Unsure (single unit, advert, label or maker uncertain) | 5 | 1 |
| Same product, another dose, size or flavour | 2 | 2 |
| Another product or another maker | 0 | 10 |
| Generic box | 1 | 0 |
| **Total** | **36** | **18** |

All medicines (99 searches, 33 accepted photos, 55%):

| What the photo shows | `alta` | `media` |
|---|---|---|
| The product's packaging | 4 | 2 |
| Another product or another presentation | 0 | 5 |
| Generic box or illustration | 8 | 14 |
| **Total** | **12** | **21** |

The target of 95% right at high confidence was **not reached** on any list. For medicines,
78% on the over-the-counter subset (28 of 36; 92% if unsure ones count as right). In the
all-medicines table the maker was not checked.

Before the rule required the EAN next to the photo, the over-the-counter subset had 52
`alta` photos with about 29 right (56%): the right page also carries photos of related
products.

### First image only

Taking the first image of the EAN search, unfiltered, gave the right packaging in 34 of 52
photos (65%) on the over-the-counter subset; with the name in the title, 31 of 42 (74%). On
5 EANs checked in Google Images, the first image was the same one Serper returned.

The program only uses this signal to prefer that photo among `media` ones and to raise it
from `baixa` to `media`. On the tested subset this barely changed the result (1 photo
swapped, both right). Giving it `alta` would add 4 right ones and 3 of another product.

Checking the maker by the title does not solve it: some stores have the right maker in the
title and another maker's photo.

For prescription drugs stores show a generic box (several cite the restriction in Anvisa
rule RDC 96/2008). The address filter catches only some of them.

### Cosmetics (60 products)

Open Beauty Facts, 82 searches, 43 accepted photos (72%).

| What the photo shows | `alta` | `media` |
|---|---|---|
| The product's packaging | 25 | 5 |
| Unsure (vague name, advert or uncertain size) | 7 | 2 |
| Same product, another size | 3 | 0 |
| Another product | 1 | 0 |
| **Total** | **36** | **7** |

At high confidence, 69% right (25 of 36), or 89% if unsure ones count as right. Compared
with over-the-counter drugs, there were fewer wrong photos at medium confidence but fewer
products with a photo (72% against 90%). Many unsure cases come from the list itself, which
does not say the variant or the size.

Of the 36 `alta` photos, 16 came from pages or images of the Cosmos catalogue (Bluesoft);
12 of them show the right product. Samples of 60 products are not enough to compare sources
precisely.

## Limits

- Serper quota is finite; check the balance in its dashboard.
- The photos belong to third parties. They are for local study; do not publish them without
  the right to.
- The score is based on text: nothing looks at the image content, only the manual review.

## Tests

```
python -m pytest
```

No test accesses the internet or spends quota.
