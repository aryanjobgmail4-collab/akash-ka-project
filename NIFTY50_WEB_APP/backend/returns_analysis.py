import numpy as np
import pandas as pd


def calculate_returns(frame):
    close = frame["Close"].dropna()
    daily = close.pct_change().dropna()
    weekly = close.resample("W-FRI").last().pct_change().dropna()
    monthly = close.resample("ME").last().pct_change().dropna()
    annual = close.resample("YE").last().pct_change().dropna()
    cumulative = (1 + daily).cumprod() - 1
    return {
        "summary": {
            "average_daily": _mean(daily) * 100,
            "average_weekly": _mean(weekly) * 100,
            "average_monthly": _mean(monthly) * 100,
            "average_annual": _mean(annual) * 100,
            "positive_days": int((daily > 0).sum()),
            "negative_days": int((daily < 0).sum()),
            "flat_days": int((daily == 0).sum()),
            "total_return": float((close.iloc[-1] / close.iloc[0] - 1) * 100) if len(close) > 1 else 0,
            "best_day": float(daily.max() * 100) if len(daily) else None,
            "worst_day": float(daily.min() * 100) if len(daily) else None,
        },
        "daily": _records(daily * 100),
        "weekly": _records(weekly * 100),
        "monthly": _records(monthly * 100),
        "annual": _records(annual * 100),
        "cumulative": _records(cumulative * 100),
    }


def _mean(values):
    return float(np.mean(values)) if len(values) else 0.0


def _records(values):
    return [{"date": date.strftime("%Y-%m-%d"), "return": float(value)} for date, value in values.items()]
