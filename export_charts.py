"""Rebuild the README figures from adjusted closes for the notebook's study period."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import pandas as pd

from analyzer import StockAnalyzer
from fetcher import StockFetcher


ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "images"
TICKERS = ["AAPL", "SPY"]
WINDOW = 3 * 252
INK, MUTED, GRID = "#122940", "#465D71", "#DFE7ED"
TEAL, INDIGO, RUST = "#00786B", "#485AB0", "#B74B21"
COLORS = {"AAPL": TEAL, "SPY": INDIGO}


def read_prices():
    """Follow the notebook's local CSV or Yahoo Finance workflow."""
    csv = ROOT / "adjusted_closes.csv"
    if csv.is_file():
        prices = pd.read_csv(csv, index_col="Date", parse_dates=True)[TICKERS]
    else:
        closes = {}
        for ticker in TICKERS:
            quotes = StockFetcher(ticker, "2020-01-01", "2025-12-31").fetch()
            closes[ticker] = quotes["Close"]
        prices = pd.concat(closes, axis=1)

    prices = prices.sort_index().loc["2020-01-01":"2025-12-31"]
    if (len(prices) != 1508 or not prices.index.is_unique or prices.index.hasnans
            or prices.index[0] != pd.Timestamp("2020-01-02")
            or prices.index[-1] != pd.Timestamp("2025-12-31")
            or not ((prices > 0) & (prices < float("inf"))).all().all()):
        raise ValueError("Check the dates and prices. Expected 1,508 shared trading days.")
    return prices


def analyze(prices, ticker):
    model = StockAnalyzer(prices[[ticker]].rename(columns={ticker: "Close"}))
    model.filter_period("ALL")
    model.compare_with_spy(prices[["SPY"]].rename(columns={"SPY": "Close"}))
    model.calculate_daily_returns()
    model.calculate_risk_metrics()
    return model.filtered


def canvas(section, title, height):
    fig = plt.figure(figsize=(12, height), facecolor="white")
    fig.text(.045, 1 - .42/height, section, color=TEAL, fontsize=11, weight="bold")
    fig.text(.043, 1 - .94/height, title, color=INK, fontsize=20, weight="bold")
    return fig


def style(ax):
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8, colors=MUTED, labelsize=11)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID)


def year_axis(ax, index):
    ax.set_xlim(index[0], index[-1])
    ticks = pd.date_range("2020-01-01", "2025-01-01", freq="YS")
    ax.set_xticks(ticks, ticks.year)
    style(ax)


def save(fig, name, note):
    fig.text(.045, .045, note, color=MUTED, fontsize=10)
    fig.savefig(IMAGES / name, dpi=180, facecolor="white")
    plt.close(fig)


def plot_growth(data):
    fig = canvas("01   /   CUMULATIVE PERFORMANCE      2020–2025",
                 "How much did $100 grow over six years?", 5.7)
    ax = fig.add_axes([.095, .19, .715, .595])
    year_axis(ax, data["AAPL"].index)
    ax.set_ylim(56, 407)
    ax.set_yticks([100, 150, 200, 250, 300, 350, 400])
    ax.yaxis.set_major_formatter(StrMethodFormatter("${x:.0f}"))
    ax.axhline(100, color="#9AABB8", linewidth=1.2, linestyle="--")
    for ticker, frame in data.items():
        series = frame["Stock Growth"]
        color = COLORS[ticker]
        end = series.iloc[-1]
        ax.plot(series, color=color, linewidth=1.65)
        ax.scatter(series.index[-1], end, s=45, color=color, clip_on=False)
        for label, offset, size in [(ticker, 10, 11), (f"${end:.2f}", -10, 16)]:
            ax.annotate(label, (series.index[-1], end), xytext=(15, offset),
                        textcoords="offset points", va="center", weight="bold",
                        color=color, fontsize=size)
    save(fig, "growth.png",
         "Yahoo Finance  •  Daily adjusted closes from January 2, 2020 to December 31, 2025. Both series start at $100.")


