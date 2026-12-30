"""Trailing price features shared by training and inference."""

import pandas as pd

FEATURES = ["MA7", "MA30", "Daily_Return", "Volatility", "RSI"]


class FeatureEngineer:
    def build_features(self, df):
        if "Close" not in df or not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("Expected Close prices indexed by trading date.")
        if df.index.hasnans or not df.index.is_unique or not df.index.is_monotonic_increasing:
            raise ValueError("Dates must be valid, unique and in increasing order.")

        data = df.copy()
        close = data["Close"]
        if not ((close > 0) & (close < float("inf"))).fillna(False).all():
            raise ValueError("Adjusted closes must be finite and positive.")

        data["MA7"] = close.rolling(7).mean()
        data["MA30"] = close.rolling(30).mean()
        data["Daily_Return"] = close.pct_change(fill_method=None) * 100
        data["Volatility"] = data["Daily_Return"].rolling(14).std()
        data["RSI"] = self._calculate_rsi(close)
        return data.dropna(subset=FEATURES).copy()

    def _calculate_rsi(self, series, period=14):
        """Simple rolling RSI. Treat an entirely flat window as neutral."""
        delta = series.diff()
        gain = delta.clip(lower=0).rolling(period).mean()
        loss = (-delta.clip(upper=0)).rolling(period).mean()
        total = gain + loss
        return (100 * gain / total).mask(total == 0, 50.0)
