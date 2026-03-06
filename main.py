import os, sys, secrets
from typing import Optional
from datetime import date

from fastapi import FastAPI, HTTPException, Depends, Header, Query, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(__file__))

from utils.database import (
    init_db, get_stats, get_latest_snapshot,
    get_trend_data, query_products, get_categories, get_crawl_logs,
)
from utils.auth import authenticate, change_password
from utils.auth import add_user as _add_user
from utils.analyzer import (
    get_top_products, get_category_summary,
    identify_hot_spots, compute_rank_change,
)
from utils.scheduler import start_scheduler, stop_scheduler, trigger_now, is_running, get_next_run
from utils.exporter import to_csv_bytes, to_json_bytes
from utils.cleaner import clean_dataframe

app = FastAPI(title="抖音电商热点平台 API")

_tokens: dict = {}  # token -> username


# ── Models ─────────────────────────────────────────────────────────────────────

class LoginReq(BaseModel):
    username: str
    password: str

class ChangePwReq(BaseModel):
    old_password: str
    new_password: str

class AddUserReq(BaseModel):
    username: str
    password: str


# ── Auth helper ────────────────────────────────────────────────────────────────

def get_user(authorization: Optional[str] = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "请先登录")
    user = _tokens.get(authorization[7:])
    if not user:
        raise HTTPException(401, "Token 无效或已过期")
    return user


# ── Auth ───────────────────────────────────────────────────────────────────────

@app.post("/api/auth/login")
def login(req: LoginReq):
    if not authenticate(req.username, req.password):
        raise HTTPException(401, "用户名或密码错误")
    token = secrets.token_hex(32)
    _tokens[token] = req.username
    return {"token": token, "username": req.username}

@app.post("/api/auth/logout")
def logout(authorization: Optional[str] = Header(None)):
    if authorization and authorization.startswith("Bearer "):
        _tokens.pop(authorization[7:], None)
    return {"ok": True}


# ── Dashboard ──────────────────────────────────────────────────────────────────

@app.get("/api/dashboard/stats")
def stats(user: str = Depends(get_user)):
    return get_stats()

@app.get("/api/dashboard/top-products")
def top_products(n: int = 10, user: str = Depends(get_user)):
    df = get_latest_snapshot()
    return get_top_products(df, n).to_dict(orient="records")

@app.get("/api/dashboard/categories")
def categories_summary(user: str = Depends(get_user)):
    df = get_latest_snapshot()
    return get_category_summary(df).to_dict(orient="records")


# ── Analysis ───────────────────────────────────────────────────────────────────

@app.get("/api/analysis/hot-spots")
def hot_spots(threshold: int = 80, category: str = "", user: str = Depends(get_user)):
    df = get_latest_snapshot()
    if category:
        df = df[df["category"] == category]
    result = identify_hot_spots(df, threshold)
    return result.fillna("").to_dict(orient="records")

@app.get("/api/analysis/rank-changes")
def rank_changes(user: str = Depends(get_user)):
    df = query_products()
    result = compute_rank_change(df)
    return result.fillna(0).to_dict(orient="records")


# ── Trends ─────────────────────────────────────────────────────────────────────

@app.get("/api/trends/line")
def trends_line(names: str = Query(""), user: str = Depends(get_user)):
    product_names = [n.strip() for n in names.split(",") if n.strip()]
    return {name: get_trend_data(name).to_dict(orient="records") for name in product_names}

@app.get("/api/trends/bar")
def trends_bar(category: str = "", n: int = 10, user: str = Depends(get_user)):
    df = query_products()
    if df.empty:
        return []
    latest = df["fetch_time"].max()
    df = df[df["fetch_time"] == latest]
    if category:
        df = df[df["category"] == category]
    return df.nlargest(n, "hot_value").to_dict(orient="records")

@app.get("/api/products/names")
def product_names_list(user: str = Depends(get_user)):
    df = query_products()
    return sorted(df["product_name"].unique().tolist())

@app.get("/api/categories")
def categories_list(user: str = Depends(get_user)):
    return get_categories()


# ── Search ─────────────────────────────────────────────────────────────────────

@app.get("/api/search")
def search(
    keyword: str = "", category: str = "",
    start_date: str = "", end_date: str = "",
    user: str = Depends(get_user),
):
    df = query_products(keyword=keyword, category=category, start_date=start_date, end_date=end_date)
    return clean_dataframe(df).fillna("").to_dict(orient="records")


