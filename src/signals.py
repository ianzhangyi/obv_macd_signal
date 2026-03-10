"""
Price-volume trend following signals.
"""
import pandas as pd
import numpy as np


def price_trend_signal(
    close: pd.Series,
    fast: int = 20,
    slow: int = 50,
) -> pd.Series:
    """
    Simple trend: long when fast MA > slow MA, else neutral/negative.
    Returns 1 (bullish), -1 (bearish), 0 (neutral).
    """
    ma_fast = close.rolling(fast, min_periods=1).mean()
    ma_slow = close.rolling(slow, min_periods=1).mean()
    raw = np.sign(ma_fast - ma_slow)
    return raw.replace(0, np.nan).ffill().fillna(0).astype(int)


def volume_confirmation(
    volume: pd.Series,
    window: int = 20,
    threshold: float = 1.2,
) -> pd.Series:
    """
    Volume confirmation: 1 when current volume > threshold * rolling mean volume.
    """
    vol_ma = volume.rolling(window, min_periods=1).mean()
    return (volume > (threshold * vol_ma)).astype(int)


def combined_signal(
    close: pd.Series,
    volume: pd.Series,
    fast: int = 20,
    slow: int = 50,
    vol_window: int = 20,
    vol_threshold: float = 1.2,
    require_volume: bool = True,
) -> pd.Series:
    """
    Trend following with optional volume confirmation:
    - Long (1): price trend is up and (if require_volume) volume is above average.
    - Short (-1): price trend is down.
    - Otherwise 0.
    """
    trend = price_trend_signal(close, fast=fast, slow=slow)
    vol_ok = volume_confirmation(volume, window=vol_window, threshold=vol_threshold)
    if require_volume:
        long_ok = (trend == 1) & (vol_ok == 1)
        signal = np.where(long_ok, 1, np.where(trend == -1, -1, 0))
    else:
        signal = trend.values
    return pd.Series(signal, index=close.index)
