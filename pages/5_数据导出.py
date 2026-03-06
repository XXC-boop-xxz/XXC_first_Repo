import streamlit as st
import sys
import os
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.auth import require_login
from utils.database import query_products, get_categories
from utils.cleaner import clean_dataframe
from utils.exporter import to_csv_bytes, to_json_bytes

st.set_page_config(page_title="数据导出", layout="wide")
require_login()

st.title("数据导出")

with st.form("export_form"):
    col1, col2, col3 = st.columns(3)
    with col1:
        keyword = st.text_input("关键词（留空导出全部）")
    with col2:
        cats = [""] + get_categories()
        category = st.selectbox("品类", cats, format_func=lambda x: "全部品类" if x == "" else x)
    with col3:
        date_range = st.date_input(
            "日期范围",
            value=(date.today() - timedelta(days=7), date.today()),
            max_value=date.today(),
        )
    submitted = st.form_submit_button("预览数据", use_container_width=True)

if submitted or "export_df" in st.session_state:
    if submitted:
        start_date = str(date_range[0]) if len(date_range) >= 1 else ""
        end_date = str(date_range[1]) if len(date_range) == 2 else ""
        df = query_products(keyword=keyword, category=category, start_date=start_date, end_date=end_date)
        df = clean_dataframe(df)
        st.session_state["export_df"] = df

    df = st.session_state.get("export_df")
    if df is not None and not df.empty:
        st.info(f"共 {len(df)} 条记录")
        st.dataframe(df.head(50), use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("下载")
        col_csv, col_json = st.columns(2)
        with col_csv:
            st.download_button(
                label="下载 CSV",
                data=to_csv_bytes(df),
                file_name=f"douyin_hot_{date.today()}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with col_json:
            st.download_button(
                label="下载 JSON",
                data=to_json_bytes(df),
                file_name=f"douyin_hot_{date.today()}.json",
                mime="application/json",
                use_container_width=True,
            )
    else:
        st.warning("无数据可导出")
