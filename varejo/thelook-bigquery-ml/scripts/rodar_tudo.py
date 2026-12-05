"""Refaz o projeto inteiro: SQL 01-06 no BigQuery, CSVs em resultados/ e resultados.json.

Uso:  BQ_PROJECT=<seu-projeto> python scripts/rodar_tudo.py [--so-resultados]
  --so-resultados  pula os SQL e só reexporta CSVs e json (as tabelas já existem).
"""
import json
import os
import sys
from pathlib import Path

from google.cloud import bigquery

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exportar import exportar  # noqa: E402
from rodar import RAIZ, rodar  # noqa: E402

CONSULTAS = {
    "base": """SELECT COUNT(*) AS itens, COUNT(DISTINCT order_id) AS pedidos, COUNT(DISTINCT user_id) AS clientes,
        MIN(DATE(created_at)) AS primeiro_dia, MAX(DATE(created_at)) AS ultimo_dia FROM `{P}.order_items`""",
    "status": "SELECT status, itens, pct FROM `{P}.exp_status_itens` ORDER BY status",
    "rfm_base": "SELECT COUNT(*) AS clientes FROM `{P}.rfm_base`",
    "rfm_k": "SELECT k, davies_bouldin_index AS db, mean_squared_distance AS mse FROM `{P}.rfm_selecao_k` ORDER BY k",
    "rfm_perfil": """SELECT segmento, clientes, recencia_media, frequencia_media, monetario_medio,
        receita_total / SUM(receita_total) OVER () AS participacao_receita FROM `{P}.rfm_perfil` ORDER BY monetario_medio DESC""",
    "recompra_base": """SELECT conjunto, COUNT(*) AS linhas, COUNT(DISTINCT user_id) AS clientes, AVG(recomprou_90d) AS taxa
        FROM `{P}.recompra_features` GROUP BY conjunto ORDER BY conjunto""",
    "recompra_metricas": "SELECT modelo, roc_auc, precision, recall, log_loss FROM `{P}.recompra_metricas` ORDER BY modelo",
    "recompra_lift": "SELECT decil, taxa, lift, captura_acumulada FROM `{P}.recompra_lift` ORDER BY decil",
    "recompra_importancia": "SELECT feature, ganho FROM `{P}.recompra_importancia` ORDER BY ganho DESC LIMIT 5",
    "recompra_scores": "SELECT COUNT(*) AS clientes, AVG(prob_recompra_90d) AS prob_media, COUNTIF(prob_recompra_90d >= 0.15) AS acima_15pct FROM `{P}.recompra_scores`",
    "previsao_erro": "SELECT categoria, wape_arima, wape_ingenuo FROM `{P}.previsao_erro` ORDER BY receita_periodo DESC",
}


def _limpa(v):
    if isinstance(v, float):
        return round(v, 6)
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return v


def coletar() -> dict:
    proj = os.environ["BQ_PROJECT"]
    client = bigquery.Client(project=proj)
    out = {}
    for nome, sql in CONSULTAS.items():
        linhas = [{k: _limpa(v) for k, v in dict(r).items()}
                  for r in client.query(sql.format(P=f"{proj}.thelook_ml")).result()]
        out[nome] = linhas
    erro = out["previsao_erro"]
    out["previsao_resumo"] = {
        "series": len(erro),
        "arima_vence": sum(1 for e in erro if e["wape_arima"] < e["wape_ingenuo"]),
    }
    return out


def main(argv: list[str]) -> None:
    if "--so-resultados" not in argv:
        rodar([])
    exportar()
    dados = coletar()
    (RAIZ / "resultados" / "resultados.json").write_text(
        json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    print("resultados.json gravado")


if __name__ == "__main__":
    main(sys.argv[1:])
