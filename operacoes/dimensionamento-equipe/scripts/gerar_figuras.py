"""Gera as figuras do README a partir de results/ (sem recalcular nada)."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))
TZ = "America/New_York"
OUT = ROOT / "docs"

cmp_ = pd.read_parquet(ROOT / "results" / "previsto_realizado.parquet")
wk = cmp_.set_index("hour").loc["2025-06-02":"2025-06-08"]
plan = pd.read_parquet(ROOT / "results" / "plano_pessoas.parquet")
loc = plan["hour"].dt.tz_convert(TZ)
wd = plan[loc.dt.day_of_week < 5].groupby(["scenario", loc[loc.dt.day_of_week < 5].dt.hour])["agents_scheduled"].mean().unstack(0)
c = pd.DataFrame(R["simulation"]["casos"])

# Ajuste das distribuições ao tempo de atendimento real (Technion), a partir de results.json
sys.path.insert(0, str(ROOT))
from app import logic  # noqa: E402
from src.distributions import DistSpec  # noqa: E402

defaults = logic.load_defaults(ROOT)
lognorm = next(x for x in defaults["fits"] if x["name"] == "lognormal")


def gerar(en):
    """As quatro figuras num idioma: português em docs/, inglês em docs/en/."""
    def tx(pt, ing):
        return ing if en else pt

    out = OUT / "en" if en else OUT
    out.mkdir(exist_ok=True)

    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.plot(wk.index, wk["actual"], label=tx("realizado", "actual"))
    ax.plot(wk.index, wk["forecast"], label=tx("previsto", "forecast"))
    ax.set_title(tx("Chamadas por hora, uma semana do ano de teste", "Calls per hour, one week of the test year"))
    ax.legend(); fig.tight_layout(); fig.savefig(out / "previsto_realizado.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 3.6))
    wd.plot(ax=ax)
    ax.legend(title=tx("meta", "target"))
    ax.set_title(tx("Pessoas escaladas por hora do dia (dias úteis)", "Scheduled staff by hour of day (weekdays)"))
    ax.set_xlabel(tx("hora", "hour")); ax.set_ylabel(tx("pessoas", "people"))
    fig.tight_layout(); fig.savefig(out / "pessoas_por_hora.png", dpi=130); plt.close(fig)

    x, w = range(len(c)), 0.27
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.bar([i - w for i in x], c["erlang"], w, label="Erlang C")
    ax.bar(list(x), c["sim_exp"], w, label=tx("simulação exponencial", "exponential simulation"))
    ax.bar([i + w for i in x], c["sim_lognormal"], w, label=tx("simulação lognormal", "lognormal simulation"))
    horas_en = {"pico": "peak", "mediana": "median", "vale": "valley"}
    ax.set_xticks(list(x), [tx(h, horas_en[h]) + " " + m for h, m in zip(c["hora"], c["cenario"])]); ax.set_ylim(0.7, 1.08)
    ax.legend(loc="upper center", ncol=3, frameon=False)
    ax.set_ylabel(tx("nível de serviço", "service level"))
    ax.text(0.01, 0.94, tx("eixo a partir de 0,70", "axis starts at 0.70"), transform=ax.transAxes, fontsize=8, color="gray")
    if not en:
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    ax.set_title(tx("Nível de serviço: Erlang C × simulação", "Service level: Erlang C vs simulation"))
    fig.tight_layout(); fig.savefig(out / "simulacao_erlang.png", dpi=130); plt.close(fig)

    curvas = [(f"{f['rank']}. {f['name']}", DistSpec(f["name"], f["params"])) for f in defaults["fits"][:3]]
    curvas.append((f"{lognorm['rank']}. lognormal " + tx("(melhor erro quadrático)", "(best squared error)"),
                   DistSpec("lognormal", lognorm["params"])))
    fig = logic.plot_fits(defaults["service_values"], curvas)
    ax = fig.axes[0]
    ax.set_title(tx("Atendimento real (Technion) e ajustes", "Real service time (Technion) and fits"))
    ax.set_xlabel(tx("segundos", "seconds")); ax.set_ylabel(tx("densidade", "density"))
    if not en:
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.3f}".replace(".", ","))
    ax.legend([tx("dados", "data") if t.get_text().startswith("dados") else t.get_text() for t in ax.get_legend().get_texts()])
    fig.tight_layout()
    fig.savefig(out / "atendimento_ajuste.png", dpi=130)


for en in (False, True):
    gerar(en)
print("figuras ok")
