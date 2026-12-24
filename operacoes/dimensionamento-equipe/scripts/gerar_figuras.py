"""Gera as figuras do README a partir de results/ (sem recalcular nada)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "auxiliar"))
import estilo_graficos as eg  # noqa: E402

R = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))
TZ = "America/New_York"
OUT = ROOT / "docs"

cmp_ = pd.read_parquet(ROOT / "results" / "previsto_realizado.parquet")
wk = cmp_.set_index("hour").tz_convert(TZ).loc["2025-06-02":"2025-06-08"]
plan = pd.read_parquet(ROOT / "results" / "plano_pessoas.parquet")
loc = plan["hour"].dt.tz_convert(TZ)
wd = plan[loc.dt.day_of_week < 5].groupby(["scenario", loc[loc.dt.day_of_week < 5].dt.hour])["agents_scheduled"].mean().unstack(0)
c = pd.DataFrame(R["simulation"]["casos"])

# Ajuste das distribuições ao tempo de atendimento real (Technion), a partir de results.json
sys.path.insert(0, str(ROOT))
from app import logic  # noqa: E402
from src.distributions import DistSpec, spec_pdf  # noqa: E402

defaults = logic.load_defaults(ROOT)
CORTE_S = 600  # depois disso quase não há atendimento, e a cauda achataria o gráfico


def gerar(en):
    """As quatro figuras num idioma: português em docs/, inglês em docs/en/."""
    def tx(pt, ing):
        return ing if en else pt

    out = OUT / "en" if en else OUT
    out.mkdir(exist_ok=True)

    # 1. previsto x realizado
    fig, ax = eg.figura(tx("A previsão acompanha o ritmo de cada dia", "The forecast follows each day's rhythm"),
                        tx("Chamadas por hora em uma semana do ano de teste (2 a 8 de junho de 2025)",
                           "Calls per hour in one week of the test year (June 2 to 8, 2025)"))
    ax.plot(wk.index, wk["actual"], color=eg.NEUTRO, linewidth=2.4)
    ax.plot(wk.index, wk["forecast"], color=eg.DESTAQUE, linewidth=1.6)
    dias = pd.date_range(wk.index.min().normalize(), periods=7, freq="D")
    nomes = tx(["seg", "ter", "qua", "qui", "sex", "sáb", "dom"], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    ax.set_xticks(dias + pd.Timedelta(hours=12), nomes)
    for d in dias[1:]:
        ax.axvline(d, color=eg.LINHA, linewidth=0.8)
    ax.set_xlim(wk.index.min(), wk.index.max())
    ax.set_ylim(0)
    eg.grade(ax)
    fig.text(0.96, 0.84, tx("previsto", "forecast"), color=eg.DESTAQUE, ha="right", weight="bold")
    fig.text(0.88, 0.84, tx("realizado", "actual"), color=eg.FRACO, ha="right", weight="bold")
    eg.salvar(fig, out / "previsto_realizado.png")

    # 2. pessoas por hora, só na meta 80/20 (a de 90/30 quase se sobrepõe)
    s = wd["80/20"]
    fig, ax = eg.figura(tx("A equipe da madrugada é uma fração da equipe da manhã",
                           "The overnight team is a fraction of the morning team"),
                        tx("Pessoas escaladas por hora do dia: média dos dias úteis, meta 80/20, com folga",
                           "People scheduled by hour of day: weekday average, 80/20 target, with shrinkage"))
    picos = {int(s.idxmin()), int(s.idxmax())}
    ax.bar(s.index, s, width=0.72, color=[eg.DESTAQUE if h in picos else eg.NEUTRO for h in s.index])
    for h in picos:
        ax.text(h, s[h] + 0.8, f"{s[h]:.0f}", ha="center", fontsize=15, weight="bold")
    horas = range(0, 24, 3)
    ax.set_xticks(horas, [f"{h}h" if not en else ("12 am" if h == 0 else "12 pm" if h == 12 else f"{h % 12} {'am' if h < 12 else 'pm'}")
                          for h in horas])
    ax.set_yticks([])
    eg.salvar(fig, out / "pessoas_por_hora.png")

    # 3. diferença da simulação para o Erlang C, com a tolerância declarada
    tol = R["simulation"]["tolerancia"] * 100
    fig, ax = eg.figura(tx("A simulação confirma a conta de Erlang C", "The simulation confirms the Erlang C figures"),
                        tx("Nível de serviço simulado menos o do Erlang C, em pontos percentuais",
                           "Simulated service level minus Erlang C's, in percentage points"),
                        esquerda=0.23, base=0.17, topo=0.74)
    y = np.arange(len(c))[::-1]
    ax.axvspan(-tol, tol, color="#f4f2ee", zorder=0)
    ax.axvline(0, color=eg.FRACO, linewidth=1)
    for col, cor in (("sim_exp", eg.NEUTRO), ("sim_lognormal", eg.DESTAQUE)):
        ax.scatter((c[col] - c["erlang"]) * 100, y, s=95, color=cor, edgecolor="white", linewidth=1.5, zorder=3)
    nome = {"pico": tx("Hora de pico", "Peak hour"), "mediana": tx("Hora mediana", "Median hour"),
            "vale": tx("Hora mais calma", "Quietest hour")}
    ax.set_yticks(y, [f"{nome[h]}, {tx('meta', 'target')} {m}" for h, m in zip(c["hora"], c["cenario"])])
    ax.tick_params(axis="y", labelcolor=eg.TEXTO)
    ax.set_xlim(-tol * 1.25, tol * 1.25)
    ax.set_ylim(-0.6, len(c) - 0.4)
    ax.set_xticks([-2, -1, 0, 1, 2], ["-2", "-1", tx("igual", "equal"), "+1", "+2"])
    ax.text(tol - 0.04, -0.45, tx("faixa de tolerância: 2 pontos", "tolerance band: 2 points"), ha="right",
            color=eg.FRACO, fontsize=10)
    fig.text(0.02, 0.77, "●", color=eg.NEUTRO, fontsize=12)
    fig.text(0.042, 0.773, tx("atendimento exponencial (a hipótese do Erlang C)",
                              "exponential service time (Erlang C's assumption)"), color=eg.FRACO)
    fig.text(0.44, 0.77, "●", color=eg.DESTAQUE, fontsize=12)
    fig.text(0.462, 0.773, tx("atendimento mais irregular (lognormal)", "less regular service time (lognormal)"),
             color=eg.FRACO)
    eg.salvar(fig, out / "simulacao_erlang.png")

    # 4. tempo de atendimento real e a distribuição escolhida (a de melhor AIC)
    v = np.asarray(defaults["service_values"], dtype=float)
    melhor = defaults["fits"][0]
    fig, ax = eg.figura(tx("Metade dos atendimentos acaba em menos de 2 minutos", "Half of the calls end in under 2 minutes"),
                        tx("Tempo real de atendimento (Technion) e a distribuição que melhor se ajusta a ele",
                           "Real service time (Technion) and the distribution that fits it best"))
    assert np.median(v) < 120
    faixas = np.arange(0, CORTE_S + 1, 20)
    ax.hist(v, bins=faixas, weights=np.full(len(v), 100 / len(v)), color=eg.LINHA, edgecolor="white", linewidth=1.2)
    xs = np.linspace(2, CORTE_S, 400)
    ax.plot(xs, spec_pdf(DistSpec(melhor["name"], melhor["params"]))(xs) * 20 * 100, color=eg.DESTAQUE, linewidth=2)
    ax.text(150, 7.4, tx(f"{melhor['name'].capitalize()}, a de melhor AIC", f"{melhor['name'].capitalize()}, the best AIC"),
            color=eg.DESTAQUE, weight="bold")
    ax.set_xticks(range(0, CORTE_S + 1, 60), [str(m) for m in range(CORTE_S // 60 + 1)])
    ax.set_xlim(0, CORTE_S)
    ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    eg.grade(ax)
    acima = (v > CORTE_S).mean() * 100
    ax.set_xlabel(tx(f"minutos ({eg.br(acima, 1)}% dos atendimentos passam de 10 minutos e ficam fora do gráfico)",
                     f"minutes ({eg.br(acima, 1, True)}% of calls last over 10 minutes and fall outside the chart)"))
    eg.salvar(fig, out / "atendimento_ajuste.png")


if __name__ == "__main__":
    for en in (False, True):
        gerar(en)
    print("figuras ok")
