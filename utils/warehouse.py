"""
数据仓库模块：ODS → DWD → DWS → ADS 四层 ETL
ODS: 原始数据层（hot_products 表）
DWD: 数据明细层（清洗标准化）
DWS: 数据汇总层（按日期×品类聚合）
ADS: 应用数据层（热门榜单，可直接对外展示）
"""
import sqlite3
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import DB_PATH


def init_warehouse_tables():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        -- DWD：数据明细层
        CREATE TABLE IF NOT EXISTS dwd_products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id  TEXT,
            product_name TEXT NOT NULL,
            hot_value   INTEGER,
            sales_volume INTEGER,
            price       REAL,
            category    TEXT,
            stat_date   DATE,
            stat_hour   INTEGER,
            etl_time    DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        -- DWS：数据汇总层（按日期+品类）
        CREATE TABLE IF NOT EXISTS dws_daily_stats (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            stat_date     DATE    NOT NULL,
            category      TEXT    NOT NULL,
            product_count INTEGER,
            avg_hot_value REAL,
            max_hot_value INTEGER,
            min_hot_value INTEGER,
            total_sales   INTEGER,
            avg_price     REAL,
            etl_time      DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(stat_date, category)
        );

        -- ADS：应用数据层（热度排行榜）
        CREATE TABLE IF NOT EXISTS ads_hot_rank (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            rank_date    DATE NOT NULL,
            product_name TEXT NOT NULL,
            category     TEXT,
            hot_rank     INTEGER,
            sales_rank   INTEGER,
            hot_value    INTEGER,
            sales_volume INTEGER,
            heat_level   TEXT,
            etl_time     DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(rank_date, product_name)
        );
    """)
    conn.commit()
    conn.close()


def run_etl_pipeline() -> int:
    """执行完整 ETL：ODS -> DWD -> DWS -> ADS，返回 DWD 记录数"""
    conn = sqlite3.connect(DB_PATH)

    # ── ODS → DWD（清洗：去空、去负值、标准化字段）──────────────────────────
    conn.execute("DELETE FROM dwd_products")
    conn.execute("""
        INSERT INTO dwd_products
            (product_id, product_name, hot_value, sales_volume, price, category, stat_date, stat_hour)
        SELECT
            product_id,
            TRIM(product_name),
            MAX(0, CAST(hot_value   AS INTEGER)),
            MAX(0, CAST(sales_volume AS INTEGER)),
            ROUND(MAX(0.0, CAST(price AS REAL)), 2),
            category,
            DATE(fetch_time),
            CAST(STRFTIME('%H', fetch_time) AS INTEGER)
        FROM hot_products
        WHERE LENGTH(TRIM(product_name)) > 0
          AND CAST(hot_value AS INTEGER) > 0
    """)

    # ── DWD → DWS（按日期+品类聚合）────────────────────────────────────────
    conn.execute("DELETE FROM dws_daily_stats")
    conn.execute("""
        INSERT OR REPLACE INTO dws_daily_stats
            (stat_date, category, product_count, avg_hot_value,
             max_hot_value, min_hot_value, total_sales, avg_price)
        SELECT
            stat_date,
            category,
            COUNT(DISTINCT product_name)          AS product_count,
            ROUND(AVG(hot_value), 0)              AS avg_hot_value,
            MAX(hot_value)                         AS max_hot_value,
            MIN(hot_value)                         AS min_hot_value,
            SUM(sales_volume)                      AS total_sales,
            ROUND(AVG(price), 2)                   AS avg_price
        FROM dwd_products
        GROUP BY stat_date, category
    """)

    # ── DWS → ADS（取最新日期，生成热度+销量排行榜）────────────────────────
    conn.execute("DELETE FROM ads_hot_rank")
    conn.execute("""
        INSERT INTO ads_hot_rank
            (rank_date, product_name, category, hot_rank, sales_rank,
             hot_value, sales_volume, heat_level)
        SELECT
            base.stat_date,
            base.product_name,
            base.category,
            (SELECT COUNT(*) + 1 FROM dwd_products d2
             WHERE d2.stat_date = base.stat_date
               AND d2.hot_value > base.hot_value)   AS hot_rank,
            (SELECT COUNT(*) + 1 FROM dwd_products d2
             WHERE d2.stat_date = base.stat_date
               AND d2.sales_volume > base.sales_volume) AS sales_rank,
            base.hot_value,
            base.sales_volume,
            CASE
                WHEN base.hot_value >= 800000 THEN '超爆'
                WHEN base.hot_value >= 500000 THEN '爆款'
                WHEN base.hot_value >= 200000 THEN '热门'
                ELSE '普通'
            END AS heat_level
        FROM (
            SELECT product_name, category, stat_date,
                   MAX(hot_value)    AS hot_value,
                   MAX(sales_volume) AS sales_volume
            FROM dwd_products
            WHERE stat_date = (SELECT MAX(stat_date) FROM dwd_products)
            GROUP BY product_name
        ) base
        ORDER BY hot_rank
    """)

    conn.commit()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM dwd_products")
    count = cur.fetchone()[0]
    conn.close()
    return count


def get_layer_data(layer: str) -> pd.DataFrame:
    table_map = {
        "ods": "hot_products",
        "dwd": "dwd_products",
        "dws": "dws_daily_stats",
        "ads": "ads_hot_rank",
    }
    table = table_map.get(layer)
    if not table:
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(f"SELECT * FROM {table} ORDER BY id DESC LIMIT 100", conn)
    conn.close()
    return df


def get_warehouse_stats() -> dict:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    result = {}
    for key, table in [("ods", "hot_products"), ("dwd", "dwd_products"),
                        ("dws", "dws_daily_stats"), ("ads", "ads_hot_rank")]:
        try:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            result[key] = cur.fetchone()[0]
        except Exception:
            result[key] = 0
    conn.close()
    return result
