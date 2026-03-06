import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from utils.database import init_db
from utils.auth import login_page, require_login
from utils.scheduler import start_scheduler

st.set_page_config(
    page_title="抖音电商热点平台",
    page_icon="fire",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 初始化数据库（只执行一次）
init_db()

# 启动定时任务
start_scheduler()

# 未登录显示登录页
if not st.session_state.get("authenticated"):
    login_page()
    st.stop()

# 已登录显示导航
st.sidebar.title("抖音电商热点平台")
st.sidebar.caption(f"欢迎，{st.session_state.get('username', '')}")
if st.sidebar.button("退出登录"):
    st.session_state.clear()
    st.rerun()

st.title("欢迎使用抖音电商热点平台")
st.info("请从左侧导航栏选择功能页面")

col1, col2, col3 = st.columns(3)
col1.page_link("pages/1_仪表盘.py", label="仪表盘", icon="📊")
col2.page_link("pages/2_热点分析.py", label="热点分析", icon="🔥")
col3.page_link("pages/3_趋势图表.py", label="趋势图表", icon="📈")

col4, col5, col6 = st.columns(3)
col4.page_link("pages/4_数据搜索.py", label="数据搜索", icon="🔍")
col5.page_link("pages/5_数据导出.py", label="数据导出", icon="💾")
col6.page_link("pages/6_系统设置.py", label="系统设置", icon="⚙️")
