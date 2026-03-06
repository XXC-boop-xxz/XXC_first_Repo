import pandas as pd
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import EXPORT_DIR


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")


def to_json_bytes(df: pd.DataFrame) -> bytes:
    records = df.to_dict(orient="records")
    return json.dumps(records, ensure_ascii=False, indent=2).encode("utf-8")


def save_csv(df: pd.DataFrame, filename: str) -> str:
    path = os.path.join(EXPORT_DIR, filename)
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def save_json(df: pd.DataFrame, filename: str) -> str:
    path = os.path.join(EXPORT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(df.to_dict(orient="records"), f, ensure_ascii=False, indent=2)
    return path
