"""Historical demonstration using the last close in the study period."""

import pickle

from features import FEATURES, FeatureEngineer
from train import MODEL_PATH, load_prices


class StockPredictor:
    def __init__(self, path=MODEL_PATH):
        if not path.is_file():
            raise FileNotFoundError("Run python train.py first to create the local model.")
        # Only use a model you trained locally.
        with path.open("rb") as file:
            self.model = pickle.load(file)

    def predict(self, prices=None):
        if prices is None:
            prices = load_prices()
        data = FeatureEngineer().build_features(prices)
        if data.empty:
            raise ValueError("Provide at least 30 closes for the moving averages.")
        latest = data[FEATURES].tail(1)
        direction = self.model.predict(latest)[0]
        return latest.index[0].date(), "UP" if direction == 1 else "FLAT OR DOWN"


if __name__ == "__main__":
    try:
        date, direction = StockPredictor().predict()
        print(f"Historical example using the {date} AAPL close.")
        print(f"Model classification for the next trading session: {direction}")
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(str(error))
