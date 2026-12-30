"""Evaluate a fixed AAPL model on outcomes observed in 2024 and 2025."""

import pickle
from pathlib import Path

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix

from features import FEATURES, FeatureEngineer
from fetcher import StockFetcher

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "aapl_through_2023.pkl"


def load_prices():
    """Use the same AAPL series and inclusive dates as the case study."""
    csv = ROOT / "adjusted_closes.csv"
    if csv.is_file():
        data = pd.read_csv(csv, index_col="Date", parse_dates=True)
        data = data[["AAPL"]].rename(columns={"AAPL": "Close"})
    else:
        data = StockFetcher("AAPL", "2020-01-01", "2025-12-31").fetch()
    data = data.sort_index().loc["2020-01-01":"2025-12-31"]
    if (len(data) != 1508 or data.index[0] != pd.Timestamp("2020-01-02")
            or data.index[-1] != pd.Timestamp("2025-12-31")):
        raise ValueError("Check AAPL coverage. Expected 1,508 daily closes in 2020–2025.")
    return data


class StockTrainer:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.baseline = DummyClassifier(strategy="most_frequent")
        self.features = FEATURES

    def prepare_data(self, prices=None):
        if prices is None:
            prices = load_prices()
        df = FeatureEngineer().build_features(prices)
        # Features are known at today's close. Tomorrow's close supplies the label.
        df["TargetDate"] = df.index.to_series().shift(-1)
        df["NextClose"] = df["Close"].shift(-1)
        df = df.dropna(subset=["NextClose", "TargetDate"]).copy()
        df["Target"] = (df["NextClose"] > df["Close"]).astype(int)
        return df.drop(columns="NextClose")

    def split_data(self, df):
        # Split by when the answer becomes known, even across a holiday.
        year = df["TargetDate"].dt.year
        train = df.loc[year.between(2020, 2023)]
        test = df.loc[year.between(2024, 2025)]
        if train.empty or test.empty:
            raise ValueError("Need labeled examples in both training and test periods.")
        return train[self.features], train["Target"], test[self.features], test["Target"]

    def train(self, X_train, y_train):
        self.model.fit(X_train, y_train)
        self.baseline.fit(X_train, y_train)

    def evaluate(self, X_test, y_test):
        scores = {}
        for name, model in [("Random forest", self.model), ("Majority baseline", self.baseline)]:
            pred = model.predict(X_test)
            scores[name] = {
                "accuracy": accuracy_score(y_test, pred),
                "balanced": balanced_accuracy_score(y_test, pred),
                "matrix": confusion_matrix(y_test, pred, labels=[0, 1]),
            }
        return scores

    def save_model(self, path=MODEL_PATH):
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("wb") as file:
            pickle.dump(self.model, file)


if __name__ == "__main__":
    trainer = StockTrainer()
    samples = trainer.prepare_data()
    X_train, y_train, X_test, y_test = trainer.split_data(samples)
    trainer.train(X_train, y_train)
    print(f"Training outcomes: {len(y_train)} | Test outcomes: {len(y_test)}")
    print("Matrices show actual rows and predicted columns [flat/down, up].")
    for name, scores in trainer.evaluate(X_test, y_test).items():
        print(f"{name}: accuracy {scores['accuracy']:.2%}, balanced accuracy {scores['balanced']:.2%}")
        print(scores["matrix"])
    trainer.save_model()
    print(f"Saved {MODEL_PATH.name} using only training outcomes through 2023.")
