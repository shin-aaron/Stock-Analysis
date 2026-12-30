import seaborn as sns
import matplotlib.pyplot as plt


class StockVisualizer:
    def __init__(self, filtered_data, ticker):
        self.filtered_data = filtered_data
        self.ticker = ticker

    def plot(self):
        dt = self.filtered_data
        sns.set_theme(style="whitegrid")
        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 13))

        start = dt.index[0].strftime("%Y-%m-%d")
        end = dt.index[-1].strftime("%Y-%m-%d")

        # Stock price and moving averages
        sns.lineplot(data=dt, x=dt.index, y="Close",
                     ax=ax1, label="Closing Price", color="blue")

        sns.lineplot(data=dt, x=dt.index, y="MA50",
                     ax=ax1, label="50-Day MA", color="orange")

        sns.lineplot(data=dt, x=dt.index, y="MA200",
                     ax=ax1, label="200-Day MA", color="red")

        ax1.set_title(f"{self.ticker} Stock Price ({start} to {end})")
        ax1.set_xlabel("Date")
        ax1.set_ylabel("Adjusted Price")
        ax1.legend()

        # Daily return distribution
        sns.histplot(data=dt, x="Daily Return",
                     ax=ax2, bins=50, kde=True, color="steelblue")

        ax2.axvline(0, color="red", linestyle="--")
        ax2.set_title(f"{self.ticker} Daily Return Distribution")
        ax2.set_xlabel("Daily Return (%)")
        ax2.set_ylabel("Frequency")
        # Benchmark comparison
        ax3.plot(
            dt.index,
            dt["Stock Growth"],
            label=self.ticker,
            color="blue"
        )

        ax3.plot(
            dt.index,
            dt["SPY Growth"],
            label="SPY",
            color="orange",
            linestyle="--"
        )

        ax3.axhline(100, color="gray", linestyle=":", linewidth=1)

        ax3.set_title(
            f"Growth of $100: {self.ticker} vs. SPY ({start} to {end})"
        )

        ax3.set_xlabel("Date")
        ax3.set_ylabel("Value ($)")
        ax3.legend()
        plt.tight_layout()
        plt.show()