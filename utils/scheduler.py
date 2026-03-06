from apscheduler.schedulers.background import BackgroundScheduler
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import FETCH_INTERVAL_MINUTES

_scheduler = BackgroundScheduler(timezone="Asia/Shanghai")

def get_scheduler() -> BackgroundScheduler:
    return _scheduler


def fetch_and_store():
    from utils.douyin_api import JDAPIClient
    from utils.cleaner import clean_products
    from utils.database import save_products, log_error
    try:
        client = JDAPIClient()
        client.get_access_token()
        products = client.get_hot_products(count=20)
        cleaned = clean_products(products)
        save_products(cleaned)
    except Exception as e:
        log_error(str(e))


def start_scheduler(interval_minutes: int = FETCH_INTERVAL_MINUTES):
    scheduler = get_scheduler()
    if not scheduler.running:
        scheduler.add_job(
            fetch_and_store,
            "interval",
            minutes=interval_minutes,
            id="fetch_job",
            replace_existing=True,
        )
        scheduler.start()


def stop_scheduler():
    scheduler = get_scheduler()
    if scheduler.running:
        scheduler.shutdown(wait=False)


def trigger_now():
    fetch_and_store()


def is_running() -> bool:
    return get_scheduler().running


def get_next_run() -> str:
    scheduler = get_scheduler()
    if not scheduler.running:
        return "未运行"
    job = scheduler.get_job("fetch_job")
    if job and job.next_run_time:
        return job.next_run_time.strftime("%Y-%m-%d %H:%M:%S")
    return "未知"
