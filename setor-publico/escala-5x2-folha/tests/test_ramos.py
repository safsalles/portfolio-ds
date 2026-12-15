"""Os ramos (divisões CNAE) fecham com o setor, e o CAGED fecha com o saldo de cada mês."""
import pathlib

import pytest

from src import custo, perfil, ramos

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DADOS = RAIZ / "data" / "processado"
if not (DADOS / "rais_2025.csv").exists() or not (DADOS / "caged_202509-202608.csv").exists():
    pytest.skip("faltam os dados de data/processado: rode py src/rodar_tudo.py --baixar",
                allow_module_level=True)


def carregar():
    p = custo.ler_premissas(RAIZ / "config" / "premissas.yaml")
    setor_de = {l["cnae_divisao"]: l["setor_vd4010"] for l in custo.ler_csv(RAIZ / "config" / "setores_cnae.csv")}
    return custo.ler_csv(DADOS / "rais_2025.csv"), p, setor_de


def test_faixas_de_horas_somam_os_vinculos():
    rais, p, _ = carregar()
    dv = ramos.por_divisao(rais, p)
    for d, g in dv.items():
        assert sum(g["faixas"].values()) == g["vinculos"], d
        assert g["faixas"]["44"] == g["com_44h"], d
    assert sum(g["vinculos"] for g in dv.values()) == sum(int(l["vinculos"]) for l in rais if custo.vinculo_valido(l))


def test_ramos_somados_dao_o_aumento_do_setor():
    """Mesma conta do resultado principal: a diferença vem só das médias salariais (por vínculo com salário)."""
    rais, p, setor_de = carregar()
    dv = ramos.por_divisao(rais, p)
    for l in custo.ler_csv(DADOS / "custo_por_setor.csv"):
        if l["jornada_h"] != "40" or l["setor"] == custo.DOMESTICOS:
            continue
        t = ramos.somar(dv, [d for d in dv if setor_de[d] == l["setor"]])
        assert abs(t["pct_aumento"] - float(l["pct_contratar"])) < 0.001, l["setor"]


def test_ramos_contam_o_isento_e_quem_esta_abaixo_de_40h():
    rais, p, _ = carregar()
    dv = ramos.por_divisao(rais, p)
    assert dv["64"]["faixas"]["ate30"] / dv["64"]["vinculos"] > 0.15     # bancário de 6h por dia
    assert dv["64"]["pct_aumento"] < dv["81"]["pct_aumento"]               # banco sobe menos que limpeza
    assert all(0 <= g["pct_aumento"] <= 0.1 for g in dv.values())        # nunca acima de 44/40 - 1


def test_caged_fecha_com_o_saldo_de_cada_mes():
    _, _, setor_de = carregar()
    caged = custo.ler_csv(DADOS / "caged_202509-202608.csv")
    cg = ramos.caged_mensal(caged, setor_de)
    for m in {l["competencia"] for l in caged}:
        saldo = sum(int(l["saldo"]) * int(l["movimentacoes"]) for l in caged
                    if l["competencia"] == m and l["categoria"] not in ramos.CAGED_FORA)
        assert sum(a - d for (s, mm), (a, d) in cg.items() if mm == m) == saldo, m
    assert len({m for _, m in cg}) == 12
    assert sum(a - d for (s, mm), (a, d) in cg.items() if mm == "202512") < 0   # dezembro sempre fecha vagas


def test_porte_por_setor_soma_o_brasil():
    rais, p, setor_de = carregar()
    perf = custo.ler_csv(DADOS / "rais_perfil_2025.csv")
    br = perfil.resumo(perf, "tamanho", p)
    por = perfil.resumo(perf, "tamanho", p, grupo=lambda l, v: (v, setor_de.get(l["cnae_divisao"])))
    for k, g in br.items():
        partes = [h for (tam, _), h in por.items() if tam == k]
        assert abs(sum(h["extra"] for h in partes) - g["extra"]) < 1, k
        assert sum(h["vinculos"] for h in partes) == g["vinculos"], k
