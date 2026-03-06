import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import random
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    from utils.warehouse import init_warehouse_tables
    init_warehouse_tables()
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS hot_products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT,
            product_name TEXT NOT NULL,
            hot_value INTEGER,
            sales_volume INTEGER,
            price REAL,
            category TEXT,
            fetch_time DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS crawl_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            status TEXT,
            records_fetched INTEGER,
            message TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()

    # 默认管理员账户（首次运行时创建）
    from utils.auth import hash_password
    cur.execute("SELECT id FROM users WHERE username = 'admin'")
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("admin", hash_password("admin123"))
        )
        conn.commit()

    # 注入 7 天模拟历史数据（仅在数据库为空时）
    cur.execute("SELECT COUNT(*) FROM hot_products")
    if cur.fetchone()[0] == 0:
        _seed_mock_data(conn)

    conn.close()


def _seed_mock_data(conn):
    products = [
        ("防晒霜", "美妆"), ("口红", "美妆"), ("精华液", "美妆"),
        ("面膜", "美妆"), ("粉底液", "美妆"), ("眼影盘", "美妆"),
        ("无线耳机", "数码"), ("充电宝", "数码"), ("智能手表", "数码"),
        ("蓝牙音箱", "数码"), ("手机壳", "数码"),
        ("运动鞋", "服装"), ("连衣裙", "服装"), ("牛仔裤", "服装"),
        ("羽绒服", "服装"), ("T恤", "服装"),
        ("坚果礼盒", "食品"), ("茶叶", "食品"), ("蜂蜜", "食品"),
        ("咖啡", "食品"),
    ]
    rows = []
    now = datetime.now()
    for day_offset in range(7, -1, -1):
        fetch_time = (now - timedelta(days=day_offset)).strftime("%Y-%m-%d %H:%M:%S")
        for i, (name, cat) in enumerate(products):
            rows.append((
                f"prod_{i+1:04d}",
                name,
                random.randint(50000, 1000000),
                random.randint(100, 50000),
                round(random.uniform(9.9, 999.9), 2),
                cat,
                fetch_time,
            ))
    conn.executemany(
        "INSERT INTO hot_products (product_id, product_name, hot_value, sales_volume, price, category, fetch_time) VALUES (?,?,?,?,?,?,?)",
        rows
    )
    conn.execute("INSERT INTO crawl_logs (status, records_fetched, message) VALUES ('success', ?, '初始化模拟数据')", (len(rows),))
    conn.commit()


def save_products(products: list):
    if not products:
        return
    conn = get_conn()
    conn.executemany(
        "INSERT INTO hot_products (product_id, product_name, hot_value, sales_volume, price, category, fetch_time) VALUES (?,?,?,?,?,?,?)",
        [(p["product_id"], p["product_name"], p["hot_value"], p["sales_volume"],
          p["price"], p["category"], p["fetch_time"]) for p in products]
    )
    conn.execute(
        "INSERT INTO crawl_logs (status, records_fetched, message) VALUES ('success', ?, '定时任务抓取')",
        (len(products),)
    )
    conn.commit()
    conn.close()


def log_error(message: str):
    conn = get_conn()
    conn.execute("INSERT INTO crawl_logs (status, records_fetched, message) VALUES ('error', 0, ?)", (message,))
    conn.commit()
    conn.close()


def query_products(keyword: str = "", category: str = "", start_date: str = "", end_date: str = "") -> pd.DataFrame:
    sql = "SELECT * FROM hot_products WHERE 1=1"
    params = []
    if keyword:
        sql += " AND product_name LIKE ?"
        params.append(f"%{keyword}%")
    if category:
        sql += " AND category = ?"
        params.append(category)
    if start_date:
        sql += " AND fetch_time >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND fetch_time <= ?"
        params.append(end_date + " 23:59:59")
    sql += " ORDER BY fetch_time DESC"
    conn = get_conn()
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


def get_latest_snapshot() -> pd.DataFrame:
    """最新一次抓取的数据快照"""
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT * FROM hot_products
        WHERE fetch_time = (SELECT MAX(fetch_time) FROM hot_products)
        ORDER BY hot_value DESC
    """, conn)
    conn.close()
    return df


def get_trend_data(product_name: str) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT DATE(fetch_time) as date, AVG(hot_value) as avg_hot, SUM(sales_volume) as total_sales
        FROM hot_products
        WHERE product_name = ?
        GROUP BY DATE(fetch_time)
        ORDER BY date
    """, conn, params=(product_name,))
    conn.close()
    return df


def get_categories() -> list:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM hot_products ORDER BY category")
    cats = [row[0] for row in cur.fetchall()]
    conn.close()
    return cats


def get_crawl_logs(limit: int = 20) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query(
        "SELECT * FROM crawl_logs ORDER BY created_at DESC LIMIT ?", conn, params=(limit,)
    )
    conn.close()
    return df


def get_stats() -> dict:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM hot_products")
    total = cur.fetchone()[0]
    cur.execute("SELECT COUNT(DISTINCT product_name) FROM hot_products")
    unique = cur.fetchone()[0]
    cur.execute("SELECT MAX(fetch_time) FROM hot_products")
    last_update = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM crawl_logs WHERE status='error'")
    errors = cur.fetchone()[0]
    conn.close()
    return {"total_records": total, "unique_products": unique, "last_update": last_update, "error_count": errors}
