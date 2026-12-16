"""Baixa e extrai o M5 (Zenodo 12636070, CC BY 4.0, 48 MB) em data/raw/.

Só é preciso se o M5 ainda não estiver no disco: carga.localizar_raw() também aceita a pasta
M5_RAW e a data/raw do projeto gestao-estoque-varejo.
"""
import urllib.request
import zipfile
from pathlib import Path

from carga import ARQUIVOS, PROJ

URL = "https://zenodo.org/api/records/12636070/files/m5-forecasting-accuracy.zip/content"
TAMANHO = 48_009_163
RAW = PROJ / "data" / "raw"


def baixar(destino: Path = RAW) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    if all((destino / a).exists() for a in ARQUIVOS):
        return destino
    zip_path = destino / "m5.zip"
    urllib.request.urlretrieve(URL, zip_path)
    if zip_path.stat().st_size != TAMANHO:
        raise RuntimeError(f"tamanho inesperado: {zip_path.stat().st_size}")
    with zipfile.ZipFile(zip_path) as z:
        for a in ARQUIVOS:
            z.extract(a, destino)
    return destino


if __name__ == "__main__":
    print(baixar())
