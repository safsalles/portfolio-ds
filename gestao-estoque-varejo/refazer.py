"""Refaz tudo do zero: baixa o M5 (se faltar), simula, classifica e exporta os CSV do painel."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from baixar_m5 import baixar  # noqa: E402
from ruptura.cadastro import criar_cadastro  # noqa: E402
from ruptura.carga import carregar  # noqa: E402
from ruptura.classificador import classificar  # noqa: E402
from ruptura.config import Config  # noqa: E402
from ruptura.estado import Causa  # noqa: E402
from ruptura.estoque_ideal import curva_abc, estoque_ideal  # noqa: E402
from ruptura.exportar import exportar  # noqa: E402
from ruptura.fornecedores import prazo_medio  # noqa: E402
from ruptura.metricas import ruptura_total, zeradas  # noqa: E402
from ruptura.simulacao import simular  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "powerbi" / "dados"


def main(saida: Path = SAIDA, cfg: Config = Config()) -> dict:
    raw = baixar()
    d = carregar(raw)
    cad = criar_cadastro(d, cfg)
    curva = curva_abc(d, cfg.hoje)
    ideal = estoque_ideal(d, cad, curva, cfg.hoje, cfg)
    res = simular(d, cad, ideal, cfg)
    cls = classificar(res.estado)
    ind = exportar(res, d, cad, curva, cls, saida, cfg)

    e, causa = res.estado, cls[0]
    zer = zeradas(e)
    resumo = {
        "dia": str(d.datas[res.dia_final]),
        "series_ativas": int(e.ativo.sum()),
        "series_zeradas": int(zer.sum()),
        "ruptura_loja_produto_pct": round(100 * zer.sum() / e.ativo.sum(), 2),
        "ruptura_total_pct": round(100 * ruptura_total(e), 2),
        "causas_pct": {c.name: round(100 * (causa == c).sum() / zer.sum(), 1) for c in Causa if c},
        "ruptura_por_regiao_pct": {r: round(100 * (zer & (res.regiao == i)).sum() / (e.ativo & (res.regiao == i)).sum(), 2)
                                   for i, r in enumerate(res.regioes)},
        "prazo_medio_fornecedores": [round(float(x), 1) for x in prazo_medio(res.entregas, cad.prazo_verdadeiro)],
    }
    resumo.update(_resumo_estoque(res, d, cad, ind, cfg))
    return resumo


def _resumo_estoque(res, d, cad, ind, cfg) -> dict:
    """Números de perda, ruptura de venda, transferências e gestão de estoque (os mesmos do painel)."""
    e = res.estado
    com_estoque = e.ativo & (e.estoque_loja_un > 0)
    tr = ind["transferencias"]
    # curva do grupo: % da venda (90 dias) e % do valor do estoque (lojas + CD, a custo) dos produtos A
    fat = ind["venda_90d_p"]
    a = np.array([ind["curva_grupo"][p] == "A" for p in res.produtos])
    valor = ind["valor_custo_p"]
    antes = ~np.isnan(ind["ddv_p"]) & (np.nan_to_num(ind["ddv_p"], nan=np.inf) < ind["pagamento_p"])
    faixa = ind["faixa"][com_estoque]           # zerado é ruptura e fica de fora das faixas
    foods = d.cat_id == "FOODS"
    return {
        "perda_ate_hoje": round(float(ind["perda_ate_hoje"].sum())),
        "perda_projetada": round(float(ind["perda_projetada"].sum())),
        "ruptura_venda_itens": int(ind["ruptura_venda"].sum()),
        "ruptura_venda_pct": round(100 * ind["ruptura_venda"].sum() / com_estoque.sum(), 2),
        "transferencias": len(tr),
        "caixas_transferidas": int(sum(x["caixas"] for x in tr)),
        "perda_evitada": round(sum(x["perda_evitada"] for x in tr)),
        "pct_venda_curva_A": round(100 * fat[a].sum() / fat.sum(), 1),
        "pct_valor_curva_A": round(100 * valor[a].sum() / valor.sum(), 1),
        "pct_valor_vende_antes_pagar": round(100 * valor[antes].sum() / valor.sum(), 1),
        "itens_abaixo_pct": round(100 * (faixa == "abaixo").mean(), 1),
        "itens_acima_pct": round(100 * (faixa == "acima").mean(), 1),
        "valor_acima_ideal": round(float(ind["valor_acima"].sum())),
        "valor_estoque": round(float(valor.sum())),
        "produtos_dsd_pct": round(100 * len(set(d.item_id[cad.dsd])) / len(set(d.item_id[foods])), 1),
    }


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
