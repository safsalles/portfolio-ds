import openpyxl
import pytest

from ean_fotos.base import Produto, carregar_config, ler_base, sortear


def escreve_config(pasta, arquivo, colunas, topo=""):
    caminho = pasta / "config.toml"
    caminho.write_text(
        f'nome_base = "teste"\narquivo = "{arquivo}"\n{topo}\n[colunas]\n{colunas}\n',
        encoding="utf-8")
    return carregar_config(caminho)


def escreve_csv(caminho, linhas):
    caminho.write_text("\n".join(";".join(l) for l in linhas), encoding="utf-8-sig")


def test_csv_duas_colunas_ean_e_repetidos(tmp_path):
    escreve_csv(tmp_path / "b.csv", [
        ("EAN 1", "EAN 2", "NOME"),
        ("7891000100103", "96385074", "A"),
        ("7891000100103", "-", "B"),
        ("abc", "", "C"),
    ])
    cfg = escreve_config(tmp_path, "b.csv", 'ean = ["EAN 1", "EAN 2"]\nnome = "NOME"')
    produtos, rejeitados = ler_base(cfg)
    assert [(p.ean, p.nome) for p in produtos] == [("7891000100103", "A"), ("96385074", "A")]
    assert [(r["linha"], r["motivo"]) for r in rejeitados] == [(4, "nao_numerico")]


def test_linha_sem_nenhum_ean_e_rejeitada(tmp_path):
    escreve_csv(tmp_path / "b.csv", [("EAN", "NOME"), ("-", "A"), ("96385074", "B")])
    cfg = escreve_config(tmp_path, "b.csv", 'ean = ["EAN"]\nnome = "NOME"')
    produtos, rejeitados = ler_base(cfg)
    assert [p.ean for p in produtos] == ["96385074"]
    assert [(r["linha"], r["motivo"]) for r in rejeitados] == [(2, "vazio")]


def test_xlsx_com_aba_linhas_puladas_e_ean_numerico(tmp_path):
    livro = openpyxl.Workbook()
    aba = livro.create_sheet("Dados")
    aba.append(["Titulo do relatorio"])
    aba.append(["EAN", "NOME", "TAM", "SABOR", "MARCA", "SUBST"])
    aba.append([36000291452, "Suco", "1 L", "uva", "Marca", "nectar"])
    livro.save(tmp_path / "b.xlsx")
    cfg = escreve_config(
        tmp_path, "b.xlsx",
        'ean = ["EAN"]\nnome = "NOME"\ndetalhe = ["TAM", "SABOR"]\n'
        'marca = "MARCA"\nextras = ["SUBST"]',
        'aba = "Dados"\nlinhas_pular = 1')
    assert ler_base(cfg)[0] == [
        Produto("036000291452", "Suco", "1 L uva", "Marca", ("nectar",))]


def test_base_so_com_ean(tmp_path):
    escreve_csv(tmp_path / "b.csv", [("EAN",), ("96385074",)])
    cfg = escreve_config(tmp_path, "b.csv", 'ean = ["EAN"]')
    assert ler_base(cfg)[0] == [Produto(ean="96385074")]


def test_padroes_do_config(tmp_path):
    cfg = escreve_config(tmp_path, "b.csv", 'ean = ["EAN"]')
    assert (cfg.amostra, cfg.semente, cfg.limite_buscas) == (100, 42, 250)
    assert cfg.arquivo == tmp_path / "b.csv"


def test_coluna_inexistente(tmp_path):
    escreve_csv(tmp_path / "b.csv", [("EAN",), ("96385074",)])
    cfg = escreve_config(tmp_path, "b.csv", 'ean = ["CODIGO"]')
    with pytest.raises(ValueError, match="CODIGO"):
        ler_base(cfg)


def test_sorteio_deterministico():
    lista = [Produto(str(i)) for i in range(20)]
    assert sortear(lista, 5, 42) == sortear(lista, 5, 42)
    assert len(sortear(lista, 5, 42)) == 5
    assert len(sortear(lista, 0, 42)) == 20
    assert len(sortear(lista, 99, 42)) == 20
