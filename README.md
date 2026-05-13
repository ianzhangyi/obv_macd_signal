# US Stock Price–Volume Signal: OBV MACD

Python implementation of the **OBV MACD** indicator from TradingView (Pine Script), on US equity OHLCV data (via **yfinance**).

## What it does

- Builds an OBV-style series from price and volume, normalizes it with volatility (high–low spread), then derives a “shadow” price.
- Smooths with an EMA and runs it through a configurable MA (default: DEMA, length 9).
- MACD = that MA minus EMA(close, 26).
- Projects the MACD with a short linear regression (default length 2) and runs the result through **T-Channels** (Alex Grover style) to get a single line `b5` that flips blue/red on direction change (`oc`).

## Setup (one-time)

From this folder (`obv_macd_signal`), create a virtual environment and install dependencies:

**PowerShell:**

```powershell
cd path\to\QuantResearch\obv_macd_signal
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

Use your installed Python path if `python` is not on PATH.

---

## Usage (Two Modules)

This repo is now organized as two modules that can be split into two repos later:

- `obv_macd/`: generate signal CSVs
- `backtest/`: read signal CSVs and run portfolio backtest

### 1) Signal module (`obv_macd`)

Generate one symbol:

```powershell
cd path\to\QuantResearch\obv_macd_signal
.\.venv\Scripts\python.exe run_obv_macd.py --symbol NFLX --start 2025-04-25 --end 2026-04-26 --interval 1d --vwma-n 30
```

Use `--period 2y` instead of `--start` / `--end` for a relative window. Defaults: if neither `--start` nor `--period` is given, `--period` defaults to **1y**.

| Flag | Meaning |
|------|---------|
| `--symbol` / `-s` | Ticker (required) |
| `--start`, `--end` | `YYYY-MM-DD` (`end` is yfinance-exclusive) |
| `--period` | e.g. `1y`, `2y` when `--start` omitted |
| `--interval` / `-i` | `1d`, `1wk`, `1mo` |
| `--vwma-n` | VWMA length on price panel (default 20) |
| `--no-plot` | CSV only |
| `--quiet` / `-q` | Do not print the full table |

Generate many symbols from Python:

```python
from obv_macd import generate_signal_csvs

res = generate_signal_csvs(
    ["AAPL", "MSFT", "NVDA"],
    period="1y",
    interval="1d",
    save_plot=False,
)
signal_csv_map = {item["symbol"]: item["csv_path"] for item in res["files"]}
```

### 2) Backtest module (`backtest`)

Run from existing CSV files:

```python
from backtest import run_backtest_from_signal_csvs

result = run_backtest_from_signal_csvs(
    {
        "AAPL": r"C:\path\to\AAPL_obv_macd_data.csv",
        "MSFT": r"C:\path\to\MSFT_obv_macd_data.csv",
        "NVDA": r"C:\path\to\NVDA_obv_macd_data.csv",
    },
    initial_capital=100000,
    interval="1d",
    save_plot=True,
)
print(result["final_equity"], result["max_drawdown"])
```

CLI form:

```powershell
.\.venv\Scripts\python.exe run_backtest_from_csv.py --symbol-csv AAPL=results\AAPL\AAPL_..._obv_macd_data.csv MSFT=results\MSFT\MSFT_..._obv_macd_data.csv NVDA=results\NVDA\NVDA_..._obv_macd_data.csv --initial-capital 100000
```

Backtest rule:
- day 1 only collect signal, no position
- invest in symbols with `tt1[t] > tt1[t-1]`
- equal weight across investable symbols
- daily rebalance at close
- no transaction costs

### 3) One-shot pipeline (recommended)

This runs signal generation first, then feeds generated CSV into backtest:

```powershell
.\.venv\Scripts\python.exe run_signal_and_backtest.py --symbols AAPL MSFT NVDA NFLX --start 2025-04-25 --end 2026-04-26 --interval 1d --initial-capital 100000
```

Optional:
- `--save-signal-plot` save per-symbol OBV plot
- `--no-backtest-plot` skip equity/drawdown PNG

## Outputs

- **CSV** (and **PNG** if plotting): `results/<SYMBOL>/<SYMBOL>_<interval>_<start>_<end>_obv_macd_data.csv` (and `_obv_macd_plot.png`).
- Exported CSV columns: `Date`, `b5`, `tt1`, `Open`, `High`, `Low`, `Close`, `Volume`.
- Full indicator frame from `obv_macd_indicator` also includes `macd`, `oc`, `out`, `obvema`, `ma`, pivot flags, etc.
- **Backtest outputs:** `results/backtest/` with equity curve, drawdown curve, daily pnl, top10 contributors CSV, and optional PNG charts.

## Data

OHLCV from **yfinance**. **Interval:** `"1d"`, `"1wk"`, `"1mo"`. **Period** (when not using start/end): e.g. `"1y"`, `"2y"`, `"5y"`.

## Project layout

```
obv_macd_signal/
├── README.md
├── requirements.txt
├── run_obv_macd.py      # CLI entry
├── run_backtest_from_csv.py    # Backtest from existing signal CSVs
├── run_signal_and_backtest.py  # One-shot: signal -> backtest
├── obv_macd/
│   ├── __init__.py
│   └── pipeline.py      # generate_signal_csvs
├── backtest/
│   ├── __init__.py
│   └── engine.py        # run_backtest_from_signal_csvs
├── service.py           # Optional old microservice
├── macroservice.py      # Optional old macroservice
├── src/
│   ├── __init__.py
│   ├── data.py          # yfinance fetch
│   ├── signals.py       # obv_macd_indicator (Pine port)
│   ├── strategy.py      # run(symbol, period, interval)
│   ├── obv_macd_job.py  # run_obv_macd_job — used by CLI and service
│   └── macro_backtest_job.py # portfolio backtest engine
├── notebooks/
├── results/
└── tests/
```

If you use **`run.bat`**, edit ticker/dates inside it or prefer the CLI examples above.
