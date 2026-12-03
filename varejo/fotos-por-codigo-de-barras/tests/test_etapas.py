import io

import pytest
from PIL import Image

from ean_fotos import __main__ as cli
from ean_fotos.base import Produto, carregar_config
from ean_fotos.etapas import baixar, buscar, consultas, pontuar, preparar, relatar
from ean_fotos.pontuar import Candidato
from ean_fotos.relatorio import ler_csv
from ean_fotos.serper import BuscaError, LimiteError, Serper
from falsos import Resposta, SessaoFalsa

A, B = "7891000100103", "96385074"


class SerperFalso:
    def __init__(self, respostas, limite=100):
        self.respostas, self.limite, self.chamadas = respostas, limite, []
        self.usadas = 0

    def em_cache(self, consulta):
        if consulta in self.chamadas:
            return self.respostas.get(consulta, [])
        return None

    def buscar(self, consulta):
        if consulta in self.chamadas:
            return self.respostas.get(consulta, [])
        if len(self.chamadas) >= self.limite:
            raise LimiteError("limite")
        resposta = self.respostas.get(consulta, [])
        if isinstance(resposta, Exception):
            raise resposta
        self.chamadas.append(consulta)
        return resposta


class PaginasFalsas:
    def texto(self, url):
        return None


def candidato(titulo, imagem="https://i/a.jpg"):
    return Candidato(titulo, imagem, "https://l/p", 600, 600, 1)


def cria(tmp_path, amostra=0):
    (tmp_path / "b.csv").write_text(
        f"EAN;NOME;TAM\n{A};Leite Moça;395 g\n{B};Suco Uva;1 L\nxx;Ruim;\n",
        encoding="utf-8")
    config = tmp_path / "config.toml"
    config.write_text(
        f'nome_base="t"\narquivo="b.csv"\namostra={amostra}\n[colunas]\n'
        'ean=["EAN"]\nnome="NOME"\ndetalhe=["TAM"]\n', encoding="utf-8")
    cfg = carregar_config(config)
    saida = tmp_path / "saida"
    preparar(cfg, saida)
    return cfg, saida, config


def resultado(saida):
    return {l["ean"]: l for l in ler_csv(saida / "resultado.csv")}


def sessao_de_imagem():
    dados = io.BytesIO()
    Image.new("RGB", (600, 600)).save(dados, "JPEG")
    return SessaoFalsa({"https://i/a.jpg": Resposta(200, dados.getvalue(), "image/jpeg")})


def test_consultas():
    assert consultas(Produto(B, "Suco", "1 L", "Marca")) == [B, "Suco 1 L Marca"]
    assert consultas(Produto(B)) == [B]


def test_preparar_grava_amostra_e_rejeitados(tmp_path):
    _, saida, _ = cria(tmp_path)
    assert [l["ean"] for l in ler_csv(saida / "amostra.csv")] == [A, B]
    assert ler_csv(saida / "rejeitados.csv")[0]["motivo"] == "nao_numerico"


def test_segunda_busca_so_quando_necessario(tmp_path):
    cfg, saida, _ = cria(tmp_path)
    serper = SerperFalso({A: [candidato(f"x {A}")]})
    buscar(cfg, saida, serper, PaginasFalsas())
    assert serper.chamadas == [A, B, "Suco Uva 1 L"]


def test_erro_em_um_ean_nao_para_os_outros(tmp_path):
    cfg, saida, _ = cria(tmp_path)
    serper = SerperFalso({A: BuscaError("HTTP 500")})
    assert buscar(cfg, saida, serper, PaginasFalsas()) is None
    assert B in serper.chamadas
    assert ler_csv(saida / "erros.csv")[0]["ean"] == A
    pontuar(cfg, saida, serper, PaginasFalsas())
    baixar(cfg, saida, SessaoFalsa({}))
    relatar(cfg, saida)
    assert resultado(saida)[A]["motivos"] == "pendente"


