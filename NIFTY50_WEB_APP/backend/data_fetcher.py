from datetime import datetime, timezone
from threading import Lock

import yfinance as yf

from backend.data_cleaning import clean_market_data

_lock = Lock()
_cached_frame = None
_last_updated = None
_data_source = "Yahoo Finance · latest available"
_cache_seconds = 900


def get_market_data(force_refresh=False):
    global _cached_frame, _last_updated, _data_source
    with _lock:
        fresh = (
            _cached_frame is not None
            and _last_updated is not None
            and (datetime.now(timezone.utc) - _last_updated).total_seconds() < _cache_seconds
        )
        if fresh and not force_refresh:
            return _cached_frame.copy()
        try:
            downloaded = yf.download(
                "^NSEI", period="max", interval="1d", auto_adjust=False,
                progress=False, threads=False, timeout=20,
            )
            frame = clean_market_data(downloaded)
            if frame.empty:
                raise RuntimeError("Yahoo Finance returned no NIFTY 50 history.")
            _cached_frame = frame
            _last_updated = datetime.now(timezone.utc)
            _data_source = "Yahoo Finance · latest available (market data is delayed)"
            return frame.copy()
        except Exception as exc:
            if _cached_frame is not None:
                if force_refresh:
                    raise RuntimeError(
                        "Could not refresh data from Yahoo Finance. Your last successful dataset is still available."
                    ) from exc
                _data_source = "Cached data · Yahoo Finance unavailable"
                return _cached_frame.copy()
            raise RuntimeError(
                "Unable to fetch NIFTY 50 data from Yahoo Finance. Try again or upload a valid OHLCV CSV."
            ) from exc


def set_uploaded_data(frame):
    global _cached_frame, _last_updated, _data_source
    with _lock:
        _cached_frame = clean_market_data(frame)
        _last_updated = datetime.now(timezone.utc)
        _data_source = "User-uploaded CSV · historical data"


def get_last_updated():
    return _last_updated.isoformat() if _last_updated else None


def get_data_source():
    return _data_source
