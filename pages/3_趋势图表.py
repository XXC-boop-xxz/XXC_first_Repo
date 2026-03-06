import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.auth import require_login
from utils.database import query_products, get_trend_data, get_categories

st.set_page_config(page_title="趋势图表", layout="wide")
require_login()

st.title("趋势图表")

# 商品列表
df_all = query_products()
if df_all.empty:
    st.warning("暂无数据")
    st.stop()

product_names = sorted(df_all["product_name"].unique().tolist())
cats = ["全部"] + get_categories()

tab1, tab2 = st.tabs(["折线趋势图", "柱状对比图"])

with tab1:
    st.subheader("热度随时间变化趋势（折线图）")
    selected_products = st.multiselect("选择商品（最多5个）", product_names, default=product_names[:3], max_selections=5)
    if not selected_products:
        st.info("请选择至少一个商品")
    else:
        fig = go.Figure()
        for name in selected_products:
            trend = get_trend_data(name)
            if not trend.empty:
                fig.add_trace(go.Scatter(
                    x=trend["date"],
                    y=trend["avg_hot"],
                    mode="lines+markers",
                    name=name,
                ))
        fig.update_layout(
            xaxis_title="日期",
            yaxis_title="平均热度值",
            height=450,
            hovermode="x unified",
        )
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("热度值柱状对比图")
    col1, col2 = st.columns(2)
    with col1:
        selected_cat = st.selectbox("品类筛选", cats, key="bar_cat")
    with col2:
        top_n = st.slider("显示 Top N", 5, 20, 10)

    df_snap = query_products()
    if selected_cat != "全部":
        df_snap = df_snap[df_snap["category"] == selected_cat]

    if df_snap.empty:
        st.info("无数据")
    else:
        # 取最新快照
        latest_time = df_snap["fetch_time"].max()
        df_snap = df_snap[df_snap["fetch_time"] == latest_time]
        df_top = df_snap.nlargest(top_n, "hot_value")

        fig_bar = px.bar(
            df_top,
            x="product_name",
            y="hot_value",
            color="category",
            text="hot_value",
            labels={"product_name": "商品名称", "hot_value": "热度值", "category": "品类"},
            color_discrete_sequence=px.colors.qualitative.Set1,
        )
        fig_bar.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
        fig_bar.update_layout(height=450, xaxis_tickangle=-30)
        st.plotly_chart(fig_bar, use_container_width=True)

        # 销量对比
        st.subheader("销量对比柱状图")
        fig_sales = px.bar(
            df_top.sort_values("sales_volume", ascending=False),
            x="product_name",
            y="sales_volume",
            color="category",
            text="sales_volume",
            labels={"product_name": "商品名称", "sales_volume": "销量", "category": "品类"},
            color_discrete_sequence=px.colors.qualitative.Pastel1,
        )
        fig_sales.update_traces(texttemplate="%{text:,}", textposition="outside")
        fig_sales.update_layout(height=400, xaxis_tickangle=-30)
        st.plotly_chart(fig_sales, use_container_width=True)
