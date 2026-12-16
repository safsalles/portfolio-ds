"""O recorte por perfil tem que fechar com o arquivo principal da RAIS."""
import pathlib

import pytest

from src import custo, perfil

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DADOS = RAIZ / "data" / "processado"
if not (DADOS / "rais_2025.csv").exists() or not (DADOS / "rais_perfil_2025.csv").exists():
    pytest.skip("faltam os dados de data/processado: rode py src/rodar_tudo.py --baixar",
                allow_module_level=True)


def carregar():
    return (custo.ler_csv(DADOS / "rais_perfil_2025.csv"), custo.ler_csv(DADOS / "rais_2025.csv"),
            custo.ler_premissas(RAIZ / "config" / "premissas.yaml"))


def test_cada_dimensao_soma_os_vinculos_validos():
    linhas, rais, _ = carregar()
    total = sum(int(l["vinculos"]) for l in rais if custo.vinculo_valido(l))
    for dim in ("sexo", "raca", "escolaridade", "tamanho", "uf"):
        assert sum(int(l["vinculos"]) for l in linhas if l["dimensao"] == dim) == total, dim


def test_codigos_nao_informados_sao_poucos():
    linhas, rais, p = carregar()
    total = sum(int(l["vinculos"]) for l in rais if custo.vinculo_valido(l))
    for dim, minimo in (("sexo", .999), ("escolaridade", .999), ("uf", .99), ("tamanho", .98)):
        assert sum(g["vinculos"] for g in perfil.resumo(linhas, dim, p).values()) >= minimo * total, dim


def test_aumento_nacional_igual_ao_dos_vinculos_por_setor():
    linhas, rais, p = carregar()
    tabela = custo.ler_csv(RAIZ / "config" / "setores_cnae.csv")
    r = custo.calcular(custo.pelos_vinculos(rais, tabela), custo.salarios(rais, tabela, p), p)
    r = [l for l in r if l["jornada_h"] == 40]
    esperado = sum(l["extra_contratar"] for l in r) / sum(l["folha_atual"] for l in r)
    nacional = perfil.resumo(linhas, "sexo", p, grupo=lambda l, v: "br")["br"]["pct_aumento"]
    assert abs(nacional - esperado) < 0.0005


def test_faixa_de_salario_e_horas():
    linhas, rais, p = carregar()
    validos = [l for l in rais if custo.vinculo_valido(l)]
    total = sum(int(l["vinculos"]) for l in validos)
    zerados = sum(int(l["vinculos"]) - int(l["vinculos_com_rem"]) for l in validos)
    faixas = perfil.resumo(linhas, "faixa_sm", p)
    assert abs(sum(g["vinculos"] for g in faixas.values()) - (total - zerados)) <= 0.01 * total
    assert faixas["ate1.5"]["pct_44h"] > faixas["10+"]["pct_44h"]
    br = perfil.resumo(linhas, "sexo", p, grupo=lambda l, v: "br")["br"]
    assert 44 <= br["horas_44h"] < 44.5          # quase todo contrato 44h+ é de 44h
    assert 30 < br["horas_menos"] < 44
