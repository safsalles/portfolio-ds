# Trend Radar

*Read in: [Português](README.md)*

**What is Brazil searching for today, and how much of it is actually new?** Trend Radar combines trending Google searches and the most read pages on Portuguese Wikipedia into a single measure, and shows the result in a map that updates itself every day. It is for people who work with content, brands or campaigns and want to pick the topic of the day from data, not from a hunch.

**[Open the live dashboard](https://safsalles.github.io/trendzord/)** (in Portuguese) · **[See the code](https://github.com/safsalles/trendzord)**

> The project is live under the name **Trendzord** and has its own repository. This page only introduces it: code, data and tests are kept there.

![Map of the topics of 23/12/2026: each bubble is a topic, its size is the strength and its color is the theme](docs/painel-en.png)

*The screenshots were translated for this page; the dashboard itself is in Portuguese.*

## What it answers

| Question | Where to look | How |
| --- | --- | --- |
| What are the biggest topics of the day? | **Today** (Hoje) | Bubble map in 5 themes, which open into subthemes |
| What is growing right now? | **Rising** (Em alta) | Size becomes how many times the topic exceeded its own normal level |
| What lasted longer than a day? | **Week** (Semana) | Daily average over the last 7 days |
| What can I post about it? | **Ideas** (Ideias) | Content briefs for graphic design and data analysis, with format and material |
| What is trending in video? | **YouTube** | A separate page, with the original view counts |

## Big is not the same as new

On 23/12/2026 (day/month), the biggest topic was Christmas, with 254 points, 11 times its normal level. The new archbishop of São Paulo scored 52 points, far fewer, but that is 100 times the normal level. In an ordinary "most searched" list, Christmas would be far ahead. The **Rising** tab reverses the order and puts the archbishop at the center:

![Map of rising topics on 23/12/2026, with the new archbishop of São Paulo at the center](docs/em_alta-en.png)

## From topic to content brief

The **Ideas** tab turns whatever exceeded its normal level into a post suggestion: what to do, in which format and where to find the material. These are fixed rules, with no artificial intelligence, and the type of topic (movie, brand, tax, match) sets the angle. Deaths, crimes and illnesses do not become briefs whenever the rules can recognize them; they do appear in the side list, which only shows what is rising.

![Post ideas for graphic design on 23/12/2026, each one tied to a topic of the day](docs/ideias-en.png)

## How the measure works

- **100 points = the leader of a typical day.** That equals 200,000 Google searches or 19,338 Wikipedia views. There is no ceiling, so one day can be compared with another.
- **Each topic's normal level** is the page's 60-day median on Wikipedia. On Google, it comes from the growth Google reports.
- **Terms about the same topic become a single bubble**, so the same story does not show up several times.

## How it updates

GitHub Actions collects the data overnight, stores the original numbers in one file per day and publishes the pages on GitHub Pages. There is no server and no monthly cost.

## Limitations

- Google only reports the lower bound of a search range ("more than 100 thousand"), not the exact number.
- A topic that almost nobody reads on an ordinary day is compared with a floor of 100 views, so that something small does not look like an explosion. That is the archbishop's case: 100 times is the figure using the floor.
- The dataset started on 23/12/2026. Until it has 7 days, Week uses the days available.
- Themes and subthemes come from automatic rules and are wrong in some cases.
- YouTube's rules do not allow its numbers to be added to other sources, so it has a separate page.

The full list is in the [project README](https://github.com/safsalles/trendzord/blob/main/README.en.md#limitations).

**Tech:** Python (standard library only), JavaScript, GitHub Actions, GitHub Pages, pytest.
**Sources:** Google Trends (https://www.google.com/trends), Wikimedia Pageviews, Portuguese Wikipedia, Wikidata and YouTube.
