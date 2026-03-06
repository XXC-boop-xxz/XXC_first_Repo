import streamlit as st
import sys
import os
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.auth import require_login
from utils.database import query_products, get_categories
from utils.cleaner import clean_dataframe

st.set_page_config(page_title="数据搜索", layout="wide")
require_login()

st.title("数据搜索")

with st.form("search_form"):
    col1, col2, col3 = st.columns(3)
    with col1:
        keyword = st.text_input("关键词", placeholder="输入商品名称关键词")
    with col2:
        cats = [""] + get_categories()
        category = st.selectbox("品类", cats, format_func=lambda x: "全部品类" if x == "" else x)
    with col3:
        date_range = st.date_input(
            "日期范围",
            value=(date.today() - timedelta(days=7), date.today()),
            max_value=date.today(),
        )
    submitted = st.form_submit_button("搜索", use_container_width=True)

if submitted:
    start_date = str(date_range[0]) if len(date_range) >= 1 else ""
    end_date = str(date_range[1]) if len(date_range) == 2 else ""
    df = query_products(keyword=keyword, category=category, start_date=start_date, end_date=end_date)
    df = clean_dataframe(df)

    st.info(f"共找到 {len(df)} 条记录")

    if not df.empty:
        show_cols = ["product_name", "hot_value", "sales_volume", "price", "category", "fetch_time"]
        display_df = df[show_cols].rename(columns={
            "product_name": "商品名称",
            "hot_value": "热度值",
            "sales_volume": "销量",
            "price": "价格(元)",
            "category": "品类",
            "fetch_time": "抓取时间",
        })
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.warning("未找到匹配数据，请调整搜索条件")
else:
    st.caption("填写搜索条件后点击「搜索」")
