import io
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

import app
from backend.data_cleaning import clean_market_data
from backend.report_generator import create_project_overview_pdf
from backend.returns_analysis import calculate_returns
from backend.volatility_analysis import calculate_volatility


def sample_market_data(rows=260):
    dates = pd.bdate_range("2023-01-02", periods=rows)
    close = pd.Series(
        18000 + np.arange(rows) * 4 + np.sin(np.arange(rows)) * 70,
        index=dates,
    )
    return pd.DataFrame(
        {
            "Open": close - 18,
            "High": close + 50,
            "Low": close - 45,
            "Close": close,
            "Volume": np.arange(rows) * 1000,
        },
        index=dates,
    )


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.frame = sample_market_data()
        self.client = app.app.test_client()
        self.market_data_patch = patch("app.get_market_data", return_value=self.frame)
        self.market_data_patch.start()
        self.addCleanup(self.market_data_patch.stop)

    def test_cleaning_drops_bad_and_duplicate_rows(self):
        raw = pd.DataFrame(
            {
                "Date": ["2024-01-02", "2024-01-02", "not-a-date"],
                "Open": [10, 11, 12], "High": [12, 13, 14],
                "Low": [9, 10, 11], "Close": [11, 12, 13],
                "Volume": [100, 200, 300],
            }
        )
        result = clean_market_data(raw)
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0]["Close"], 12)

    def test_returns_and_volatility_are_finite(self):
        result = calculate_returns(self.frame)
        risk = calculate_volatility(self.frame)
        self.assertEqual(result["summary"]["positive_days"] + result["summary"]["negative_days"] + result["summary"]["flat_days"], 259)
        self.assertTrue(np.isfinite(risk["summary"]["annualized_volatility"]))
        self.assertEqual(len(result["daily"]), 259)

    def test_project_overview_pdf_is_generated(self):
        self.assertTrue(create_project_overview_pdf().startswith(b"%PDF-"))

    def test_pages_apis_filters_and_exports(self):
        with patch("backend.data_fetcher.get_last_updated", return_value="2026-12-02T00:00:00+00:00"), \
             patch("backend.data_fetcher.get_data_source", return_value="Test fixture"):
            for path in ("/", "/market-data", "/returns", "/volatility", "/eda", "/statistics", "/about"):
                self.assertEqual(self.client.get(path).status_code, 200, path)
            for path in ("/api/health", "/api/overview", "/api/market", "/api/returns",
                         "/api/volatility", "/api/statistics", "/api/charts"):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200, path)
                self.assertIsNotNone(response.get_json())
            filtered = self.client.get("/api/market?start=2023-01-02&end=2023-02-01")
            self.assertEqual(filtered.get_json()["count"], 23)
            self.assertEqual(self.client.get("/api/market?start=not-a-date").status_code, 400)
            self.assertEqual(len(self.client.get("/api/statistics").get_json()["return_boxplot"]), 5)
            csv_response = self.client.get("/api/export.csv")
            self.assertTrue(csv_response.data.startswith(b"Date,Open,High,Low,Close,Volume"))
            ranged_csv = self.client.get("/api/export.csv?start=2023-01-02&end=2023-02-01")
            self.assertEqual(len(ranged_csv.data.decode().splitlines()), 24)
            pdf_response = self.client.get("/api/report.pdf")
            self.assertTrue(pdf_response.data.startswith(b"%PDF"))
            upload_response = self.client.post(
                "/api/upload",
                data={"file": (io.BytesIO(
                    b"Date,Open,High,Low,Close,Volume\n2024-01-02,100,110,90,105,1000\n"
                ), "market.csv")},
                content_type="multipart/form-data",
            )
            self.assertEqual(upload_response.status_code, 200, upload_response.get_json())


if __name__ == "__main__":
    unittest.main()
