import pandas as pd


def get_top_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    if df.empty:
        return df
    return df.nlargest(n, "hot_value")[["product_name", "hot_value", "sales_volume", "price", "category"]]


def get_category_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    return (
        df.groupby("category")
        .agg(
            商品数量=("product_name", "nunique"),
            平均热度=("hot_value", "mean"),
            总销量=("sales_volume", "sum"),
        )
        .round(0)
        .reset_index()
        .rename(columns={"category": "品类"})
        .sort_values("平均热度", ascending=False)
    )


def identify_hot_spots(df: pd.DataFrame, threshold_percentile: int = 80) -> pd.DataFrame:
    if df.empty:
        return df
    threshold = df["hot_value"].quantile(threshold_percentile / 100)
    hot = df[df["hot_value"] >= threshold].copy()
    hot["热度等级"] = pd.cut(
        hot["hot_value"],
        bins=[0, 200000, 500000, 800000, float("inf")],
        labels=["普通", "热门", "爆款", "超爆"],
    ).astype(str).replace("nan", "普通")
    return hot.sort_values("hot_value", ascending=False)


def compute_rank_change(df: pd.DataFrame) -> pd.DataFrame:
    """比较最新两次抓取的排名变化"""
    if df.empty or "fetch_time" not in df.columns:
        return df
    times = sorted(df["fetch_time"].unique(), reverse=True)
    if len(times) < 2:
        return df[df["fetch_time"] == times[0]].copy().assign(rank_change=0)
    latest = df[df["fetch_time"] == times[0]][["product_name", "hot_value"]].copy()
    prev = df[df["fetch_time"] == times[1]][["product_name", "hot_value"]].copy()
    latest["rank"] = latest["hot_value"].rank(ascending=False).astype(int)
    prev["rank_prev"] = prev["hot_value"].rank(ascending=False).astype(int)
    merged = latest.merge(prev[["product_name", "rank_prev"]], on="product_name", how="left")
    merged["rank_change"] = (merged["rank_prev"] - merged["rank"]).fillna(0).astype(int)
    return merged.sort_values("rank")
