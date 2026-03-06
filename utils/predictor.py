"""
热度预测模块
优先使用 Holt 指数平滑法，数据不足时降级为线性回归
"""
import numpy as np
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


def predict_hot_trend(product_name: str, forecast_days: int = 7) -> dict:
    from utils.database import get_trend_data
    df = get_trend_data(product_name)

    if df.empty:
        return {"error": "暂无该商品的历史数据"}

    historical_vals = df["avg_hot"].values.astype(float).tolist()
    historical_dates = df["date"].tolist()

    if len(historical_vals) < 2:
        return {"error": "历史数据不足（至少需要2天）"}

    # 生成未来日期
    last_date = pd.to_datetime(historical_dates[-1])
    future_dates = [
        (last_date + pd.Timedelta(days=i + 1)).strftime("%Y-%m-%d")
        for i in range(forecast_days)
    ]

    # 尝试 Holt 指数平滑
    method = "线性回归"
    forecast = []
    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        trend_mode = "add" if len(historical_vals) >= 4 else None
        model = ExponentialSmoothing(historical_vals, trend=trend_mode, seasonal=None)
        fit = model.fit(optimized=True)
        forecast = fit.forecast(forecast_days).tolist()
        method = "Holt 指数平滑"
    except Exception:
        pass

    if not forecast:
        # 线性回归兜底
        x = np.arange(len(historical_vals))
        coeffs = np.polyfit(x, historical_vals, 1)
        x_future = np.arange(len(historical_vals), len(historical_vals) + forecast_days)
        forecast = np.polyval(coeffs, x_future).tolist()

    forecast = [max(0.0, v) for v in forecast]

    # 置信区间：随预测步数逐渐扩大
    std = float(np.std(historical_vals)) if len(historical_vals) > 1 else abs(forecast[0]) * 0.1
    ci_upper = [forecast[i] + std * (1 + 0.12 * i) for i in range(forecast_days)]
    ci_lower = [max(0.0, forecast[i] - std * (1 + 0.12 * i)) for i in range(forecast_days)]

    # 趋势百分比
    trend_pct = 0.0
    if forecast and abs(forecast[0]) > 0:
        trend_pct = round((forecast[-1] - forecast[0]) / abs(forecast[0]) * 100, 1)

    return {
        "product_name": product_name,
        "method": method,
        "trend_pct": trend_pct,
        "historical": [{"date": d, "value": round(v)} for d, v in zip(historical_dates, historical_vals)],
        "forecast":   [{"date": d, "value": round(v)} for d, v in zip(future_dates, forecast)],
        "ci_upper":   [{"date": d, "value": round(v)} for d, v in zip(future_dates, ci_upper)],
        "ci_lower":   [{"date": d, "value": round(v)} for d, v in zip(future_dates, ci_lower)],
    }
