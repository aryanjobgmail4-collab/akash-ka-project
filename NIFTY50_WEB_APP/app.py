from io import BytesIO

import pandas as pd
from flask import Flask, jsonify, render_template, request, send_file

from backend.data_cleaning import clean_market_data
from backend.data_fetcher import get_market_data, set_uploaded_data
from backend.returns_analysis import calculate_returns
from backend.report_generator import create_pdf_report
from backend.statistics import calculate_statistics
from backend.volatility_analysis import calculate_volatility

app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static",
)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024

PAGES = {
    "/": ("index.html", "Overview"),
    "/market-data": ("market_data.html", "Market Data"),
    "/returns": ("returns.html", "Returns Analysis"),
    "/volatility": ("volatility.html", "Volatility"),
    "/eda": ("eda.html", "Explore"),
    "/statistics": ("statistics.html", "Statistics"),
    "/about": ("about.html", "Project"),
}


def _data_or_error():
    try:
        return get_market_data(), None
    except (RuntimeError, ValueError, OSError) as exc:
        return None, str(exc)


def _json_data(frame):
    result = frame.copy()
    result.index = pd.to_datetime(result.index).strftime("%Y-%m-%d")
    result.index.name = "date"
    return result.replace([float("inf"), float("-inf")], pd.NA).where(
        pd.notna(result), None
    ).reset_index().to_dict(orient="records")


def _range(frame):
    start = request.args.get("start")
    end = request.args.get("end")
    filtered = frame
    if start:
        parsed_start = pd.to_datetime(start, errors="coerce")
        if pd.isna(parsed_start):
            raise ValueError("Invalid start date; use YYYY-MM-DD.")
        filtered = filtered.loc[filtered.index >= parsed_start]
    if end:
        parsed_end = pd.to_datetime(end, errors="coerce")
        if pd.isna(parsed_end):
            raise ValueError("Invalid end date; use YYYY-MM-DD.")
        filtered = filtered.loc[filtered.index <= parsed_end]
    return filtered


@app.errorhandler(ValueError)
def invalid_request(exc):
    return jsonify({"error": str(exc)}), 400


@app.get("/")
def home():
    return render_template("index.html", active_page="/", page_title="Overview")


@app.get("/<path:page>")
def page(page):
    route = "/" + page
    if route not in PAGES:
        return render_template("404.html"), 404
    template, title = PAGES[route]
    return render_template(template, active_page=route, page_title=title)


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "NIFTY 50 analytics"})


@app.get("/api/overview")
def overview():
    frame, error = _data_or_error()
    if error:
        return jsonify({"error": error, "source": "unavailable"}), 503
    data = _range(frame)
    if data.empty:
        return jsonify({"error": "No market data available for this date range."}), 404
    latest = data.iloc[-1]
    previous = data.iloc[-2] if len(data) > 1 else latest
    change = float(latest["Close"] - previous["Close"])
    change_pct = change / float(previous["Close"]) * 100 if previous["Close"] else 0
    from backend.data_fetcher import get_last_updated, get_data_source
    return jsonify({
        "latest": {key.lower().replace(" ", "_"): _finite(value) for key, value in latest.items()},
        "date": data.index[-1].strftime("%Y-%m-%d"),
        "previous_close": _finite(previous["Close"]),
        "change": change,
        "change_percent": change_pct,
        "day_high": _finite(latest["High"]),
        "day_low": _finite(latest["Low"]),
        "history": _json_data(data[["Open", "High", "Low", "Close", "Volume"]]),
        "updated_at": get_last_updated(),
        "source": get_data_source(),
    })


def _finite(value):
    return float(value) if pd.notna(value) else None


@app.get("/api/market")
def market_data():
    frame, error = _data_or_error()
    if error:
        return jsonify({"error": error}), 503
    data = _range(frame)
    return jsonify({"data": _json_data(data), "count": len(data)})


@app.get("/api/returns")
def returns():
    frame, error = _data_or_error()
    if error:
        return jsonify({"error": error}), 503
    data = _range(frame)
    result = calculate_returns(data)
    return jsonify(result)


