"""Eficiência dos clubes no Brasileirão 2026 (Séries A e B), no desenho do artigo de 2016.

Artigo: Salles, Almeida, da Hora e Erthal Júnior, "Mensuração da eficiência de clubes de futebol através do
DEA: estudo de caso com o Campeonato Brasileiro de 2016". CCR orientado a output; inputs jogos, valor do elenco
e orçamento; outputs vitórias, gols pró, gols contra (invertido) e pontos.

Primeiro confere que o dea.py reproduz a Tabela 2 do artigo (clubes/artigo_2016.csv). Depois roda 2026, uma
fronteira por série:
- ccr / bcc        inputs jogos, valor do elenco (FotMob) e receita 2025 (clubes/receitas_2025.csv)
- ccr_sem_receita  inputs jogos e valor do elenco, para os 40 clubes (inclui os 6 sem receita encontrada)

Entrada (dados-fotmob/consolidado): br40/jogos_br40.csv.gz, br40/clubes_eficiencia_2026.csv
Saída: br40/clubes_dea_2026.csv (local) e clubes/resultados_clubes_2026.csv (publicável: só resultados do
modelo, tabela do campeonato e receita pública).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import dea

AQUI = Path(__file__).parent
PASTA = Path(sys.argv[1] if len(sys.argv) > 1 else AQUI / "../../../dados-fotmob/consolidado")
LIGAS = {268: "Série A", 8814: "Série B"}
OUT = ["vitorias", "gols_pro", "gols_contra_inv", "pontos"]

# 1) o dea.py reproduz o artigo de 2016
art = pd.read_csv(AQUI / "clubes" / "artigo_2016.csv")
ef16, _ = dea.ccr(art[["jogos", "elenco", "orcamento"]].values, art[OUT].values)
assert np.allclose(ef16.round(2), art.ccr_artigo), "não reproduz o artigo de 2016"
corr16 = np.corrcoef(art.orcamento, art.pontos)[0, 1]
print(f"Artigo 2016 reproduzido: {int((ef16 > 0.9999).sum())} de 20 eficientes; corr orçamento x pontos {corr16:.2f}")

# 2) tabela do Brasileirão 2026 até a rodada coletada
j = pd.read_csv(PASTA / "br40" / "jogos_br40.csv.gz")
j = j[j.liga_id.isin(LIGAS) & (j.temporada.astype(str) == "2026") & j.encerrado & ~j.cancelado].copy()
j[["gm", "gv"]] = j.placar.str.split(" - ", expand=True).astype(int)
lados = pd.concat([
    pd.DataFrame({"time_id": j.mandante_id, "gp": j.gm, "gc": j.gv}),
    pd.DataFrame({"time_id": j.visitante_id, "gp": j.gv, "gc": j.gm}),
])
lados["v"] = (lados.gp > lados.gc).astype(int)
lados["pts"] = np.select([lados.gp > lados.gc, lados.gp == lados.gc], [3, 1], 0)
tab = lados.groupby("time_id").agg(jogos=("gp", "size"), vitorias=("v", "sum"), gols_pro=("gp", "sum"),
                                   gols_contra=("gc", "sum"), pontos=("pts", "sum")).reset_index()

cl = pd.read_csv(PASTA / "br40" / "clubes_eficiencia_2026.csv")
c = cl[["time_id", "time", "divisao_2026", "posicao", "valor_elenco", "nota_media", "pct_eficientes"]].merge(tab, on="time_id")
assert len(c) == 40
rec = pd.read_csv(AQUI / "clubes" / "receitas_2025.csv")
c = c.merge(rec[["clube", "receita_2025_mi"]], left_on="time", right_on="clube", how="left").drop(columns="clube")
assert c.receita_2025_mi.notna().sum() == 34, c[c.receita_2025_mi.isna()].time.tolist()

# gols contra: o artigo inverte (máximo do grupo menos o valor) para virar output "quanto maior melhor"
c["gols_contra_inv"] = c.groupby("divisao_2026").gols_contra.transform("max") - c.gols_contra

# 3) DEA por série
c["ccr"] = c["bcc"] = c["supereficiencia"] = c["ccr_sem_receita"] = np.nan
for serie, g in c.groupby("divisao_2026"):
    com = g[g.receita_2025_mi.notna()]
    X = com[["jogos", "valor_elenco", "receita_2025_mi"]].values
    Y = com[OUT].values
    c.loc[com.index, "ccr"] = dea.ccr(X, Y)[0]
    c.loc[com.index, "bcc"] = dea.bcc(X, Y)[0]
    c.loc[com.index, "supereficiencia"] = dea.supereficiencia(X, Y)
    c.loc[g.index, "ccr_sem_receita"] = dea.ccr(g[["jogos", "valor_elenco"]].values, g[OUT].values)[0]

c["eficiente"] = c.ccr > 0.9999
c["pontos_por_jogo"] = c.pontos / c.jogos

# 4) resumo
res = {"artigo_2016": {"eficientes": int((ef16 > 0.9999).sum()), "dmus": 20, "corr_orcamento_pontos": round(corr16, 2)}}
for serie, g in c.groupby("divisao_2026"):
    com = g[g.receita_2025_mi.notna()]
    res[serie] = {
        "clubes": len(g), "com_receita": len(com),
        "eficientes_ccr": int(com.eficiente.sum()), "eficientes_bcc": int((com.bcc > 0.9999).sum()),
        "eficientes_sem_receita": int((g.ccr_sem_receita > 0.9999).sum()),
        "corr_receita_ppj": round(np.corrcoef(com.receita_2025_mi, com.pontos_por_jogo)[0, 1], 2),
        "corr_valor_ppj": round(np.corrcoef(np.log(g.valor_elenco), g.pontos_por_jogo)[0, 1], 2),
        "spearman_ccr_nota_jogadores": round(com.ccr.corr(com.nota_media, method="spearman"), 2),
        "spearman_ccr_posicao": round(com.ccr.corr(com.posicao, method="spearman"), 2),
    }
print(json.dumps(res, ensure_ascii=False, indent=1))

c.to_csv(PASTA / "br40" / "clubes_dea_2026.csv", index=False)
pub = c.sort_values(["divisao_2026", "posicao"])[[
    "time", "divisao_2026", "posicao", "jogos", "pontos", "receita_2025_mi", "ccr", "bcc", "supereficiencia",
    "ccr_sem_receita", "nota_media"]].rename(columns={"time": "clube", "divisao_2026": "serie",
                                                     "nota_media": "nota_media_jogadores"})
pub.round(3).to_csv(AQUI / "clubes" / "resultados_clubes_2026.csv", index=False)
(AQUI / "clubes" / "resumo_clubes_2026.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
with pd.option_context("display.width", 200):
    print(pub.round(2).to_string(index=False))
