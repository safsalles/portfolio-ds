"""Roda a análise inteira a partir dos CSVs brutos do M5 e grava os resultados.

Uso, na pasta do projeto:  py src/rodar_tudo.py            (grava em data/)
                           py src/rodar_tudo.py <pasta>    (grava em outra pasta, para conferir)

Gera painel_mensal.csv, previsao_backtest.csv, previsao_avaliacao.csv,
previsao_por_departamento.csv, previsao_ml_backtest.csv, ciclo_replay.csv, ciclo_proximos_meses.csv, elasticidades.csv, otb_backtest.csv, otb_sensibilidade.csv,
otb_plano.csv e resultados.json.
Todo número do README sai de resultados.json (um teste confere).
"""
import json
import sys
from pathlib import Path

import carga
import ciclo
import elasticidade
import ml
import otb
import previsao

PROJ = Path(__file__).resolve().parent.parent


def rodar(saida: Path, raw: Path | None = None) -> dict:
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    raw = Path(raw) if raw else carga.localizar_raw()

    diario = carga.diario_por_departamento(raw)
    painel = carga.mensal(diario)
    painel.assign(mes=painel["mes"].astype(str)).to_csv(saida / "painel_mensal.csv", index=False)

    bt = previsao.backtest(painel)
    bt.assign(origem=bt["origem"].astype(str), mes=bt["mes"].astype(str)).to_csv(
        saida / "previsao_backtest.csv", index=False)
    av = previsao.avaliar(bt)
    av.to_csv(saida / "previsao_avaliacao.csv", index=False)
    por_dept = previsao.avaliar_por_departamento(bt)
    por_dept.to_csv(saida / "previsao_por_departamento.csv", index=False)

    bt_ml = ml.backtest_ml(painel)
    bt_ml.assign(origem=bt_ml["origem"].astype(str), mes=bt_ml["mes"].astype(str)).to_csv(
        saida / "previsao_ml_backtest.csv", index=False)

    el = elasticidade.por_grupo(carga.semanal(raw))
    el.to_csv(saida / "elasticidades.csv", index=False)
    rob = elasticidade.robusta(el)
    pri = el[el["especificacao"] == "principal"].set_index("grupo")
    rbs = el[el["especificacao"] == "robustez"].set_index("grupo")
    dept = pri[pri["nivel"] == "departamento"]

    escolhido = previsao.escolher(av)
    w = av[av["horizonte"] == "todos"].set_index("modelo")
    wh = av[av["modelo"] == escolhido].set_index("horizonte")

    # --- OTB: backtest contra a demanda real, sensibilidade e plano com cenários de preço
    modelos_otb = list(previsao.MODELOS) + [otb.ORACULO]
    previstos = otb.previsoes_backtest(painel, modelos_otb)
    bt_otb = otb.backtest(painel, previstos, modelos_otb)
    bt_otb.to_csv(saida / "otb_backtest.csv", index=False)
    resumo_otb = otb.resumo(bt_otb).set_index("modelo")
    sens = otb.sensibilidade(painel, previstos, modelos_otb)
    sens.to_csv(saida / "otb_sensibilidade.csv", index=False)
    venc = otb.vencedores(sens)
    cob = bt_otb[bt_otb["modelo"] == escolhido].set_index("dept_id")["cobertura"].to_dict()
    el_dept = {g: {"principal": float(pri.loc[g, "elasticidade"]), "robustez": float(rbs.loc[g, "elasticidade"])}
               for g in dept.index}
    pl = otb.plano(painel, escolhido, el_dept, cob)
    pl.to_csv(saida / "otb_plano.csv", index=False)
    base_pl = pl[(pl["var_preco"] == 0.0) & (pl["spec_elasticidade"] == "principal")]
    cen = pl.groupby(["spec_elasticidade", "var_preco"])[["otb_custo", "receita", "margem", "vendas_previstas"]].sum()
    cen_json = {f"{spec}|{dp:+.2f}": {k: float(v) for k, v in row.items()} for (spec, dp), row in cen.iterrows()}
    meses = sorted(painel["mes"].unique())
    unid_dept = painel.groupby("dept_id")["unidades"].sum()
    menor = unid_dept.idxmin()

    res = {
        "base": {
            "departamentos": int(painel["dept_id"].nunique()),
            "meses": len(meses),
            "primeiro_mes": str(meses[0]),
            "ultimo_mes": str(meses[-1]),
            "unidades_total": float(painel["unidades"].sum()),
            "receita_total": float(painel["receita"].sum()),
            "menor_departamento": menor,
            "menor_departamento_participacao": float(unid_dept[menor] / unid_dept.sum()),
        },
        "previsao": {
            "origem_min": previsao.ORIGEM_MIN,
            "horizonte_max": previsao.H_MAX,
            "previsoes_por_modelo": int(w["previsoes"].iloc[0]),
            "modelo_escolhido": escolhido,
            "wape": {m: float(w.loc[m, "wape"]) for m in w.index},
            "vies": {m: float(w.loc[m, "vies"]) for m in w.index},
            "ganho_pp_sobre_ingenuo": float((w.loc[previsao.BASE, "wape"] - w.loc[escolhido, "wape"]) * 100),
            "wape_escolhido_por_horizonte": {h: float(wh.loc[h, "wape"]) for h in ("1", "2", "3")},
            "wape_escolhido_por_departamento": {
                r.dept_id: float(r.wape) for r in por_dept[por_dept["modelo"] == escolhido].itertuples()
            },
        },
    }
    res["ml"] = ml.resumo_ml(bt, bt_ml, escolhido)
    rp = ciclo.replay(painel, bt)
    rp.assign(mes=rp["mes"].astype(str)).to_csv(saida / "ciclo_replay.csv", index=False)
    prox = ciclo.proximos_meses(painel, bt)
    prox.assign(mes=prox["mes"].astype(str)).to_csv(saida / "ciclo_proximos_meses.csv", index=False)
    res["ciclo"] = ciclo.resumo(rp, bt, painel)
    res["elasticidade"] = {
        "q_min_principal": elasticidade.Q_MIN_PRINCIPAL,
        "q_min_robustez": elasticidade.Q_MIN_ROBUSTEZ,
        "itens": int(dept["itens"].sum()),
        "observacoes": int(dept["obs"].sum()),
        "grupos_total": int(len(rob)),
        "grupos_robustos": int(rob.sum()),
        "grupos": {
            g: {
                "principal": float(pri.loc[g, "elasticidade"]),
                "ic95_inf": float(pri.loc[g, "ic95_inf"]),
                "ic95_sup": float(pri.loc[g, "ic95_sup"]),
                "robustez": float(rbs.loc[g, "elasticidade"]),
                "classe": pri.loc[g, "classe"],
                "classe_robustez": rbs.loc[g, "classe"],
            }
            for g in pri.index
        },
    }
    res["otb"] = {
        "nivel_servico": otb.NIVEL_SERVICO,
        "prazo_meses": otb.PRAZO,
        "margem": dict(otb.MARGEM),
        "modelo_do_plano": escolhido,
        "backtest": {
            m: {
                "cobertura_necessaria": float(resumo_otb.loc[m, "cobertura_necessaria"]),
                "taxa_ruptura": float(resumo_otb.loc[m, "taxa_ruptura"]),
                "capital_medio": float(resumo_otb.loc[m, "capital_medio"]),
                "departamentos_sem_atingir": int(resumo_otb.loc[m, "sem_atingir"]),
            }
            for m in resumo_otb.index
        },
        "cenarios_sensibilidade": int(sens["cenario"].nunique()),
        "cenarios_em_que_o_escolhido_vence": int((venc == escolhido).sum()),
        "cobertura_por_departamento": {d: float(v) for d, v in cob.items()},
        "plano_base_por_departamento": {
            d: {m: float(v) for m, v in g.set_index("mes_chegada")["otb_custo"].items()}
            for d, g in base_pl.groupby("dept_id")
        },
        "plano_meses": sorted(base_pl["mes_chegada"].unique().tolist()),
        "plano_cenarios": cen_json,
    }
    (saida / "resultados.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return res


if __name__ == "__main__":
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else PROJ / "data"
    r = rodar(destino)
    print(json.dumps({k: r[k] for k in ("previsao", "ml", "ciclo", "elasticidade", "otb")}, indent=2, ensure_ascii=False))
