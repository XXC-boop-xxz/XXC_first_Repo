import re
import pandas as pd


def clean_products(products: list) -> list:
    seen = set()
    cleaned = []
    for p in products:
        name = _clean_text(p.get("product_name", ""))
        if not name:
            continue
        key = (name, p.get("fetch_time", "")[:10])
        if key in seen:
            continue
        seen.add(key)
        cleaned.append({
            **p,
            "product_name": name,
            "hot_value": max(0, int(p.get("hot_value", 0))),
            "sales_volume": max(0, int(p.get("sales_volume", 0))),
            "price": max(0.0, float(p.get("price", 0))),
        })
    return cleaned


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.drop_duplicates(subset=["product_name", "fetch_time"])
    if "product_name" in df.columns:
        df["product_name"] = df["product_name"].apply(_clean_text)
    df = df[df["product_name"].str.len() > 0]
    for col in ["hot_value", "sales_volume"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    if "price" in df.columns:
        df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0.0)
    return df.reset_index(drop=True)


def _clean_text(text: str) -> str:
    text = str(text).strip()
    text = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9\s\-_()（）]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
