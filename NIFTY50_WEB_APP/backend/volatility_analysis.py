import numpy as np
import pandas as pd


def calculate_volatility(frame):
    daily = frame["Close"].pct_change().dropna()
    annualized = daily.std() * np.sqrt(252) * 100 if len(daily) > 1 else 0.0
    daily_vol = daily.std() * 100 if len(daily) > 1 else 0.0
    rolling20 = daily.rolling(20).std() * np.sqrt(252) * 100
    rolling50 = daily.rolling(50).std() * np.sqrt(252) * 100
    volatility = rolling20.dropna()
    high_date = volatility.idxmax() if len(volatility) else None
    low_date = volatility.idxmin() if len(volatility) else None
    current = float(volatility.iloc[-1]) if len(volatility) else None
    return {
        "summary": {
            "daily_volatility": float(daily_vol),
            "annualized_volatility": float(annualized),
            "rolling_20_current": current,
            "rolling_50_current": float(rolling50.dropna().iloc[-1]) if rolling50.notna().any() else None,
            "high_period": {"date": high_date.strftime("%Y-%m-%d"), "value": float(volatility.max())} if high_date is not None else None,
            "low_period": {"date": low_date.strftime("%Y-%m-%d"), "value": float(volatility.min())} if low_date is not None else None,
            "risk_level": "Elevated" if annualized >= 25 else "Moderate" if annualized >= 15 else "Lower",
            "interpretation": "Annualized volatility estimates the typical range of price movement. Higher values mean a bumpier ride, not a forecast of direction.",
        },
        "daily": _records(daily * 100),
        "rolling_20": _records(rolling20),
        "rolling_50": _records(rolling50),
    }


def _records(values):
    return [{"date": date.strftime("%Y-%m-%d"), "value": None if pd.isna(value) else float(value)} for date, value in values.items()]
