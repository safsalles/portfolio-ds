# Dashboard Brand Kit

*Read in: [Português](README.md)*

Brand system for the **fictional companies** used in this portfolio's dashboards. Every company is called **Vasco** plus its line of business (Vasco Mercados = supermarkets, Vasco Logística = logistics…) and uses the same logo: only the center symbol changes.

![Vasco Mercados banner](saida/mercados/banner-1920.png)

> **Fictional company.** The brand is a tribute to the colors and diagonal sash of Vasco da Gama, a Brazilian football club, with no link to the club: it uses no crest, no cross and not the club's name. Each dashboard's data comes from public datasets, cited in the project itself.

## The logo

| Default | Vasco Mercados | Vasco Logística |
| :---: | :---: | :---: |
| <img src="saida/padrao/logo-512.png" width="160"> | <img src="saida/mercados/logo-512.png" width="160"> | <img src="saida/logistica/logo-512.png" width="160"> |
| base for every company | shopping cart | truck (example) |

**Construction** (square of side 100):

- Black background `#111111`.
- White sash from the top-right to the bottom-left corner, at **60° from horizontal** (the same angle as the sash on Vasco's shirt, measured at 60.5°), with a **horizontal width of 44**.
- Red symbol `#D62828` in the center, automatically fitted into a 60 × 60 area, with a black outline of 3 that separates it from the sash.
- A white border of 5 inside and a black hairline of 2 outside: on dark backgrounds the white border makes the square stand out; on light backgrounds the black hairline keeps its shape.

**Name:** "VASCO" in Segoe UI Bold and, below it, the line of business in smaller, light gray, spaced capitals.

## Colors

| Use | Color |
| --- | --- |
| Black (banner, main series) | `#111111` |
| White (sash, cards) | `#FFFFFF` |
| Red (the only accent: symbol, hairline, current page, what the chart's sentence says) | `#D62828` |
| Page background | `#F2F2F2` |
| Card border | `#E0E0E0` |
| Light gray (context, "no evidence") | `#BDBDBD` |
| Gray (secondary categories) | `#6C757D` |
| Secondary text | `#495057` |

In charts, red marks **one** thing and everything else stays black and gray. The combination passed the color-blindness check (minimum separation between red and black: ΔE 28.7; the acceptable minimum is 8). Light gray has low contrast against the background, so it always comes with a value label.

## In Power BI

- **Banner** (`banner-1920.png`, 1920 × 108): black strip with logo, name and red hairline; the right side is left free for the page navigator.
- **Theme** (`Vasco<Ramo>.json`): colors, page background, white cards with rounded borders, titles and tables with a black header.
- Every page shows the "fictional company" notice and the data source.

Example in use: [pricing-olist](../../varejo/pricing-olist/README.en.md).

## Do and don't

- **Do:** change the line of business and the symbol; use the logo on light or dark backgrounds; use the banner on top of portfolio dashboards and documents.
- **Don't:** crest, cross or the club's name; any accent color other than red; stretch or rotate the logo; change the sash angle; use the brand without the fictional-company notice.

## How to create a new line of business

1. Draw the symbol in `marca/simbolos.py` with lines and circles in a 0–100 square (it is centered and resized automatically).
2. In the `marca-vasco` folder, run:

```
pip install -r requirements.txt
py gerar_marca.py --ramo Logística --simbolo caminhao
py -m pytest tests -q
```

Files go to `saida/<ramo>/`: `logo.svg`, `logo-512.png`, `banner-1920.png` and `Vasco<Ramo>.json`. For the default logo: `py gerar_marca.py --padrao --pasta saida/padrao`.

## Structure

```
marca/          colors, symbols and drawing (logo, banner, Power BI theme)
gerar_marca.py  generates one company's files
tests/          sash angle, borders, centered symbol, banner, theme
saida/          generated files (default, mercados, logistica)
```
