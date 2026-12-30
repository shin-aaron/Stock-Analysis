import yfinance as yf
from datetime import date, timedelta
class StockFetcher:
    def __init__(self, ticker="AAPL", start="2020-01-01", end="2025-12-31"):
        self.ticker = ticker.strip().upper()
        self.start = date.fromisoformat(start)
        self.end = date.fromisoformat(end)
        self.data = None

        if self.start > self.end:
            raise ValueError("Start date cannot be after end date.")

    def fetch(self):
        df = yf.download(
            self.ticker,
            start=self.start,
            end=self.end + timedelta(days=1),
            auto_adjust=True,
            multi_level_index=False,
            progress=False
        )

        if df is None or df.empty:
            raise ValueError("No data found. Check ticker and dates.")

        self.data = df[["Close", "Volume", "High", "Low"]].copy()
        return self.data