def plot_windows(prices):
    daily = prices.pct_change(fill_method=None)
    returns = prices.pct_change(WINDOW, fill_method=None).dropna() * 100
    rolling = daily.rolling(WINDOW)
    sharpe = (rolling.mean() / rolling.std() * 252**0.5).dropna()
    x = returns["AAPL"] - returns["SPY"]
    y = sharpe["AAPL"] - sharpe["SPY"]
    if not x.index.equals(y.index) or len(x) != len(prices) - WINDOW:
        raise ValueError("Window endpoints must agree for returns and Sharpe ratios.")

    ties = ((x == 0) | (y == 0)).any()
    groups = [
        ((x > 0) & (y > 0), TEAL, "Apple led on both"),
        ((x > 0) & (y <= 0), RUST, "Apple led on return only"),
        ((x <= 0) & (y <= 0), INDIGO, "Apple led on neither" if ties else "SPY led on both"),
        ((x <= 0) & (y > 0), INK, "Apple led on Sharpe only"),
    ]
    fig = canvas("02   /   ROLLING THREE-YEAR WINDOWS",
                 "Did higher returns hold up after adjusting for risk?", 6.25)
    ax = fig.add_axes([.107, .215, .54, .565])
    style(ax)
    ax.set(xlim=(-40, 115), ylim=(-.67, .42))
    ax.set_xticks([-30, 0, 30, 60, 90])
    ax.axvline(0, color="#718292", linewidth=1.1, zorder=1)
    ax.axhline(0, color="#718292", linewidth=1.1, zorder=1)
    ax.set_xlabel("AAPL minus SPY return (percentage points)", color=INK, fontsize=11, labelpad=10)
    ax.set_ylabel("AAPL minus SPY Sharpe ratio", color=INK, fontsize=11, labelpad=8)
    fig.text(.69, .765, f"{len(x):,} windows", fontsize=14, weight="bold", color=INK)
    row = 0
    for mask, color, title in groups:
        if not mask.any():
            continue
        ax.scatter(x[mask], y[mask], color=color, s=19, alpha=.68, linewidths=0)
        baseline = .651 - row * .145
        fig.text(.69, baseline, f"{mask.sum():,}   /   {mask.mean():.1%}",
                 fontsize=16, color=color, weight="bold")
        fig.text(.69, baseline - .052, title, fontsize=11, color=INK)
        row += 1
    save(fig, "rolling-windows.png",
         "Each point covers 756 daily returns. Adjacent windows overlap by 755 days. Sharpe ratios assume a 0% risk-free rate.")
    print(f"{len(x)} windows. Apple led on return in {(x > 0).sum()} and on both in {((x > 0) & (y > 0)).sum()}.")


def plot_drawdowns(data):
    fig = canvas("03   /   PEAK-TO-TROUGH LOSSES",
                 "Similar declines, five years apart", 6.9)
    for i, (ticker, frame) in enumerate(data.items()):
        ax = fig.add_axes([.095, .54 - .365*i, .85, .24])
        drawdown = frame["Drawdown"]
        color = COLORS[ticker]
        year_axis(ax, drawdown.index)
        ax.set_ylim(-39, 1)
        ax.set_yticks([-30, -20, -10, 0])
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
        ax.set_title(ticker, loc="left", pad=7, fontsize=12, weight="bold", color=color)
        ax.fill_between(drawdown.index, drawdown, 0, color=color, alpha=.14)
        ax.plot(drawdown, color=color, linewidth=1.15)
        date = drawdown.idxmin()
        value = drawdown.min()
        ax.scatter(date, value, s=38, color=color)
        left_half = date < frame.index[len(frame)//2]
        ax.annotate(f"{value:.2f}%   •   {date:%b %d, %Y}", (date, value),
                    xytext=(10 if left_half else -10, 0), textcoords="offset points",
                    va="center", ha="left" if left_half else "right",
                    fontsize=11, weight="bold", color=color)
    save(fig, "drawdowns.png",
         "Each line measures the decline from the highest adjusted close reached so far in the study period.")


def main():
    prices = read_prices()
    data = {ticker: analyze(prices, ticker) for ticker in TICKERS}
    IMAGES.mkdir(exist_ok=True)
    plot_growth(data)
    plot_windows(prices)
    plot_drawdowns(data)


if __name__ == "__main__":
    main()
