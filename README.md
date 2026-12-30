# Apple vs. the S&P 500 | Risk and return, 2020–2025

Apple beat the S&P 500 ETF (SPY) on cumulative return in **77.4%** of 752 overlapping three-year periods. When I also required a higher Sharpe ratio, that share fell to **47.1%**. I used Python, pandas and Matplotlib to compare the two investments across 1,508 shared trading dates.

[Explore the notebook](analysis.ipynb) · [Review the calculations](analyzer.py) · [Run the project](#run-the-project)

![A 100-dollar investment grew to 375.13 dollars in Apple and 229.07 dollars in SPY between January 2020 and December 2025.](images/growth.png)

## How much did the starting date matter?

Apple beat SPY by 61 percentage points in 2020 alone. To see how much the first year influenced the result, I repeated the comparison starting at the last trading close of 2020. Both comparisons end on December 31, 2025.

| Starting close | Apple return | SPY return | Apple’s lead | Apple Sharpe | SPY Sharpe |
|---|---:|---:|---:|---:|---:|
| Jan 2, 2020 | 275.13% | 129.07% | 146.07 pp | **0.85** | 0.77 |
| Dec 31, 2020 | 110.47% | 95.39% | 15.08 pp | 0.67 | **0.87** |

Apple still earned more in the shorter period, but SPY delivered more return per unit of volatility. Changing the start date also changed the time available for compounding. To isolate the effect of timing, I next held the investment period constant.

## Comparing equal holding periods

I moved a window of 756 daily returns forward one trading day at a time. Each point below represents one window. Points to the right of zero favor Apple on cumulative return. Points above zero favor Apple on the Sharpe ratio.

![Out of 752 windows, Apple led on both metrics in 354, on return alone in 228, and on neither in 170.](images/rolling-windows.png)

The **228 orange points** explain the difference between the two headline numbers. In those periods Apple earned more, but its larger daily swings gave it a lower Sharpe ratio than SPY. Adjacent windows share 755 of 756 returns, so the percentages describe this sample. They do not estimate the odds of future outperformance.

## How severe were the losses?

| January 2020 through December 2025 | Apple | SPY |
|---|---:|---:|
| Annualized volatility | 31.81% | 20.75% |
| Worst daily return | −12.85% | −10.94% |
| Maximum drawdown | −33.36% | −33.72% |
| Days from trough to previous high | 195 | 140 |

Apple’s returns were more volatile, yet the worst peak-to-trough declines differed by just 0.36 percentage points. Apple took **55 more calendar days** to regain its previous high. The two declines occurred in different market conditions.

![Apple reached its deepest drawdown in April 2025. SPY reached its deepest drawdown in March 2020.](images/drawdowns.png)

## Data and methods

- **Sample.** I matched 1,508 daily adjusted closing prices per ticker from Yahoo Finance ([AAPL](https://finance.yahoo.com/quote/AAPL/history/?period1=1577836800&period2=1767225600), [SPY](https://finance.yahoo.com/quote/SPY/history/?period1=1577836800&period2=1767225600)). The notebook checks dates, duplicates, missing prices and positive values before calculating 1,507 daily returns per ticker.
- **Performance.** Cumulative return equals the final adjusted close divided by the starting close, minus one. Return gaps use percentage points (pp). SPY tracks the S&P 500 and holds Apple, so the investments overlap.
- **Risk.** Volatility uses the sample standard deviation of daily returns multiplied by √252. Annualized Sharpe ratios use the mean daily return divided by its standard deviation, multiplied by √252, assuming a constant **0% risk-free rate**. A historical cash rate could change the comparison.
- **Scope.** The results describe one company and one benchmark over six years. The separate machine learning experiment in this repository contributes no predictions to this analysis.

## Run the project

The [notebook](analysis.ipynb) includes saved charts and tables. To run it locally, open a terminal in the repository root. I used Python 3.13.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m jupyter notebook analysis.ipynb
```

On Windows, activate the environment with `.venv\Scripts\activate`. Select the environment’s Python kernel and run all cells.

The notebook and chart script download data through [StockFetcher](fetcher.py) unless a local `adjusted_closes.csv` is present in the repository root. The saved analysis used Yahoo Finance adjusted closes rounded to cents. To use your own offline copy, supply the same dates with columns `Date,AAPL,SPY` and ISO dates. A fresh download may differ slightly due to rounding or adjustment updates.

| Task | How to run it |
|---|---|
| Compare another stock with SPY | Run `python main.py` and enter a ticker, two dates and a period. For the case study, enter `AAPL`, `2020-01-01`, `2025-12-31` and `ALL`. |
| Regenerate the three README charts | Run `python export_charts.py`. This replaces the PNGs in [images](images/). |
| Inspect the implementation | [Data retrieval](fetcher.py) · [Statistics](analyzer.py) · [Interactive charts](visualizer.py) · [Figure export](export_charts.py) |

## Verification

The [pytest suite](tests/) runs offline with small price series and simulated downloads. It checks the benchmark comparison, volatility, drawdowns, Sharpe ratio, beta, historical VaR, rolling windows, charts and chronological model split.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Predicting next-session direction

On 502 AAPL outcomes in 2024–2025, the random forest classified **46.22%** correctly. Always choosing the more frequent training class scored **54.38%**. The model fell short of that baseline. The [evaluation report](docs/model-evaluation.md) explains how the dates were split, where the model made mistakes and how to reproduce the experiment.

[MIT license](LICENSE)
