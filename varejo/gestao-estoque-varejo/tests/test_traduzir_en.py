import csv
import json

import traduzir_en as t


def test_versao_em_ingles_sem_textos_em_portugues(tmp_path, monkeypatch):
    monkeypatch.setattr(t, "DESTINO", tmp_path / "powerbi-en")
    t.main()
    saida = t.DESTINO

    # nenhum texto ou nome de medida do dicionário sobrou no relatório e no modelo
    texto = "\n".join(f.read_text(encoding="utf-8") for f in saida.rglob("*")
                      if f.suffix in (".json", ".tmdl") and "StaticResources" not in f.parts)
    for pt in list(t.MEDIDAS) + [k for k in t.TEXTOS if len(k) > 25] + list(t.DESCRICOES):
        assert pt not in texto, pt
    for pt in ("Por onde começar", "Próximo", "Visão geral: quanto", "Hoje: pontos"):   # topo e Início novos
        assert pt not in texto, pt

    # os CSV mantêm as linhas e perdem os valores em português
    for nome in ("dim_causa", "dim_loja", "dim_comprador", "dim_fornecedor", "fato_transferencia"):
        original = list(csv.DictReader((t.ORIGEM / "dados" / f"{nome}.csv").open(encoding="utf-8")))
        novo = list(csv.DictReader((saida / "dados" / f"{nome}.csv").open(encoding="utf-8")))
        assert len(novo) == len(original)
    causas = {l["causa"] for l in csv.DictReader((saida / "dados" / "dim_causa.csv").open(encoding="utf-8"))}
    assert causas == {"Purchase", "Supply", "Logistics", "Supplier", "Imbalance", "No stockout"}

    # a localidade do relatório é en-US e as páginas têm nomes em inglês
    rel = json.loads((saida / t.RELATORIO / "definition" / "report.json").read_text(encoding="utf-8"))
    assert rel["settings"]["locale"] == "en-US"
    nomes = [json.loads(p.read_text(encoding="utf-8"))["displayName"]
             for p in (saida / t.RELATORIO / "definition" / "pages").glob("*/page.json")]
    assert {"Home", "Overview", "By area", "Lost sales", "Transfers", "Inventory", "Stores", "Suppliers",
            "Detail"} == set(nomes)
