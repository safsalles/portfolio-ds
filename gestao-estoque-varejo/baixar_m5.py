"""Baixa e extrai o M5 (Zenodo 12636070, CC BY 4.0) em data/raw/."""
import urllib.request
import zipfile
from pathlib import Path

URL = "https://zenodo.org/api/records/12636070/files/m5-forecasting-accuracy.zip/content"
TAMANHO = 48_009_163
RAW = Path(__file__).resolve().parent / "data" / "raw"
ARQUIVOS = ("sales_train_evaluation.csv", "calendar.csv", "sell_prices.csv")


def baixar(destino: Path = RAW) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    if all((destino / a).exists() for a in ARQUIVOS):
        return destino
    zip_path = destino / "m5.zip"
    urllib.request.urlretrieve(URL, zip_path)
    if zip_path.stat().st_size != TAMANHO:
        raise RuntimeError(f"tamanho inesperado: {zip_path.stat().st_size}")
    with zipfile.ZipFile(zip_path) as z:
        z.extract("sales_train_evaluation.csv", destino)
        z.extract("calendar.csv", destino)
        z.extract("sell_prices.csv", destino)
    return destino


if __name__ == "__main__":
    print(baixar())
