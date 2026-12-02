import pandas as pd
from scipy.stats import kurtosis, skew


def calculate_statistics(frame):
    close = frame["Close"].dropna()
    returns = close.pct_change().dropna() * 100
    box_plot = None
    if not returns.empty:
        quantiles = returns.quantile([0, 0.25, 0.5, 0.75, 1])
        box_plot = {
            "min": float(quantiles.loc[0]),
            "q1": float(quantiles.loc[0.25]),
            "median": float(quantiles.loc[0.5]),
            "q3": float(quantiles.loc[0.75]),
            "max": float(quantiles.loc[1]),
        }
    return {
        "price": _summary(close),
        "daily_returns": _summary(returns),
        "return_boxplot": box_plot,
        "price_series": [{"date": date.strftime("%Y-%m-%d"), "value": float(value)} for date, value in close.items()],
        "return_series": [{"date": date.strftime("%Y-%m-%d"), "value": float(value)} for date, value in returns.items()],
    }


def _summary(series):
    if series.empty:
        return {key: None for key in ("mean", "median", "std", "variance", "min", "max", "skewness", "kurtosis")}
    return {
        "mean": float(series.mean()),
        "median": float(series.median()),
        "std": float(series.std()) if len(series) > 1 else 0.0,
        "variance": float(series.var()) if len(series) > 1 else 0.0,
        "min": float(series.min()),
        "max": float(series.max()),
        "skewness": float(skew(series, bias=False)) if len(series) > 2 else 0.0,
        "kurtosis": float(kurtosis(series, bias=False)) if len(series) > 3 else 0.0,
    }
