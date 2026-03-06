import streamlit as st
import plotly.express as px
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.auth import require_login
from utils.database import get_latest_snapshot, get_categories
from utils.analyzer import identify_hot_spots, compute_rank_change

st.set_page_config(page_title="热点分析", layout="wide")
require_login()

st.title("热点分析")

df = get_latest_snapshot()
if df.empty:
    st.warning("暂无数据")
    st.stop()

# 过滤品类
cats = ["全部"] + get_categories()
selected_cat = st.selectbox("选择品类", cats)
if selected_cat != "全部":
    df = df[df["category"] == selected_cat]

st.divider()

# 爆款识别
st.subheader("热点商品识别")
threshold = st.slider("热度阈值百分位（高于此分位的为热点）", 50, 95, 80, 5)
hot_df = identify_hot_spots(df, threshold)

if hot_df.empty:
    st.info("当前筛选条件下无热点商品")
else:
    st.success(f"识别到 {len(hot_df)} 个热点商品")
    fig = px.scatter(
        hot_df,
        x="sales_volume",
        y="hot_value",
        size="hot_value",
        color="热度等级",
        hover_name="product_name",
        labels={"sales_volume": "销量", "hot_value": "热度值"},
        color_discrete_map={"普通": "#aec6cf", "热门": "#fdfd96", "爆款": "#ff9966", "超爆": "#ff4444"},
    )
    fig.update_layout(height=450)
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        hot_df[["product_name", "hot_value", "sales_volume", "price", "category", "热度等级"]].rename(
            columns={"product_name": "商品名称", "hot_value": "热度值", "sales_volume": "销量",
                     "price": "价格(元)", "category": "品类"}
        ),
        use_container_width=True,
        hide_index=True,
    )

st.divider()

# 排名变化
st.subheader("排名变化（与上次抓取比较）")
from utils.database import query_products
all_df = query_products()
rank_df = compute_rank_change(all_df)
if not rank_df.empty and "rank_change" in rank_df.columns:
    rank_df["变化"] = rank_df["rank_change"].apply(
        lambda x: f"↑{x}" if x > 0 else (f"↓{abs(x)}" if x < 0 else "-")
    )
    st.dataframe(
        rank_df[["rank", "product_name", "hot_value", "变化"]].rename(
            columns={"rank": "排名", "product_name": "商品名称", "hot_value": "热度值"}
        ).head(20),
        use_container_width=True,
        hide_index=True,
    )
