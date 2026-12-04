"""Eficiência dos clubes no Brasileirão 2026 (Séries A e B), no desenho do artigo de 2016.

Artigo: Salles, Almeida, da Hora e Erthal Júnior, "Mensuração da eficiência de clubes de futebol através do
DEA: estudo de caso com o Campeonato Brasileiro de 2016". CCR orientado a output; inputs jogos, valor do elenco
e orçamento; outputs vitórias, gols pró, gols contra (invertido) e pontos.

Primeiro confere que o dea.py reproduz a Tabela 2 do artigo (clubes/artigo_2016.csv). Depois roda 2026, uma
fronteira por série:
- ccr_artigo       modelo do artigo: jogos, valor do elenco (FotMob) e receita 2025, tudo linear (quase todos eficientes)
- ccr              modelo ajustado: entradas em log, saídas por jogo, pesos restritos (50% pontos, 25% ataque,
                   25% defesa); é a nota exibida
- ccr_livre        mesmo modelo sem a restrição de pesos
- ccr_sem_receita  modelo ajustado só com o valor do elenco, para os 40 clubes (inclui os 6 sem receita)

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

# 2) tabela final do Brasileirão 2026 (38 rodadas nas duas séries; clubes/tabela_final_2026.csv, ver fonte no README).
# A Série B bate exatamente com as partidas coletadas (38 jogos por clube); a Série A foi fechada por essa tabela.
fin = pd.read_csv(AQUI / "clubes" / "tabela_final_2026.csv")
assert (fin.jogos == 38).all() and ((3 * fin.vitorias + fin.empates) == fin.pontos).all()
tab = fin.rename(columns={"clube": "time"})[["time", "jogos", "vitorias", "gols_pro", "gols_contra", "pontos"]]

cl = pd.read_csv(PASTA / "br40" / "clubes_eficiencia_2026.csv")
c = cl[["time_id", "time", "divisao_2026", "valor_elenco", "nota_media", "pct_eficientes"]].merge(tab, on="time")
assert len(c) == 40
c["posicao"] = c.merge(fin[["clube", "posicao"]], left_on="time", right_on="clube").posicao.values
rec = pd.read_csv(AQUI / "clubes" / "receitas_2025.csv")
c = c.merge(rec[["clube", "receita_2025_mi"]], left_on="time", right_on="clube", how="left").drop(columns="clube")
assert c.receita_2025_mi.notna().sum() == 34, c[c.receita_2025_mi.isna()].time.tolist()

# 3) DEA por série. Dois modelos:
# - modelo do artigo (ccr_artigo): jogos, elenco e receita lineares; vitórias, gols pró, gols contra invertido e pontos.
#   Quase todos ficam na fronteira: "jogos" é praticamente igual para todos, o CCR trata dinheiro como se pontos
#   crescessem em proporção a ele (um clube 25x mais rico teria de fazer 25x mais pontos) e as quatro saídas
#   repetem a mesma informação (pontos já contam vitórias).
# - modelo ajustado (ccr), com as mesmas escolhas do modelo de jogadores: entradas em log (retorno decrescente do
#   dinheiro), saídas por jogo (a Série A está incompleta) e sem "jogos", saídas sem redundância (pontos, gols
#   pró e gols sofridos invertidos) e restrição de pesos: pontos respondem por 50% da nota, ataque por 25% e
#   defesa por 25%. Os pesos 50/25/25 são escolha do autor (pontos é o critério de classificação do campeonato).
GRUPOS = [([2], .5), ([0], .25), ([1], .25)]
SAIDAS_JOGO = ["gols_pro_jogo", "gols_contra_inv_jogo", "pontos_por_jogo"]
c["pontos_por_jogo"] = c.pontos / c.jogos
c["gols_pro_jogo"] = c.gols_pro / c.jogos
gcj = c.gols_contra / c.jogos
c["gols_contra_inv_jogo"] = c.groupby("divisao_2026").gols_contra.transform(lambda s: 0) +     (gcj.groupby(c.divisao_2026).transform("max") + 0.01 - gcj)
c["gols_contra_inv"] = c.groupby("divisao_2026").gols_contra.transform("max") - c.gols_contra
c["ccr_artigo"] = c["ccr"] = c["ccr_livre"] = c["ccr_sem_receita"] = np.nan
for serie, g in c.groupby("divisao_2026"):
    com = g[g.receita_2025_mi.notna()]
    c.loc[com.index, "ccr_artigo"] = dea.ccr(com[["jogos", "valor_elenco", "receita_2025_mi"]].values, com[OUT].values)[0]
    X = np.log(com[["valor_elenco", "receita_2025_mi"]].values)
    Y = com[SAIDAS_JOGO].values
    c.loc[com.index, "ccr"] = dea.ccr_restrito(X, Y, GRUPOS)[0]
    c.loc[com.index, "ccr_livre"] = dea.ccr(X, Y)[0]
    c.loc[g.index, "ccr_sem_receita"] = dea.ccr_restrito(np.log(g[["valor_elenco"]].values), g[SAIDAS_JOGO].values, GRUPOS)[0]

# 3b) pontos por jogo acima do esperado pelo dinheiro: regressão (mínimos quadrados) dos pontos por jogo no
# log do valor do elenco e da receita, uma por série; a medida é o resíduo. Não depende de método de otimização e
# responde direto "quanto o clube fez além do que o dinheiro prevê". Sem receita: só com o valor do elenco.
def _residuo(g, cols):
    A = np.c_[np.ones(len(g)), np.log(g[cols].values)]
    y = g.pontos_por_jogo.values
    beta = np.linalg.lstsq(A, y, rcond=None)[0]
    res = y - A @ beta
    return res, 1 - res.var() / y.var()

c["pontos_por_jogo"] = c.pontos / c.jogos
c["acima_esperado"] = c["acima_esperado_valor"] = np.nan
r2 = {}
for serie, g in c.groupby("divisao_2026"):
    com = g[g.receita_2025_mi.notna()]
    res, r2c = _residuo(com, ["valor_elenco", "receita_2025_mi"])
    c.loc[com.index, "acima_esperado"] = res
    res, r2v = _residuo(g, ["valor_elenco"])
    c.loc[g.index, "acima_esperado_valor"] = res
    r2[serie] = (r2c, r2v)

c["eficiente"] = c.ccr > 0.9999
c["pontos_por_jogo"] = c.pontos / c.jogos

# 4) resumo
res = {"artigo_2016": {"eficientes": int((ef16 > 0.9999).sum()), "dmus": 20, "corr_orcamento_pontos": round(corr16, 2)}}
for serie, g in c.groupby("divisao_2026"):
    com = g[g.receita_2025_mi.notna()]
    res[serie] = {
        "clubes": len(g), "com_receita": len(com),
        "eficientes_modelo_artigo": int((com.ccr_artigo > 0.9999).sum()),
        "eficientes_ajustado": int(com.eficiente.sum()),
        "eficientes_ajustado_sem_restricao": int((com.ccr_livre > 0.9999).sum()),
        "nota_mediana_ajustado": round(float(com.ccr.median()), 2),
        "corr_receita_ppj": round(np.corrcoef(com.receita_2025_mi, com.pontos_por_jogo)[0, 1], 2),
        "spearman_nota_clube_posicao": round(com.ccr.corr(com.posicao, method="spearman"), 2),
        "r2_pontos_dinheiro": round(r2[serie][0], 2),
        "spearman_acima_esperado_posicao": round(com.acima_esperado.corr(com.posicao, method="spearman"), 2),
        "spearman_acima_esperado_receita": round(com.acima_esperado.corr(com.receita_2025_mi, method="spearman"), 2),
        "spearman_acima_esperado_nota_jogadores": round(com.acima_esperado.corr(com.nota_media, method="spearman"), 2),
        "spearman_nota_clube_nota_jogadores": round(com.ccr.corr(com.nota_media, method="spearman"), 2),
    }
print(json.dumps(res, ensure_ascii=False, indent=1))

c.to_csv(PASTA / "br40" / "clubes_dea_2026.csv", index=False)
pub = c.sort_values(["divisao_2026", "posicao"])[[
    "time", "divisao_2026", "posicao", "jogos", "pontos", "receita_2025_mi", "ccr", "ccr_livre", "ccr_artigo",
    "ccr_sem_receita", "acima_esperado", "acima_esperado_valor", "nota_media"]].rename(columns={"time": "clube", "divisao_2026": "serie",
                                                     "nota_media": "nota_media_jogadores"})
pub.round(3).to_csv(AQUI / "clubes" / "resultados_clubes_2026.csv", index=False)
(AQUI / "clubes" / "resumo_clubes_2026.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
with pd.option_context("display.width", 200):
    print(pub.round(2).to_string(index=False))
