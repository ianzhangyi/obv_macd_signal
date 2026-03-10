"""
Run the US stock price-volume trend following strategy.
"""
import pandas as pd
from datetime import datetime, timedelta

from .data import get_stock_data
from .signals import combined_signal, price_trend_signal, volume_confirmation


def run_demo(symbol: str = "SPY", period: str = "1y") -> pd.DataFrame:
    """
    Fetch data, compute signals, and return a DataFrame with Close and signals.
    """
    print(f"Fetching {symbol} for period={period}...")
    df = get_stock_data(symbol, period=period)

    df["trend"] = price_trend_signal(df["Close"], fast=20, slow=50)
    df["vol_ok"] = volume_confirmation(df["Volume"], window=20, threshold=1.2)
    df["signal"] = combined_signal(
        df["Close"],
        df["Volume"],
        fast=20,
        slow=50,
        vol_window=20,
        vol_threshold=1.2,
        require_volume=True,
    )

    print(f"Last 5 rows (Close + signals):\n{df[['Close', 'Volume', 'trend', 'vol_ok', 'signal']].tail()}")
    return df


if __name__ == "__main__":
    run_demo("SPY", period="1y")
