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
    period: str | None = "1y",
    interval: str = "1d",
) -> pd.DataFrame:
    """
    Download OHLCV data for a US stock.

    Args:
        symbol: Ticker (e.g. 'AAPL', 'SPY').
        start: Start date 'YYYY-MM-DD'. Optional if period is set.
        end: End date 'YYYY-MM-DD'. Optional.
        period: Valid period if start is not set: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y. Ignored when start is set.
        interval: Bar frequency: '1d' (daily), '1wk' (weekly), '1mo' (monthly).

    Returns:
        DataFrame with columns Open, High, Low, Close, Volume, etc.
    """
    ticker = yf.Ticker(symbol)
    if start is not None:
        df = ticker.history(start=start, end=end, interval=interval, auto_adjust=True)
    else:
        df = ticker.history(period=period or "1y", end=end, interval=interval, auto_adjust=True)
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
