import pandas as pd


REQUIRED_COLUMNS = ("Open", "High", "Low", "Close", "Volume")


def clean_market_data(data):
    """Normalize yfinance frames or uploaded CSV data into a clean OHLCV frame."""
    frame = data.copy()
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = [column[0] for column in frame.columns]
    if "Date" in frame.columns or "Datetime" in frame.columns:
        date_column = "Date" if "Date" in frame.columns else "Datetime"
        frame = frame.set_index(date_column)
    if frame.index.name is None and "date" in frame.columns:
        frame = frame.set_index("date")
    if not isinstance(frame.index, pd.DatetimeIndex) and frame.index.name is None:
        raise ValueError("A Date column is required in the CSV.")
    frame.index = pd.to_datetime(frame.index, errors="coerce", utc=True).tz_convert(None)
    frame = frame.loc[~frame.index.isna()]
    frame.index = frame.index.normalize()
    frame.columns = [str(column).strip().title() for column in frame.columns]
    if "Adj Close" in frame.columns and "Close" not in frame.columns:
        frame["Close"] = frame["Adj Close"]
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError("CSV must include Open, High, Low, Close and Volume columns.")
    frame = frame.loc[:, list(REQUIRED_COLUMNS)].apply(pd.to_numeric, errors="coerce")
    frame = frame.dropna(subset=["Open", "High", "Low", "Close"])
    frame = frame[frame["Close"] > 0]
    frame = frame[~frame.index.duplicated(keep="last")].sort_index()
    frame["Volume"] = frame["Volume"].fillna(0).clip(lower=0)
    return frame
