import streamlit as st
import plotly.express as px
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.auth import require_login
from utils.database import get_latest_snapshot, get_stats, get_categories
from utils.analyzer import get_top_products, get_category_summary

st.set_page_config(page_title="仪表盘", layout="wide")
require_login()

st.title("仪表盘")

# KPI 指标
stats = get_stats()
c1, c2, c3, c4 = st.columns(4)
c1.metric("总记录数", f"{stats['total_records']:,}")
c2.metric("独立商品数", f"{stats['unique_products']:,}")
c3.metric("最近更新", stats.get("last_update", "N/A"))
c4.metric("错误次数", stats["error_count"])

st.divider()

df = get_latest_snapshot()
if df.empty:
    st.warning("暂无数据，请在系统设置中手动触发数据抓取")
    st.stop()

# 两列布局
left, right = st.columns([1.2, 1])

with left:
    st.subheader("Top 10 热门商品（热度值）")
    top10 = get_top_products(df, 10)
    fig_bar = px.bar(
        top10,
        x="hot_value",
        y="product_name",
        orientation="h",
        color="category",
        labels={"hot_value": "热度值", "product_name": "商品名称", "category": "品类"},
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig_bar.update_layout(yaxis={"categoryorder": "total ascending"}, height=400)
    st.plotly_chart(fig_bar, use_container_width=True)

with right:
    st.subheader("品类热度分布")
    cat_df = get_category_summary(df)
    fig_pie = px.pie(
        cat_df,
        names="品类",
        values="平均热度",
        hole=0.4,
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    fig_pie.update_layout(height=400)
    st.plotly_chart(fig_pie, use_container_width=True)

st.divider()
st.subheader("品类汇总")
st.dataframe(cat_df, use_container_width=True, hide_index=True)