@app.get("/api/volatility")
def volatility():
    frame, error = _data_or_error()
    if error:
        return jsonify({"error": error}), 503
    return jsonify(calculate_volatility(_range(frame)))


@app.get("/api/statistics")
def statistics():
    frame, error = _data_or_error()
    if error:
        return jsonify({"error": error}), 503
    return jsonify(calculate_statistics(_range(frame)))


@app.get("/api/charts")
def charts():
    frame, error = _data_or_error()
    if error:
        return jsonify({"error": error}), 503
    data = _range(frame)
    if data.empty:
        return jsonify({"error": "No data available."}), 404
    close = data["Close"]
    daily = close.pct_change().dropna()
    monthly = close.resample("ME").last().pct_change().dropna()
    annual = close.resample("YE").last().pct_change().dropna()
    rolling = daily.rolling(20).std() * (252 ** 0.5) * 100
    monthly_returns = close.pct_change().dropna().groupby(
        close.pct_change().dropna().index.to_period("M")
    ).apply(lambda values: (1 + values).prod() - 1)
    return jsonify({
        "dates": data.index.strftime("%Y-%m-%d").tolist(),
        "close": _series(close),
        "sma20": _series(close.rolling(20).mean()),
        "sma50": _series(close.rolling(50).mean()),
        "sma200": _series(close.rolling(200).mean()),
        "daily_returns": {"dates": daily.index.strftime("%Y-%m-%d").tolist(), "values": _series(daily * 100)},
        "monthly_returns": {"labels": [str(v) for v in monthly_returns.index], "values": _series(monthly_returns * 100)},
        "annual_returns": {"labels": annual.index.strftime("%Y").tolist(), "values": _series(annual * 100)},
        "rolling_volatility": {"dates": rolling.index.strftime("%Y-%m-%d").tolist(), "values": _series(rolling)},
        "return_distribution": _series(daily * 100),
        "monthly_performance": {
            "labels": [str(v) for v in monthly.index],
            "values": _series(monthly * 100),
        },
        "correlation": _correlation(data),
    })


def _series(values):
    return [None if pd.isna(value) else float(value) for value in values]


def _correlation(data):
    columns = [column for column in ("Open", "High", "Low", "Close", "Volume") if column in data]
    corr = data[columns].corr()
    return {"labels": columns, "values": [[_finite(value) for value in row] for row in corr.values]}


@app.post("/api/refresh")
def refresh():
    try:
        frame = get_market_data(force_refresh=True)
        return jsonify({"message": "Market data refreshed.", "rows": len(frame)})
    except (RuntimeError, ValueError, OSError) as exc:
        return jsonify({"error": str(exc)}), 503


@app.post("/api/upload")
def upload():
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Choose a CSV file to upload."}), 400
    if not uploaded.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are supported."}), 400
    try:
        frame = clean_market_data(pd.read_csv(uploaded))
        if frame.empty:
            return jsonify({"error": "The CSV does not contain valid market rows."}), 400
        set_uploaded_data(frame)
        return jsonify({"message": "CSV data loaded successfully.", "rows": len(frame)})
    except (ValueError, KeyError, pd.errors.ParserError) as exc:
        return jsonify({"error": "Could not read the CSV: " + str(exc)}), 400


@app.get("/api/export.csv")
def export_csv():
    frame, error = _data_or_error()
    if error:
        return jsonify({"error": error}), 503
    frame = _range(frame)
    output = BytesIO(frame.to_csv(index_label="Date").encode("utf-8"))
    return send_file(output, mimetype="text/csv", as_attachment=True, download_name="nifty50_market_data.csv")


@app.get("/api/report.pdf")
def export_pdf():
    frame, error = _data_or_error()
    if error:
        return jsonify({"error": error}), 503
    frame = _range(frame)
    if frame.empty:
        return jsonify({"error": "No market data available for this date range."}), 404
    try:
        content = create_pdf_report(frame)
    except (RuntimeError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 500
    return send_file(BytesIO(content), mimetype="application/pdf", as_attachment=True, download_name="nifty50_analysis_report.pdf")


if __name__ == "__main__":
    app.run(debug=False, port=5000)
