"""Filtro de linhas pelo config, para recortar uma parte da base."""
import pytest

from ean_fotos.base import carregar_config, ler_base

A, B = "7891000100103", "96385074"


def _cfg(tmp_path, filtro):
    (tmp_path / "b.csv").write_text(
        f"EAN;TARJA\n{A};Tarja  Sem Tarja \n{B};Tarja Vermelha\nxx;Tarja Preta\n",
        encoding="utf-8")
    config = tmp_path / "config.toml"
    config.write_text('nome_base="t"\narquivo="b.csv"\n[colunas]\nean=["EAN"]\n' + filtro,
                      encoding="utf-8")
    return carregar_config(config)


@pytest.mark.parametrize("valores", ['"tarja sem tarja"', '["Tarja Sem Tarja", "Outra"]'])
def test_filtro_mantem_so_os_valores_pedidos(tmp_path, valores):
    produtos, rejeitados = ler_base(_cfg(tmp_path, f"[filtro]\nTARJA={valores}\n"))
    assert [p.ean for p in produtos] == [A]
    assert rejeitados == []  # linha fora do filtro não é rejeição


def test_sem_filtro_le_tudo(tmp_path):
    produtos, rejeitados = ler_base(_cfg(tmp_path, ""))
    assert len(produtos) == 2 and len(rejeitados) == 1


def test_filtro_em_coluna_inexistente_explica(tmp_path):
    with pytest.raises(ValueError, match="Disponíveis"):
        ler_base(_cfg(tmp_path, '[filtro]\nNADA="x"\n'))
