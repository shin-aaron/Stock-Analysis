import pandas as pd
from fetcher import StockFetcher
from analyzer import StockAnalyzer
from visualizer import StockVisualizer


def main():
    ticker = input("Enter stock ticker: ").strip().upper()
    start = input("Enter start date (YYYY-MM-DD): ").strip()
    end = input("Enter end date (YYYY-MM-DD): ").strip()
    period = input("Choose period (1W, 1M, 3M, 6M, 1Y, ALL): ").strip().upper()

    try:
        # Fetch data
        fetcher_obj = StockFetcher(ticker, start, end)
        data = fetcher_obj.fetch()

        # Analyze data
        analyzer_obj = StockAnalyzer(data)
        analyzer_obj.filter_period(period)

        # Fetch benchmark data
        spy_data = data if ticker == "SPY" else StockFetcher(
                "SPY", start, end
        ).fetch()

        # Compare stock against SPY
        spy_return = analyzer_obj.compare_with_spy(spy_data)

        analyzer_obj.calculate_moving_averages()
        analyzer_obj.calculate_daily_returns()
        summary = analyzer_obj.get_summary()

        # Display summary
        print(f"""
════════════════════════════════════════
        {ticker} Stock Analysis — {period}
════════════════════════════════════════
Start Price:         {summary['start price']:.2f}
End Price:           {summary['end price']:.2f}
{ticker} Return:         {summary['total return']:+.2f}%
SPY Return:          {spy_return:+.2f}%
Return Gap:          {summary['total return'] - spy_return:+.2f} percentage points
{ticker} Volatility:     {summary['volatility']:.2f}%
{ticker} Best Day:       {summary['best day']:+.2f}% ({summary['best date']})
{ticker} Worst Day:      {summary['worst day']:+.2f}% ({summary['worst date']})
════════════════════════════════════════
        """)

        # Calculate risk metrics
        risk = analyzer_obj.calculate_risk_metrics()

        # Display risk metrics
        print(f"Risk metrics for {ticker}")

        for label, value in risk.items():
              result = "N/A" if pd.isna(value) else f"{value:.2f}"
              print(f"{label}: {result}")

        print()
        # Visualize data
        visual_obj = StockVisualizer(analyzer_obj.filtered, ticker)
        visual_obj.plot()

    except ValueError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()