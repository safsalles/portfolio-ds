"""Testes do logo da marca Vasco."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from marca.cores import CORES  # noqa: E402
from marca.desenho import AREA_SIMBOLO, FAIXA, _caixa, encaixar, logo_png, logo_svg  # noqa: E402
from marca.simbolos import SIMBOLOS  # noqa: E402


def test_cores_do_desenho():
    assert CORES["vermelho"] == "#D62828"
    assert CORES["preto"] == "#111111"
    assert CORES["branco"] == "#FFFFFF"


def test_simbolos_dentro_do_quadrado():
    for nome, prims in SIMBOLOS.items():
        for p in prims:
            if p["tipo"] == "linha":
                for x, y in p["pontos"]:
                    assert 8 <= x <= 92 and 8 <= y <= 92, nome
            else:
                (x, y), r = p["centro"], p["raio"]
                assert 8 <= x - r and x + r <= 92 and 8 <= y - r and y + r <= 92, nome


def test_angulo_e_largura_da_faixa():
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = FAIXA
    angulo = math.degrees(math.atan2(y3 - y0, x0 - x3))
    assert 59 <= angulo <= 61
    assert x1 - x0 == 44


def test_logo_svg_tem_faixa_contorno_e_simbolo():
    svg = logo_svg("carrinho")
    assert CORES["preto"] in svg and CORES["branco"] in svg and CORES["vermelho"] in svg
    assert 'class="contorno"' in svg


def test_logo_padrao_sem_simbolo():
    assert CORES["vermelho"] not in logo_svg(None)


def test_logo_tem_fio_preto_e_contorno_branco_na_borda():
    img = logo_png("carrinho", 200).convert("RGB")
    for xy in [(8, 100), (100, 8), (191, 100), (100, 191)]:
        assert img.getpixel(xy) == (255, 255, 255), xy
    for xy in [(0, 100), (100, 0), (199, 100), (100, 199)]:
        assert max(img.getpixel(xy)) < 40, xy


def test_simbolo_encaixado_no_centro():
    for nome, prims in SIMBOLOS.items():
        x0, y0, x1, y1 = _caixa(encaixar(prims))
        assert abs((x0 + x1) / 2 - 50) < 0.01 and abs((y0 + y1) / 2 - 50) < 0.01, nome
        assert max(x1 - x0, y1 - y0) <= AREA_SIMBOLO + 0.01, nome


def test_logo_pequeno_tem_vermelho_visivel():
    img = logo_png("carrinho", 32).convert("RGB")
    px = img.load()
    vermelhos = sum(1 for x in range(32) for y in range(32)
                    if px[x, y][0] > 180 and px[x, y][1] < 90 and px[x, y][2] < 90)
    assert vermelhos >= 25


def test_salvar_logo_cria_svg_e_png(tmp_path):
    from gerar_marca import salvar_logo
    arquivos = salvar_logo("carrinho", tmp_path / "mercados")
    nomes = sorted(p.name for p in arquivos)
    assert nomes == ["logo-512.png", "logo.svg"]
    from PIL import Image
    assert Image.open(tmp_path / "mercados" / "logo-512.png").size == (512, 512)
    assert salvar_logo(None, tmp_path / "padrao")[0].exists()


def test_banner_tamanho_e_fio_vermelho():
    from marca.desenho import banner_png
    img = banner_png("Mercados", "carrinho").convert("RGB")
    assert img.size == (1920, 108)
    assert img.getpixel((960, 107)) == (0xD6, 0x28, 0x28)
    assert img.getpixel((1800, 50)) == (0x11, 0x11, 0x11)  # área do menu fica preta


def test_banner_ramo_longo_cabe():
    from marca.desenho import banner_png
    img = banner_png("Atendimento ao Cliente", "carrinho").convert("RGB")
    claros = [x for x in range(900, 1920) for y in range(0, 100) if sum(img.getpixel((x, y))) > 300]
    assert claros == []


def test_tema_powerbi():
    from marca.desenho import tema_powerbi
    t = tema_powerbi("Mercados")
    assert t["name"] == "Vasco Mercados"
    assert t["dataColors"][:4] == ["#111111", "#D62828", "#6C757D", "#BDBDBD"]
    assert t["visualStyles"]["*"]["*"]["subTitle"] == [{"show": False}]
    assert t["visualStyles"]["page"]["*"]["background"][0]["color"]["solid"]["color"] == "#F2F2F2"


def test_gerar_cria_arquivos(tmp_path):
    from gerar_marca import gerar
    arquivos = gerar("Logística", "caminhao", tmp_path)
    assert sorted(p.name for p in arquivos) == ["VascoLogística.json", "banner-1920.png", "logo-512.png", "logo.svg"]
    assert all(p.parent == tmp_path / "logistica" for p in arquivos)
