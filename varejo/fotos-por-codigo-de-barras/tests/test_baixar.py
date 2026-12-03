import io

from PIL import Image

from ean_fotos.baixar import LIMITE_BYTES, baixar_melhor
from ean_fotos.pontuar import Avaliacao, Candidato
from falsos import Resposta, SessaoFalsa


def imagem(formato, lado):
    saida = io.BytesIO()
    Image.new("RGB", (lado, lado), "red").save(saida, formato)
    return saida.getvalue()


def avaliacao(url):
    return Avaliacao(Candidato("t", url, "https://l/p", None, None, 1), "media", 1, [])


def test_pula_invalidos_e_salva_o_proximo(tmp_path):
    (tmp_path / "96385074.png").write_bytes(b"antigo")
    sessao = SessaoFalsa({
        "https://i/html": Resposta(200, "<html>", "image/jpeg"),
        "https://i/grande": Resposta(200, b"x" * (LIMITE_BYTES + 1), "image/jpeg"),
        "https://i/pequena": Resposta(200, imagem("PNG", 200), "image/png"),
        "https://i/boa": Resposta(200, imagem("JPEG", 600), "text/plain"),
        "https://i/404": Resposta(404),
    })
    lista = [avaliacao(u) for u in ("file:///a", "https://i/404", "https://i/html",
                                    "https://i/grande", "https://i/pequena", "https://i/boa")]
    escolhida, arquivo = baixar_melhor("96385074", lista, tmp_path, sessao)
    assert arquivo.name == "96385074.jpg" and escolhida is lista[5]
    assert [a.name for a in tmp_path.iterdir()] == ["96385074.jpg"]
    assert "file:///a" not in [url for url, _ in sessao.chamadas]


def test_nenhum_valido(tmp_path):
    sessao = SessaoFalsa({"https://i/html": Resposta(200, "<html>", "text/html")})
    assert baixar_melhor("96385074", [avaliacao("https://i/html")], tmp_path, sessao) is None
    assert list(tmp_path.iterdir()) == []


def test_sem_candidatos_remove_foto_antiga(tmp_path):
    (tmp_path / "96385074.jpg").write_bytes(b"antigo")
    assert baixar_melhor("96385074", [], tmp_path, SessaoFalsa([])) is None
    assert list(tmp_path.iterdir()) == []
