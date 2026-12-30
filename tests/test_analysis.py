"""Reference calculations use small, hand-checkable price series."""
from math import sqrt
from statistics import stdev

import pandas as pd
import pytest

from analyzer import StockAnalyzer


def quotes(values):
    dates = pd.bdate_range("2024-01-02", periods=len(values))
    return pd.DataFrame({"Close": values}, index=dates)


def analyze(data, spy, period="ALL"):
    model = StockAnalyzer(data)
    model.filter_period(period)
    model.compare_with_spy(spy)
    model.calculate_moving_averages()
    model.calculate_daily_returns()
    return model


def test_compounding_extremes_and_volatility():
    # +10% followed by -20% compounds to -12%.
    prices = quotes([100, 110, 88])
    summary = analyze(prices, prices).get_summary()
    assert summary["total return"] == pytest.approx(-12)
    assert summary["volatility"] == pytest.approx(stdev([10, -20]) * sqrt(252))
    assert summary["best day"] == pytest.approx(10)
    assert summary["worst day"] == pytest.approx(-20)
    assert summary["best date"] == "2024-01-03"
    assert summary["worst date"] == "2024-01-04"


def test_peak_to_trough_and_recovery():
    prices = quotes([100, 120, 108, 90, 130])
    model = analyze(prices, prices)
    risk = model.calculate_risk_metrics()
    assert risk["Max drawdown (%)"] == pytest.approx(-25)
    assert model.filtered["Drawdown"].tolist() == pytest.approx([0, 0, -10, -25, 0])


def test_known_beta_and_zero_rate_sharpe():
    # Each stock return is twice the corresponding SPY return.
    model = analyze(quotes([100, 110, 88]), quotes([100, 105, 94.5]))
    risk = model.calculate_risk_metrics()
    assert risk["Beta vs SPY"] == pytest.approx(2)
    assert risk["Correlation with SPY"] == pytest.approx(1)
    assert risk["Annualized Sharpe (0% risk-free)"] == pytest.approx(
        -5 / stdev([10, -20]) * sqrt(252)
    )


def test_spy_compared_with_itself():
    spy = quotes([100, 104, 98, 99, 110])
    model = analyze(spy, spy)
    risk = model.calculate_risk_metrics()
    assert risk["Beta vs SPY"] == pytest.approx(1)
    assert risk["Correlation with SPY"] == pytest.approx(1)
    assert model.filtered["Stock Growth"].equals(model.filtered["SPY Growth"])


def test_flat_series_has_no_beta_correlation_or_sharpe():
    prices = quotes([10, 10, 10, 10])
    risk = analyze(prices, prices).calculate_risk_metrics()
    assert risk["Correlation with SPY"] is None
    assert risk["Beta vs SPY"] is None
    assert risk["Annualized Sharpe (0% risk-free)"] is None


@pytest.mark.parametrize("n", [99, 100])
def test_historical_var_minimum_and_sign(n):
    # Alternating +1% and -2% gives a fifth percentile of -2%.
    prices = [100]
    for i in range(n):
        prices.append(prices[-1] * (1.01 if i % 2 == 0 else 0.98))
    risk = analyze(quotes(prices), quotes(prices)).calculate_risk_metrics()
    var = risk["1-day historical VaR at 95% (%)"]
    if n < 100:
        assert var is None
    else:
        assert var == pytest.approx(2)


@pytest.mark.parametrize("period,start", [
    ("1W", "2025-12-24"), ("1M", "2025-12-01"), ("3M", "2025-09-30"),
    ("6M", "2025-06-30"), ("1Y", "2024-12-31"), ("ALL", "2024-01-02"),
])
def test_period_boundaries(period, start):
    data = pd.DataFrame({"Close": 100}, index=pd.bdate_range("2024-01-02", "2025-12-31"))
    result = StockAnalyzer(data).filter_period(period)
    assert result.index[0] == pd.Timestamp(start)
    assert result.index[-1] == data.index[-1]


def test_short_view_uses_earlier_prices_for_indicators():
    data = quotes(range(1, 261))
    model = analyze(data, data, "1W")
    model.calculate_risk_metrics()
    view = model.filtered
    assert view["MA50"].iloc[-1] == pytest.approx(235.5)
    assert view["MA200"].iloc[-1] == pytest.approx(160.5)
    expected = stdev([100 / i for i in range(230, 260)]) * sqrt(252)
    assert view["Rolling Volatility"].iloc[-1] == pytest.approx(expected)
    assert view["Daily Return"].isna().sum() == 1
    assert view["Stock Growth"].iloc[0] == 100


def test_only_shared_dates_and_prices_are_used():
    data = quotes([50, 100, 999, 110, 120])
    spy = quotes([40, 50, None, 52, 55]).iloc[1:]
    view = analyze(data, spy).filtered
    assert view.index.equals(data.index[[1, 3, 4]])
    assert view["Stock Growth"].tolist() == pytest.approx([100, 110, 120])
    assert view["SPY Growth"].tolist() == pytest.approx([100, 104, 110])


def test_reject_invalid_period_and_short_samples():
    with pytest.raises(ValueError, match="Invalid period"):
        StockAnalyzer(quotes([1, 2, 3])).filter_period("20Y")
    with pytest.raises(ValueError, match="longer"):
        StockAnalyzer(quotes([1, 2])).filter_period("ALL")
    with pytest.raises(ValueError, match="shared"):
        analyze(quotes([1, 2, 3]), quotes([1, 2]))