def test_limite_deixa_pendentes_e_gera_relatorio(tmp_path):
    cfg, saida, _ = cria(tmp_path)
    serper = SerperFalso({A: [candidato(f"x {A}")]}, limite=1)
    assert "limite" in buscar(cfg, saida, serper, PaginasFalsas())
    pontuar(cfg, saida, serper, PaginasFalsas())
    baixar(cfg, saida, sessao_de_imagem())
    relatar(cfg, saida)
    linhas = resultado(saida)
    assert linhas[A]["confianca"] == "alta"
    assert (linhas[B]["confianca"], linhas[B]["motivos"]) == ("sem_foto", "pendente")


def test_ponta_a_ponta(tmp_path):
    cfg, saida, _ = cria(tmp_path)
    serper = SerperFalso({A: [candidato(f"Leite Moça {A}")]})
    buscar(cfg, saida, serper, PaginasFalsas())
    pontuar(cfg, saida, serper, PaginasFalsas())
    baixar(cfg, saida, sessao_de_imagem())
    relatar(cfg, saida)
    linhas = resultado(saida)
    assert linhas[A]["confianca"] == "alta"
    assert linhas[A]["arquivo"] == f"imagens/{A}.jpg" and (saida / linhas[A]["arquivo"]).exists()
    assert (linhas[B]["confianca"], linhas[B]["motivos"]) == ("sem_foto", "nada_passou")
    assert (saida / "revisao.html").exists()


def test_download_que_falha_vira_sem_foto(tmp_path):
    cfg, saida, _ = cria(tmp_path)
    serper = SerperFalso({A: [candidato(f"x {A}")]})
    buscar(cfg, saida, serper, PaginasFalsas())
    pontuar(cfg, saida, serper, PaginasFalsas())
    baixar(cfg, saida, SessaoFalsa({"https://i/a.jpg": Resposta(404)}))
    relatar(cfg, saida)
    assert resultado(saida)[A]["motivos"] == "download_falhou"


def test_rodar_duas_vezes_nao_gasta_cota(tmp_path):
    cfg, saida, _ = cria(tmp_path)
    vazio = Resposta(200, {"images": []})
    sessao = SessaoFalsa([vazio] * 4)
    for _ in range(2):
        serper = Serper("k", saida / "cache" / "serper", 10, sessao)
        buscar(cfg, saida, serper, PaginasFalsas())
    assert len(sessao.chamadas) == 4


def test_preparar_de_novo_remove_resultados_antigos(tmp_path):
    cfg, saida, _ = cria(tmp_path)
    (saida / "avaliacoes").mkdir()
    (saida / "avaliacoes" / "999.json").write_text("{}")
    preparar(cfg, saida)
    assert not (saida / "avaliacoes" / "999.json").exists()


def test_cli_sem_chave_explica(tmp_path, monkeypatch, capsys):
    cfg, saida, config = cria(tmp_path)
    monkeypatch.delenv("SERPER_API_KEY", raising=False)
    monkeypatch.setattr(cli, "RAIZ", tmp_path / "projeto")
    assert cli.main(["preparar", "--config", str(config)]) == 0
    assert cli.main(["buscar", "--config", str(config)]) == 2
    assert "SERPER_API_KEY" in capsys.readouterr().err


def test_cli_le_chave_do_env(tmp_path, monkeypatch):
    monkeypatch.delenv("SERPER_API_KEY", raising=False)
    (tmp_path / ".env").write_text('# x\nSERPER_API_KEY="abc"\n', encoding="utf-8")
    monkeypatch.setattr(cli, "RAIZ", tmp_path)
    assert cli.ler_chave() == "abc"


def test_cli_erros_comuns_sem_traceback(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "RAIZ", tmp_path)
    assert cli.main(["preparar", "--config", str(tmp_path / "nao.toml")]) == 1
    _, _, config = cria(tmp_path)
    assert cli.main(["relatar", "--config", str(config)]) == 1  # falta preparar
    assert "preparar" in capsys.readouterr().err
    assert cli.main(["preparar", "--config", str(config)]) == 0
    assert cli.main(["relatar", "--config", str(config)]) == 0
    assert cli.main(["medir", "--config", str(config)]) == 0
    assert "cobertura" in capsys.readouterr().out.lower()
