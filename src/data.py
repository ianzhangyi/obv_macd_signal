"""
Fetch US stock price and volume data (e.g. via yfinance).
"""
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


def get_stock_data(
    symbol: str,
    start: str | None = None,
    end: str | None = None,
    period: str = "1y",
) -> pd.DataFrame:
    """
    Download OHLCV data for a US stock.

    Args:
        symbol: Ticker (e.g. 'AAPL', 'SPY').
        start: Start date 'YYYY-MM-DD'. Optional if period is set.
        end: End date 'YYYY-MM-DD'. Optional.
        period: Valid period if start/end not set: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y.

    Returns:
        DataFrame with columns Open, High, Low, Close, Volume, etc.
    """
    ticker = yf.Ticker(symbol)
    df = ticker.history(start=start, end=end, period=period, auto_adjust=True)
    if df.empty:
        raise ValueError(f"No data returned for {symbol}")
    return df


def get_multiple_symbols(
    symbols: list[str],
    start: str | None = None,
    end: str | None = None,
    period: str = "1y",
) -> dict[str, pd.DataFrame]:
    """Fetch OHLCV for multiple tickers. Keys are symbols."""
    return {s: get_stock_data(s, start=start, end=end, period=period) for s in symbols}
