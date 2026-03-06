import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.auth import require_login, change_password, add_user
from utils.database import get_crawl_logs, get_stats
from utils.scheduler import trigger_now, is_running, start_scheduler, stop_scheduler, get_next_run

st.set_page_config(page_title="系统设置", layout="wide")
require_login()

st.title("系统设置")

tab1, tab2, tab3 = st.tabs(["数据管理", "账号管理", "抓取日志"])

with tab1:
    st.subheader("定时任务")
    col1, col2, col3 = st.columns(3)
    running = is_running()
    col1.metric("调度器状态", "运行中" if running else "已停止")
    col2.metric("下次执行", get_next_run())

    c1, c2, c3 = st.columns(3)
    if c1.button("立即抓取一次", use_container_width=True):
        with st.spinner("正在抓取数据..."):
            trigger_now()
        st.success("抓取完成！")
        st.rerun()

    if running:
        if c2.button("停止定时任务", use_container_width=True):
            stop_scheduler()
            st.success("已停止")
            st.rerun()
    else:
        if c2.button("启动定时任务", use_container_width=True):
            start_scheduler()
            st.success("已启动")
            st.rerun()

    st.divider()
    st.subheader("数据统计")
    stats = get_stats()
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("总记录数", f"{stats['total_records']:,}")
    s2.metric("独立商品数", f"{stats['unique_products']:,}")
    s3.metric("最近更新", stats.get("last_update", "N/A"))
    s4.metric("错误次数", stats["error_count"])

with tab2:
    st.subheader("修改密码")
    with st.form("change_pw"):
        old_pw = st.text_input("原密码", type="password")
        new_pw = st.text_input("新密码", type="password")
        new_pw2 = st.text_input("确认新密码", type="password")
        if st.form_submit_button("修改密码", use_container_width=True):
            if new_pw != new_pw2:
                st.error("两次密码不一致")
            elif len(new_pw) < 6:
                st.error("密码至少6位")
            else:
                ok, msg = change_password(st.session_state.get("username", ""), old_pw, new_pw)
                st.success(msg) if ok else st.error(msg)

    st.divider()
    st.subheader("新增用户")
    with st.form("add_user"):
        new_username = st.text_input("用户名")
        new_user_pw = st.text_input("密码", type="password")
        if st.form_submit_button("创建用户", use_container_width=True):
            if not new_username or not new_user_pw:
                st.error("用户名和密码不能为空")
            else:
                ok, msg = add_user(new_username, new_user_pw)
                st.success(msg) if ok else st.error(msg)

with tab3:
    st.subheader("最近抓取日志")
    logs = get_crawl_logs(50)
    if logs.empty:
        st.info("暂无日志")
    else:
        st.dataframe(
            logs[["created_at", "status", "records_fetched", "message"]].rename(columns={
                "created_at": "时间", "status": "状态", "records_fetched": "抓取数量", "message": "消息"
            }),
            use_container_width=True,
            hide_index=True,
        )
