# NIFTY 50 Stock Market Analytics

A Flask-based financial analytics dashboard for historical NIFTY 50 (`^NSEI`) data. It fetches daily OHLCV prices from Yahoo Finance, caches successful data in memory, and clearly labels the feed as delayed/latest available rather than real-time.

## Run locally

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The first request to a data-backed page/API fetches the Yahoo Finance history. If the provider is unavailable, upload a CSV with `Date,Open,High,Low,Close,Volume` columns from the dashboard. Uploaded data is held in memory until the server restarts.

## Pages and API

Pages: Overview, Market Data, Returns, Volatility, Explore, Statistics, Project.

API: `GET /api/health`, `/api/overview`, `/api/market`, `/api/returns`, `/api/volatility`, `/api/statistics`, `/api/charts`; `POST /api/refresh`, `/api/upload`; `GET /api/export.csv`, `/api/report.pdf`. Data APIs accept optional `start=YYYY-MM-DD&end=YYYY-MM-DD`.

The CSV and PDF export the currently loaded historical series. No live trading, investment advice, or fabricated prices are provided. Chart.js is loaded from its public CDN; market prices and analytics are served by Flask.
