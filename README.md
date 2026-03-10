# US Stock Price–Volume Trend Following Strategy

A quantitative strategy that uses US equity price and volume to generate trend-following signals.

## Overview

This project implements a **price–volume trend following** approach:

- Uses price trends (e.g. moving averages, breakouts) for direction.
- Uses volume (e.g. relative volume, volume trend) to confirm or filter signals.

## Setup

1. **Clone the repository** (if you haven’t already):

   ```bash
   git clone https://github.com/YOUR_USERNAME/us-stock-trend-following.git
   cd us-stock-trend-following
   ```

2. **Create a virtual environment** (recommended):

   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   ```

3. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

## Usage

- Run the strategy script:

  ```bash
  python src/strategy.py
  ```

- Or explore and backtest in Jupyter:

  ```bash
  jupyter notebook notebooks/
  ```

## Project structure

```
us-stock-trend-following/
├── README.md
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── strategy.py      # Main strategy logic
│   ├── data.py          # Data fetching (e.g. yfinance)
│   └── signals.py       # Price–volume signal logic
├── notebooks/           # Analysis and backtests
└── tests/
```

## Data

Uses free daily US equity data (e.g. via `yfinance`). For production use, consider a licensed data provider.

## License

MIT (or your choice).
