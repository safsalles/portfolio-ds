import csv

import pytest

from ean_fotos.relatorio import COLUNAS, gravar_csv, gravar_html, ler_csv, medir


def linha(**campos):
    return {**dict.fromkeys(COLUNAS, ""), "ean": "036000291452", **campos}


def test_preserva_revisao(tmp_path):
    arq = tmp_path / "r.csv"
    gravar_csv([linha(url_imagem="https://i/a.jpg")], arq)
    editado = arq.read_text("utf-8-sig").rstrip("\r\n") + "certa\n"
    arq.write_text(editado, encoding="utf-8-sig")
    gravar_csv([linha(url_imagem="https://i/a.jpg")], arq)
    assert ler_csv(arq)[0]["revisao"] == "certa"
    gravar_csv([linha(url_imagem="https://i/outra.jpg")], arq)
    assert ler_csv(arq)[0]["revisao"] == ""


def test_preserva_revisao_se_o_excel_comeu_o_zero(tmp_path):
    arq = tmp_path / "r.csv"
    gravar_csv([linha(url_imagem="https://i/a.jpg", revisao="certa")], arq)
    arq.write_text(arq.read_text("utf-8-sig").replace("036000291452", "36000291452"),
                   encoding="utf-8-sig")
    gravar_csv([linha(url_imagem="https://i/a.jpg")], arq)
    assert ler_csv(arq)[0]["revisao"] == "certa"


def test_preserva_revisao_se_o_excel_gravou_notacao_cientifica(tmp_path):
    arq = tmp_path / "r.csv"
    gravar_csv([linha(url_imagem="https://i/a.jpg", revisao="errada")], arq)
    arq.write_text(arq.read_text("utf-8-sig").replace("036000291452", "3,6E+10"),
                   encoding="utf-8-sig")
    gravar_csv([linha(url_imagem="https://i/a.jpg")], arq)
    assert ler_csv(arq)[0]["revisao"] == "errada"


def test_le_csv_salvo_pelo_excel_em_cp1252(tmp_path):
    arq = tmp_path / "r.csv"
    gravar_csv([linha(nome="Moça", revisao="dúvida")], arq)
    arq.write_bytes(arq.read_text("utf-8-sig").encode("cp1252"))
    assert ler_csv(arq)[0]["nome"] == "Moça"


def test_neutraliza_formula(tmp_path):
    arq = tmp_path / "r.csv"
    gravar_csv([linha(nome="=1+1", detalhe="@x")], arq)
    with open(arq, encoding="utf-8-sig", newline="") as f:
        [lida] = csv.DictReader(f, delimiter=";")
    assert (lida["nome"], lida["detalhe"], lida["ean"]) == ("'=1+1", "'@x", "036000291452")


def test_html_escapa(tmp_path):
    arq = tmp_path / "r.html"
    gravar_html([linha(nome="<script>x</script>", url_pagina="javascript:alert(1)",
                       url_imagem='https://i/a.jpg"onerror="x', confianca="media")], arq)
    saida = arq.read_text("utf-8")
    assert "<script>" not in saida and 'href="javascript:' not in saida
    assert '"onerror="' not in saida


def test_medir():
    def foto(conf, revisao):
        return linha(confianca=conf, arquivo="imagens/x.jpg", revisao=revisao)

    linhas = [foto("alta", "certa"), foto("alta", "Certa"), foto("alta", "errada"),
              foto("alta", "dúvida"), linha(confianca="sem_foto"),
              linha(confianca="sem_foto", motivos="pendente")]
    r = medir(linhas)
    assert (r["total"], r["com_foto"]) == (5, 4)
    assert r["cobertura"] == pytest.approx(4 / 5)
    assert r["precisao"]["alta"] == pytest.approx(2 / 3)
    assert r["precisao"]["media"] is None and r["revisadas"]["alta"] == 4


def test_medir_baixa_nao_conta_na_cobertura():
    r = medir([linha(confianca="baixa", arquivo="imagens/x.jpg")])
    assert (r["com_foto"], r["cobertura"]) == (0, 0)
    assert medir([])["cobertura"] == 0
