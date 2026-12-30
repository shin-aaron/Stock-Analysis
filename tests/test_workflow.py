"""Exercise the CLI, data adapter and README chart workflow without a network."""
from unittest.mock import Mock

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pytest

import export_charts
import main
import train
from fetcher import StockFetcher


def sample():
    dates = pd.bdate_range("2024-01-02", periods=220)
    return pd.DataFrame({"Close": [100 + i % 13 for i in range(220)],
                         "Low": 99, "High": 120, "Volume": 50}, index=dates)


def test_download_contract(monkeypatch):
    download = Mock(return_value=sample())
    monkeypatch.setattr("fetcher.yf.download", download)
    df = StockFetcher(" msft ", "2024-02-01", "2024-02-29").fetch()
    assert download.call_args.args == ("MSFT",)
    opts = download.call_args.kwargs
    assert str(opts["start"]) == "2024-02-01"
    assert str(opts["end"]) == "2024-03-01"
    assert opts["auto_adjust"] and not opts["multi_level_index"]
    assert set(df.columns) == {"Close", "Volume", "High", "Low"}


@pytest.mark.parametrize("response", [None, pd.DataFrame()])
def test_missing_download(monkeypatch, response):
    monkeypatch.setattr("fetcher.yf.download", Mock(return_value=response))
    with pytest.raises(ValueError, match="No data"):
        StockFetcher().fetch()


def test_dates_rejected_before_fetch():
    with pytest.raises(ValueError):
        StockFetcher(start="2025-02-29")
    with pytest.raises(ValueError):
        StockFetcher(start="2025-09-10", end="2024-05-01")


def test_cli_spy_identity_and_five_panels(monkeypatch, capsys):
    inputs = iter(["spy", "2024-01-01", "2024-12-31", "all"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    download = Mock(return_value=sample())
    monkeypatch.setattr("fetcher.yf.download", download)
    monkeypatch.setattr(plt, "show", lambda: None)
    plt.close("all")
    try:
        main.main()
        output = " ".join(capsys.readouterr().out.split())
        assert "Return Gap: +0.00 percentage points" in output
        assert "Correlation with SPY: 1.00" in output
        assert "Beta vs SPY: 1.00" in output
        assert download.call_count == 1
        figures = [plt.figure(i) for i in plt.get_fignums()]
        assert [len(fig.axes) for fig in figures] == [3, 2]
        for fig in figures:
            fig.canvas.draw()
    finally:
        plt.close("all")


def test_offline_csv_validation(monkeypatch, tmp_path):
    monkeypatch.setattr(train, "ROOT", tmp_path)
    monkeypatch.setattr(export_charts, "ROOT", tmp_path)
    pd.DataFrame({"Date": ["2020-01-02"], "AAPL": [50], "SPY": [60]}).to_csv(
        tmp_path / "adjusted_closes.csv", index=False
    )
    for reader in (train.load_prices, export_charts.read_prices):
        with pytest.raises(ValueError, match="1,508"):
            reader()


def test_rolling_window_count_and_output(monkeypatch, tmp_path, capsys):
    # Synthetic paths with nonconstant returns and identical daily prices.
    # Neither series can strictly outperform the other.
    monkeypatch.setattr(export_charts, "IMAGES", tmp_path)
    index = pd.bdate_range("2020-01-02", periods=1508)
    values = [100 + i % 5 for i in range(len(index))]
    prices = pd.DataFrame({"AAPL": values, "SPY": values}, index=index)
    export_charts.plot_windows(prices)
    assert "752 windows. Apple led on return in 0 and on both in 0." in capsys.readouterr().out
    assert (tmp_path / "rolling-windows.png").read_bytes().startswith(b"\x89PNG")
