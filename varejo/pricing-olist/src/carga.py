"""Carga dos CSVs da Olist e checagem de qualidade."""
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

ARQUIVOS = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "categorias": "product_category_name_translation.csv",
}

# chave que deve ser única em cada tabela (None = sem chave simples)
CHAVES = {
    "orders": ["order_id"],
    "items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "reviews": ["review_id", "order_id"],
    "customers": ["customer_id"],
    "sellers": ["seller_id"],
    "products": ["product_id"],
    "geolocation": None,
    "categorias": ["product_category_name"],
}


def carregar(nome: str, raw: Path = RAW) -> pd.DataFrame:
    return pd.read_csv(raw / ARQUIVOS[nome])


def carregar_tudo(raw: Path = RAW) -> dict[str, pd.DataFrame]:
    return {nome: carregar(nome, raw) for nome in ARQUIVOS}


def checar(dfs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Uma linha por tabela: linhas, colunas com nulos e duplicatas da chave."""
    linhas = []
    for nome, df in dfs.items():
        chave = CHAVES[nome]
        dup_chave = int(df.duplicated(subset=chave).sum()) if chave else None
        nulos = df.isna().sum()
        linhas.append({
            "tabela": nome,
            "linhas": len(df),
            "colunas_com_nulos": ", ".join(f"{c}={n}" for c, n in nulos[nulos > 0].items()),
            "duplicatas_chave": dup_chave,
            "linhas_duplicadas_inteiras": int(df.duplicated().sum()),
        })
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_colwidth", 120)
    print(checar(carregar_tudo()).to_string(index=False))
