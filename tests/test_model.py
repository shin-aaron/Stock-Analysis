"""Check the ML time boundaries, features and training-only baseline."""
import pandas as pd
import pytest

from features import FEATURES, FeatureEngineer
from predict import StockPredictor
from train import StockTrainer


def prices(n=110):
    dates = pd.bdate_range("2023-09-01", periods=n)
    return pd.DataFrame({"Close": [100 + i % 5 for i in range(n)]}, index=dates)


@pytest.mark.parametrize("step,expected", [(0, 50), (1, 100), (-1, 0)])
def test_rsi_and_warmup(step, expected):
    source = prices(40)
    source["Close"] = [100 + step * i for i in range(40)]
    df = FeatureEngineer().build_features(source)
    assert list(source.columns) == ["Close"]
    assert df.index[0] == source.index[29]
    assert df["RSI"].eq(expected).all()
    assert df["MA30"].iloc[0] == pytest.approx(100 + 14.5 * step)


def test_future_prices_cannot_change_past_features():
    data = prices()
    known = FeatureEngineer().build_features(data.iloc[:80])
    data.iloc[80:, 0] = 999
    full = FeatureEngineer().build_features(data)
    pd.testing.assert_frame_equal(known, full.loc[known.index])


def test_last_unknown_label_is_dropped_and_ties_count_as_flat():
    data = prices()
    data.iloc[-1, 0] = data.iloc[-2, 0]
    df = StockTrainer().prepare_data(data)
    assert len(df) == len(data) - 30
    assert df.index[-1] == data.index[-2]
    assert df["TargetDate"].iloc[-1] == data.index[-1]
    assert df["Target"].iloc[-1] == 0
    assert df["Target"].iloc[0] == 0
    assert df["Target"].iloc[1] == 1


def test_new_year_target_belongs_to_test_set():
    trainer = StockTrainer()
    data = prices().drop(pd.Timestamp("2024-01-01"))
    df = trainer.prepare_data(data)
    train, y_train, test, y_test = trainer.split_data(df)
    assert df.loc[train.index, "TargetDate"].max() == pd.Timestamp("2023-12-29")
    assert df.loc[test.index, "TargetDate"].min() == pd.Timestamp("2024-01-02")
    assert test.index.min() == pd.Timestamp("2023-12-29")
    assert train.index.intersection(test.index).empty
    assert train.columns.tolist() == test.columns.tolist() == FEATURES
    assert len(y_train) + len(y_test) == len(df)


@pytest.mark.parametrize("problem", ["duplicate", "reversed", "missing", "zero"])
def test_unusable_feature_input(problem):
    data = prices()
    if problem == "duplicate":
        data = pd.concat([data, data.tail(1)])
    elif problem == "reversed":
        data = data.iloc[::-1]
    else:
        data.iloc[45, 0] = float("nan") if problem == "missing" else 0
    with pytest.raises(ValueError):
        FeatureEngineer().build_features(data)


def test_fit_score_and_local_model_round_trip(tmp_path):
    trainer = StockTrainer()
    data = prices()
    samples = trainer.prepare_data(data)
    X, y, test, actual = trainer.split_data(samples)
    trainer.train(X, y)
    results = trainer.evaluate(test, actual)
    majority = y.mode().iloc[0]
    assert results["Majority baseline"]["accuracy"] == pytest.approx(actual.eq(majority).mean())
    assert results["Random forest"]["matrix"].sum() == len(test)
    path = tmp_path / "models" / "test.pkl"
    with pytest.raises(FileNotFoundError):
        StockPredictor(path)
    trainer.save_model(path)
    date, direction = StockPredictor(path).predict(data)
    assert date == data.index[-1].date()
    assert direction in {"UP", "FLAT OR DOWN"}