# ── Export ─────────────────────────────────────────────────────────────────────

@app.get("/api/export/csv")
def export_csv(
    keyword: str = "", category: str = "",
    start_date: str = "", end_date: str = "",
    authorization: Optional[str] = Header(None),
):
    get_user(authorization)
    df = query_products(keyword=keyword, category=category, start_date=start_date, end_date=end_date)
    return Response(
        content=to_csv_bytes(clean_dataframe(df)),
        media_type="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": f"attachment; filename=douyin_hot_{date.today()}.csv"},
    )

@app.get("/api/export/json")
def export_json(
    keyword: str = "", category: str = "",
    start_date: str = "", end_date: str = "",
    authorization: Optional[str] = Header(None),
):
    get_user(authorization)
    df = query_products(keyword=keyword, category=category, start_date=start_date, end_date=end_date)
    return Response(
        content=to_json_bytes(clean_dataframe(df)),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=douyin_hot_{date.today()}.json"},
    )


# ── System ─────────────────────────────────────────────────────────────────────

@app.get("/api/system/status")
def system_status(user: str = Depends(get_user)):
    return {"running": is_running(), "next_run": get_next_run(), **get_stats()}

@app.get("/api/system/logs")
def system_logs(user: str = Depends(get_user)):
    return get_crawl_logs(50).fillna("").to_dict(orient="records")

@app.post("/api/system/trigger")
def trigger(user: str = Depends(get_user)):
    trigger_now()
    return {"ok": True, "message": "数据抓取完成"}

@app.post("/api/system/scheduler/start")
def sched_start(user: str = Depends(get_user)):
    start_scheduler()
    return {"ok": True}

@app.post("/api/system/scheduler/stop")
def sched_stop(user: str = Depends(get_user)):
    stop_scheduler()
    return {"ok": True}


# ── User management ────────────────────────────────────────────────────────────

@app.post("/api/user/change-password")
def change_pw(req: ChangePwReq, user: str = Depends(get_user)):
    ok, msg = change_password(user, req.old_password, req.new_password)
    if not ok:
        raise HTTPException(400, msg)
    return {"message": msg}

@app.post("/api/user/add")
def add_user_ep(req: AddUserReq, user: str = Depends(get_user)):
    ok, msg = _add_user(req.username, req.password)
    if not ok:
        raise HTTPException(400, msg)
    return {"message": msg}


# ── Predict ────────────────────────────────────────────────────────────────────

@app.get("/api/predict/trend")
def predict_trend(product: str, days: int = 7, user: str = Depends(get_user)):
    from utils.predictor import predict_hot_trend
    return predict_hot_trend(product, days)


# ── NLP / WordCloud ────────────────────────────────────────────────────────────

@app.get("/api/nlp/wordcloud")
def nlp_wordcloud(category: str = "", user: str = Depends(get_user)):
    from utils.nlp_analyzer import generate_wordcloud_data
    df = get_latest_snapshot()
    if category:
        df = df[df["category"] == category]
    return generate_wordcloud_data(df)

@app.get("/api/nlp/keywords")
def nlp_keywords(category: str = "", n: int = 20, user: str = Depends(get_user)):
    from utils.nlp_analyzer import get_keyword_freq
    df = get_latest_snapshot()
    if category:
        df = df[df["category"] == category]
    return get_keyword_freq(df, n)


# ── Data Warehouse ──────────────────────────────────────────────────────────────

@app.post("/api/warehouse/etl")
def warehouse_etl(user: str = Depends(get_user)):
    from utils.warehouse import run_etl_pipeline
    count = run_etl_pipeline()
    return {"ok": True, "message": f"ETL 完成，共处理 {count} 条记录"}

@app.get("/api/warehouse/stats")
def warehouse_stats(user: str = Depends(get_user)):
    from utils.warehouse import get_warehouse_stats
    return get_warehouse_stats()

@app.get("/api/warehouse/layer/{layer}")
def warehouse_layer(layer: str, user: str = Depends(get_user)):
    from utils.warehouse import get_layer_data
    df = get_layer_data(layer)
    return df.fillna("").to_dict(orient="records")


# ── Startup & static files ─────────────────────────────────────────────────────

@app.on_event("startup")
def on_startup():
    init_db()
    start_scheduler()

app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static"), html=True), name="static")
