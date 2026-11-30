"""Caixas genéricas achadas no teste real com medicamentos."""
import pytest

from ean_fotos.base import Produto, carregar_config
from ean_fotos.etapas import pontuar, preparar
from ean_fotos.ean import normalizar
from ean_fotos.pontuar import Candidato, avaliar
from ean_fotos.cache import ler_json

EAN = "7891000100103"
OUTRO = "96385074"
P = Produto(EAN, "Leite Condensado Moça", "395 g", "Nestlé")


@pytest.mark.parametrize("imagem", [
    "https://cdn.sara.com.br/m/germed_tarja_vermelha_380_712_50.webp",
    "https://uploads.consultaremedios.com.br/generic/tarja-preta-generico-450.webp",
    "https://www.cliquefarma.com.br/x/TarjaVermelhaGenerico.png/standard",
    "https://farmaindex.com/_next/image?url=https%3A%2F%2Fik.io%2Fmockups%2Fsem-tarja.png",
    "https://cdn.sara.com.br/tempProductMedia/sara_mockup_380_712_50.webp",
    "https://loja.com/arquivos/medicamento_generico.jpg.jpg",
    "https://loja.com/600x600/Medicamento-RX-generico-comprimidos.png",
    "https://loja.com/img/produto-sem-imagem.png",
    "https://loja.com/img/sem%20foto.jpg",
    "https://loja.com/img/no_image.jpg",
    "https://loja.com/img/placeholder.png",
])
def test_foto_generica_vai_para_revisao(imagem):
    cand = Candidato(f"foto {EAN}", imagem, "https://loja.com/p/1", 600, 600, 1)
    av = avaliar(P, cand, None)
    assert av.confianca == "baixa" and "foto_generica" in av.motivos


@pytest.mark.parametrize("imagem", [
    "https://loja.com/rosuvastatina-10mg-60-comprimidos-generico-pharlab.jpg",
    "https://loja.com/arquivos/ids/157208/7896004706733.png",
    "https://loja.com/semente-de-chia.jpg",
])
def test_foto_comum_continua_valendo(imagem):
    cand = Candidato(f"foto {EAN}", imagem, "https://loja.com/p/1", 600, 600, 1)
    assert avaliar(P, cand, None).confianca == "alta"


class SerperEmCache:
    def __init__(self, respostas):
        self.respostas = respostas

    def em_cache(self, consulta):
        return self.respostas.get(consulta, [])


class SemPaginas:
    def texto(self, url):
        return None


def _pontuados(tmp_path, nomes, imagens):
    assert all(normalizar(e)[0] for e in (EAN, OUTRO))
    (tmp_path / "b.csv").write_text(
        f"EAN;NOME\n{EAN};{nomes[0]}\n{OUTRO};{nomes[1]}\n", encoding="utf-8")
    config = tmp_path / "config.toml"
    config.write_text('nome_base="t"\narquivo="b.csv"\namostra=0\n[colunas]\n'
                      'ean=["EAN"]\nnome="NOME"\n', encoding="utf-8")
    cfg, saida = carregar_config(config), tmp_path / "saida"
    preparar(cfg, saida)
    serper = SerperEmCache({
        ean: [Candidato(f"foto {ean}", imagem, "https://l/p", 600, 600, 1)]
        for ean, imagem in zip((EAN, OUTRO), imagens)})
    pontuar(cfg, saida, serper, SemPaginas())
    return [ler_json(saida / "avaliacoes" / f"{ean}.json")["avaliacoes"][0]
            for ean in (EAN, OUTRO)]


def test_mesma_foto_em_produtos_diferentes_vai_para_revisao(tmp_path):
    for av in _pontuados(tmp_path, ("Cogit", "Senes"), ["https://i/a.jpg"] * 2):
        assert av["confianca"] == "baixa" and "foto_repetida" in av["motivos"]


def test_mesmo_produto_com_dois_eans_pode_repetir_foto(tmp_path):
    for av in _pontuados(tmp_path, ("Cogit", "Cogit"), ["https://i/a.jpg"] * 2):
        assert av["confianca"] == "alta"


def test_fotos_diferentes_continuam_valendo(tmp_path):
    imagens = ["https://i/a.jpg", "https://i/b.jpg"]
    for av in _pontuados(tmp_path, ("Cogit", "Senes"), imagens):
        assert av["confianca"] == "alta"
