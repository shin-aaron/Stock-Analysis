import pandas as pd
class StockAnalyzer:
    def __init__(self, data):
        self.filtered = None
        self.data = data
    
    def filter_period(self, period):
        start = ""
        end = self.data.index.max()
        if period == "1W":
            start = end - pd.DateOffset(weeks=1)
        elif period == "1M":
            start = end - pd.DateOffset(months=1)
        elif period == "3M":
            start = end - pd.DateOffset(months=3)
        elif period == "6M":
            start = end - pd.DateOffset(months=6)
        elif period == "1Y":
            start = end - pd.DateOffset(years=1)
        elif period == "ALL":
            start = self.data.index.min()
        else:
            raise ValueError("Invalid period. Choose: 1W, 1M, 3M, 6M, 1Y, ALL")
        self.filtered = self.data.loc[start:end].copy()
        if len(self.filtered) < 3:
            raise ValueError("Select a longer period to calculate volatility.")
        return self.filtered

    def compare_with_spy(self, spy_data):
        # Align both stocks by trading date
        spy_close = spy_data["Close"].rename("SPY Close")

        df = self.filtered.join(spy_close, how="inner")
        df = df.dropna(subset=["Close", "SPY Close"]).sort_index()

        if len(df) < 3:
            raise ValueError("Need at least 3 shared trading dates.")

        # Normalize both prices to $100
        df["Stock Growth"] = df["Close"] / df["Close"].iloc[0] * 100
        df["SPY Growth"] = df["SPY Close"] / df["SPY Close"].iloc[0] * 100

        self.filtered = df

        # Calculate SPY total return
        spy_start = df["SPY Close"].iloc[0]
        spy_end = df["SPY Close"].iloc[-1]

        return (spy_end - spy_start) / spy_start * 100
    
    def calculate_moving_averages(self):
        for window in [50, 200]:
            self.filtered[f"MA{window}"] = (
                self.data["Close"].rolling(window=window).mean().reindex(self.filtered.index)
        )
            
    def calculate_daily_returns(self):
        self.filtered["Daily Return"] = (
            self.filtered["Close"].pct_change(fill_method=None) * 100
        )

    def get_summary(self):
        start_price=self.filtered["Close"].iloc[0]
        end_price=self.filtered['Close'].iloc[-1]
        total_return = ((end_price-start_price)/start_price)*100
        volatility = self.filtered["Daily Return"].std() * (252 ** 0.5)
        best_day = self.filtered['Daily Return'].max()
        best_date = self.filtered['Daily Return'].idxmax().strftime("%Y-%m-%d")
        worst_day = self.filtered['Daily Return'].min()
        worst_date = self.filtered['Daily Return'].idxmin().strftime("%Y-%m-%d")
        
        return {"start price": start_price, 
                "end price": end_price,
                "total return": total_return,
                "volatility": volatility,
                "best day": best_day,
                "best date": best_date,
                "worst day": worst_day,
                "worst date": worst_date}