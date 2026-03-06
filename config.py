import os

# 抖音开放平台配置（填入你的真实 Key）
DOUYIN_APP_KEY = os.getenv("DOUYIN_APP_KEY", "your_app_key_here")
DOUYIN_APP_SECRET = os.getenv("DOUYIN_APP_SECRET", "your_app_secret_here")
DOUYIN_API_BASE = "https://www.reduxingtui.com/commodity"

# 数据库
DB_PATH = os.path.join(os.path.dirname(__file__), "douyin_hot.db")

# 定时任务间隔（分钟）
FETCH_INTERVAL_MINUTES = 30

# 导出目录
EXPORT_DIR = os.path.join(os.path.dirname(__file__), "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)
