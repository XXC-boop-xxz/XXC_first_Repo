import bcrypt
import sqlite3
import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import DB_PATH


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def authenticate(username: str, password: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    if row and verify_password(password, row[0]):
        return True
    return False


def require_login():
    if not st.session_state.get("authenticated"):
        st.warning("请先登录才能访问此页面")
        st.stop()


def login_page():
    st.title("抖音电商热点平台")
    st.subheader("用户登录")
    with st.form("login_form"):
        username = st.text_input("用户名")
        password = st.text_input("密码", type="password")
        submitted = st.form_submit_button("登录", use_container_width=True)
    if submitted:
        if authenticate(username, password):
            st.session_state["authenticated"] = True
            st.session_state["username"] = username
            st.success("登录成功！")
            st.rerun()
        else:
            st.error("用户名或密码错误")


def change_password(username: str, old_pw: str, new_pw: str) -> tuple[bool, str]:
    if not authenticate(username, old_pw):
        return False, "原密码错误"
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE users SET password_hash = ? WHERE username = ?",
        (hash_password(new_pw), username)
    )
    conn.commit()
    conn.close()
    return True, "密码修改成功"


def add_user(username: str, password: str) -> tuple[bool, str]:
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hash_password(password))
        )
        conn.commit()
        return True, f"用户 {username} 创建成功"
    except sqlite3.IntegrityError:
        return False, "用户名已存在"
    finally:
        conn.close()
