"""Tabelas do painel Power BI, tiradas dos mesmos dados do painel HTML (painel/index.html, gerado pelo 08).

Saída em powerbi/dados/: jogadores.csv, categorias.csv e clubes.csv. Como no painel HTML, só resultados do
modelo e posições relativas no grupo; sem estatísticas brutas e sem valor de mercado individual.
"""
import csv
import json
from pathlib import Path

AQUI = Path(__file__).parent
SAIDA = AQUI / "powerbi" / "dados"
SAIDA.mkdir(parents=True, exist_ok=True)

html = (AQUI / "painel" / "index.html").read_text(encoding="utf-8")
D = json.loads(html.split('<script id="dados" type="application/json">')[1].split("</script>")[0])
ORDEM = {p: i + 1 for i, p in enumerate(D["ordem"])}


def gravar(nome, linhas):
    with open(SAIDA / nome, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(nome, len(linhas))


def vazio(v):
    return "" if v is None else v


jog, cat = [], []
for j in D["jogadores"]:
    barato = j["ef"] and j["valorPct"] is not None and j["valorPct"] < 100
    acima = j.get("acima")
    jog.append({
        "id": j["id"], "jogador": f"{j['nome']} ({j['time']})", "nome": j["nome"], "time": j["time"],
        "serie": "Série " + j["serie"], "posicao": j["pos"], "ordem_posicao": ORDEM[j["pos"]], "grupo": j["grupo"],
        "nota": j["nota"], "nota_sem_pesos": j["livre"], "nota_leve": j["leve"], "cruzada": j["cruzada"],
        "posicao_no_grupo": j["rank"], "tamanho_grupo": j["n"],
        "eficiente": str(j["ef"]).lower(), "eficiente_sem_pesos": str(j["livre"] >= 0.9999).lower(),
        "barato": str(barato).lower(), "valor_pct_mediana": vazio(j["valorPct"]),
        "alem_da_fronteira": vazio(acima) if j["ef"] else "",
        "eixo_fronteira": (min(acima, 2) if acima is not None else 2) if j["ef"] else j["nota"],
        "criterio_decisivo": j.get("decisivo", ""),
        "situacao": "Eficiente e barato" if barato else "Eficiente" if j["ef"] else "Não eficiente",
    })
    for k, (nome, peso, pct) in enumerate(j["cats"]):
        cat.append({"id": j["id"], "categoria": nome, "ordem": k + 1, "peso": peso / 100, "percentil": pct})

clu = [{"clube": c["time"], "serie": "Série " + c["serie"], "colocacao": c["colocacao"], "pontos_por_jogo": c["pts"],
        "nota_media": c["nota"], "avaliados": c["avaliados"], "eficientes": c["eficientes"],
        "pct_eficientes": c["pct"] / 100, "receita_2025_mi": vazio(c["receita"]), "eficiencia_clube": vazio(c["ccr"]),
        "eficiencia_sem_receita": c["sem"], "eficiencia_modelo_artigo": vazio(c["art"]), "acima_esperado": vazio(c["acima"])} for c in D["clubes"]]

assert len(jog) == 739 and sum(r["eficiente"] == "true" for r in jog) == 102
assert sum(r["barato"] == "true" for r in jog) == 33
gravar("jogadores.csv", jog)
gravar("categorias.csv", cat)
gravar("clubes.csv", clu)
