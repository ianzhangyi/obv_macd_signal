"""
OBV MACD indicator — entry point.
"""
from .data import get_stock_data
from .signals import obv_macd_indicator


def run(symbol: str = "SPY", period: str = "2y", interval: str = "1d"):
    """Fetch data and compute OBV MACD. Returns DataFrame with indicator columns."""
    df = get_stock_data(symbol, period=period, interval=interval)
    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
    return obv_macd_indicator(df)


if __name__ == "__main__":
    result = run(symbol="SPY", period="2y", interval="1d")
    print(result[["Close", "macd", "tt1", "b5", "oc"]].tail(10))
