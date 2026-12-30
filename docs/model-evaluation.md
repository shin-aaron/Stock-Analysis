# Can a random forest predict whether Apple closes higher?

**The model fell 8.17 percentage points short of the baseline.** It got 232 of 502 next-session directions right. A rule that always predicted the most frequent training class, up, got 273 right. The gap uses unrounded scores.

| Method | Accuracy | Balanced accuracy | Correct |
|---|---:|---:|---:|
| Random forest | 46.22% | 49.46% | 232 / 502 |
| Training majority | 54.38% | 50.00% | 273 / 502 |

Balanced accuracy averages recall across the two classes. Predicting up on every date captured every gain and missed every flat or declining session. Its balanced accuracy was therefore 50%.

## How the experiment works

I used the same 1,508 [AAPL adjusted closes](https://finance.yahoo.com/quote/AAPL/history/?period1=1577836800&period2=1767225600) as the [benchmark analysis](../analysis.ipynb). At each close, the five inputs are trailing 7- and 30-session average prices, the daily percentage change, the 14-return sample standard deviation and a 14-session RSI using simple rolling averages. A flat RSI window gets a neutral score of 50.

The outcome is 1 when the next adjusted close is higher, and 0 when it is unchanged or lower. The 30-session average needs 29 earlier closes. The final observation has no known next close and cannot be scored. That leaves 1,478 labeled examples.

| Split | Outcome dates | Up | Flat or down | Total |
|---|---|---:|---:|---:|
| Training | Feb 14, 2020 – Dec 29, 2023 | 512 | 464 | 976 |
| Test | Jan 2, 2024 – Dec 31, 2025 | 273 | 229 | 502 |

The split uses **the date the answer became known**. Features from December 29, 2023 predict the first close of 2024. That observation belongs to the test set. The model uses 100 trees and random seed 42. Both classifiers fit once on the same training dates. The evaluation uses no shuffling or refitting on test dates.

## Where the model struggled

| Actual outcome | Predicted flat or down | Predicted up |
|---|---:|---:|
| Flat or down | 198 | 31 |
| Up | 239 | 34 |

The forest predicted an increase only 65 times and missed 239 of 273 increases. One issue worth investigating is the price scale. The 30-session average exceeded its training maximum on 389 of 502 test examples. This shift may help explain the errors. The experiment does not establish causality. A follow-up could compare relative features such as price divided by moving average, using rolling validation inside the training period and fresh dates for a final evaluation.

These results measure classification accuracy. They do not evaluate a trading strategy, transaction costs or profitability. The source is a historical adjusted series and has no point-in-time revision history.

## Reproduce

Run these commands from the repository root with the environment in the [README](../README.md) active.

```bash
python train.py
python predict.py
```

The training script uses the optional local CSV described in the README or retrieves AAPL with [StockFetcher](../fetcher.py). The recorded run used quotes rounded to cents, Python 3.13, pandas 2.3.3, NumPy 2.3.5 and scikit-learn 1.7.2. A fresh download, different rounding or a different library version can change the fitted trees and scores.

Training creates or replaces the local file `models/aapl_through_2023.pkl`. Only load a model you trained yourself. The prediction script shows one unscored historical example using the last close in the fixed dataset. It makes no claim about the next session after today's date.

[Feature definitions](../features.py) · [Training and evaluation](../train.py) · [Historical example](../predict.py) · [Model tests](../tests/test_model.py)
