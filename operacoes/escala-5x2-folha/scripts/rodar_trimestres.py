"""Para cada trimestre da PNAD Contínua: baixa o zip do FTP do IBGE, extrai, agrega por
setor/posição/faixa de horas e apaga o .txt extraído (1,7 GB cada). Mantém o zip.
Gera data/processado/horas_por_setor_AAAAT.csv. Pula o que já foi processado.
Uso: py rodar_trimestres.py 012025 022025 ...   (formato TTAAAA, como no nome do arquivo)
"""
import pathlib
import re
import sys
import urllib.request
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # py -I não inclui a pasta do script
from agregar_horas_pnadc import main as agregar  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parent.parent
BASE = ("https://ftp.ibge.gov.br/Trabalho_e_Rendimento/"
        "Pesquisa_Nacional_por_Amostra_de_Domicilios_continua/Trimestral/Microdados/")


def nome_no_ftp(tt_aaaa, ano):
    """Arquivos revisados têm sufixo de data (PNADC_042024_20250815.zip); acha o nome pela listagem."""
    html = urllib.request.urlopen(f"{BASE}{ano}/", timeout=60).read().decode("utf-8", "replace")
    achados = re.findall(rf'href="(PNADC_{tt_aaaa}[^"]*\.zip)"', html)
    if not achados:
        raise SystemExit(f"PNADC_{tt_aaaa} não encontrado em {BASE}{ano}/")
    return sorted(achados)[-1]


def processar(tt_aaaa):
    tri, ano = tt_aaaa[:2], tt_aaaa[2:]
    saida = RAIZ / "data" / "processado" / f"horas_por_setor_{ano}T{int(tri)}.csv"
    if saida.exists():
        print("já existe", saida.name)
        return
    bruto = RAIZ / "data" / "pnadc" / "bruto"
    zip_ = bruto / f"PNADC_{tt_aaaa}.zip"
    if not zip_.exists():
        nome = nome_no_ftp(tt_aaaa, ano)
        print("baixando", nome, flush=True)
        urllib.request.urlretrieve(f"{BASE}{ano}/{nome}", zip_)
    pasta = bruto / f"extraido_{tt_aaaa}"
    with zipfile.ZipFile(zip_) as z:
        z.extractall(pasta)
    for txt in pasta.glob("*.txt"):
        agregar(str(txt), str(saida))
        txt.unlink()
    pasta.rmdir()


if __name__ == "__main__":
    for t in sys.argv[1:]:
        processar(t)
