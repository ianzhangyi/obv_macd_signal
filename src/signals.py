"""
OBV MACD Indicator — port of TradingView Pine Script.
Study: OBV MACD Indicator (overlay=false).

Point-in-time: at each bar we use only that bar and past bars (no future data).
The first slope_len bars have no regression input so tt1/b5 are NaN there.
"""
from __future__ import annotations

import pandas as pd
import numpy as np
from typing import Literal

# --- Pine helpers (Pine uses population stdev; EMA with alpha = 2/(len+1)) ---
def _sma(series: pd.Series, length: int) -> pd.Series:
    return series.rolling(length, min_periods=length).mean()

def _ema(series: pd.Series, length: int) -> pd.Series:
    return series.ewm(span=length, adjust=False).mean()

def _stdev_pine(series: pd.Series, length: int) -> pd.Series:
    return series.rolling(length, min_periods=length).std(ddof=0)

def _nz(series: pd.Series, fill: float) -> pd.Series:
    return series.fillna(fill)

# --- MA types (Pine defaults: DEMA, len 9) ---
def _dema(series: pd.Series, length: int) -> pd.Series:
    ma1 = _ema(series, length)
    ma2 = _ema(ma1, length)
    return 2 * ma1 - ma2

def _tema(series: pd.Series, length: int) -> pd.Series:
    ma1 = _ema(series, length)
    ma2 = _ema(ma1, length)
    ma3 = _ema(ma2, length)
    return 3 * (ma1 - ma2) + ma3

def _tdema(series: pd.Series, length: int) -> pd.Series:
    ma1 = _dema(series, length)
    ma2 = _dema(ma1, length)
    ma3 = _dema(ma2, length)
    return 3 * (ma1 - ma2) + ma3

def _ttema(series: pd.Series, length: int) -> pd.Series:
    ma1 = _tema(series, length)
    ma2 = _tema(ma1, length)
    ma3 = _tema(ma2, length)
    return 3 * (ma1 - ma2) + ma3

def _wma(series: pd.Series, length: int) -> pd.Series:
    weights = np.arange(1, length + 1, dtype=float)
    def wma_calc(x):
        if len(x) < length:
            return np.nan
        return np.dot(x[-length:], weights) / weights.sum()
    return series.rolling(length, min_periods=length).apply(wma_calc, raw=True)

def _hma(series: pd.Series, length: int) -> pd.Series:
    half = max(1, length // 2)
    return _wma(2 * _wma(series, half) - _wma(series, length), int(round(np.sqrt(length))))

def _thma(series: pd.Series, length: int) -> pd.Series:
    ma1 = _hma(series, length)
    ma2 = _hma(ma1, length)
    ma3 = _hma(ma2, length)
    return 3 * (ma1 - ma2) + ma3

def _zlema(series: pd.Series, length: int) -> pd.Series:
    lag = max(0, round((length - 1) / 2))
    zlsrc = series + (series - series.shift(lag))
    return _ema(zlsrc, length)

def _zldema(series: pd.Series, length: int) -> pd.Series:
    lag = max(0, round((length - 1) / 2))
    zlsrc = series + (series - series.shift(lag))
    return _dema(zlsrc, length)

def _zltema(series: pd.Series, length: int) -> pd.Series:
    lag = max(0, round((length - 1) / 2))
    zlsrc = series + (series - series.shift(lag))
    return _tema(zlsrc, length)

def _dzlema(series: pd.Series, length: int) -> pd.Series:
    ma1 = _zlema(series, length)
    ma2 = _zlema(ma1, length)
    return 2 * ma1 - ma2

def _tzlema(series: pd.Series, length: int) -> pd.Series:
    ma1 = _zlema(series, length)
    ma2 = _zlema(ma1, length)
    ma3 = _zlema(ma2, length)
    return 3 * (ma1 - ma2) + ma3

def _llema(series: pd.Series, length: int) -> pd.Series:
    srcnew = 0.25 * series + 0.5 * series.shift(1) + 0.25 * series.shift(2)
    return _ema(srcnew, length)

def _nma(series: pd.Series, length1: int, length2: int) -> pd.Series:
    lam = length1 / length2
    alpha = lam * (length1 - 1) / (length1 - lam)
    ma1 = _ema(series, length1)
    ma2 = _ema(ma1, length2)
    return (1 + alpha) * ma1 - alpha * ma2

def _myma(
    series: pd.Series,
    length: int,
    ma_type: str,
    len1: int = 26,
) -> pd.Series:
    if ma_type == "EMA":
        return _ema(series, length)
    if ma_type == "DEMA":
        return _dema(series, length)
    if ma_type == "TEMA":
        return _tema(series, length)
    if ma_type == "TDEMA":
        return _tdema(series, length)
    if ma_type == "TTEMA":
        return _ttema(series, length)
    if ma_type == "THMA":
        return _thma(series, length)
    if ma_type == "ZLEMA":
        return _zlema(series, length)
    if ma_type == "ZLDEMA":
        return _zldema(series, length)
    if ma_type == "ZLTEMA":
        return _zltema(series, length)
    if ma_type == "DZLEMA":
        return _dzlema(series, length)
    if ma_type == "TZLEMA":
        return _tzlema(series, length)
    if ma_type == "LLEMA":
        return _llema(series, length)
    if ma_type == "NMA":
        return _nma(series, length, len1)
    if ma_type == "AVG":
        return (_ttema(series, length) + _tdema(series, length)) / 2
    return _dema(series, length)


def calc_slope(src: pd.Series, length: int) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Pine calcSlope: linear regression over last `length` values. per = i+1 (2..len5+1), val = src5[len5-i]. Returns (slope, average, intercept)."""
    def regress(y: np.ndarray) -> tuple[float, float, float]:
        n = len(y)
        if n < length:
            return np.nan, np.nan, np.nan
        # Pine: for i=1 to len5, val=src5[len5-i], per=i+1
        # For a trailing window y[-length:], this maps to chronological order (oldest -> newest).
        y_vals = y[-length:]
        x = np.arange(2, length + 2, dtype=float)
        sum_x = x.sum()
        sum_y = y_vals.sum()
        sum_xx = (x * x).sum()
        sum_xy = (x * y_vals).sum()
        slope = (length * sum_xy - sum_x * sum_y) / (length * sum_xx - sum_x * sum_x)
        average = sum_y / length
        intercept = average - slope * sum_x / length + slope
        return slope, average, intercept

    slopes, avgs, intercepts = [], [], []
    for i in range(len(src)):
        y = src.iloc[: i + 1].values
        s, a, inter = regress(y)
        slopes.append(s)
        avgs.append(a)
        intercepts.append(inter)
    idx = src.index
    return (
        pd.Series(slopes, index=idx),
        pd.Series(avgs, index=idx),
        pd.Series(intercepts, index=idx),
    )


def _t_channels(src: pd.Series, p: float = 1.0) -> tuple[pd.Series, pd.Series, pd.Series]:
    """T-Channels (Alex Grover), closely matching Pine v4 expression semantics."""
    src_arr = np.asarray(src, dtype=float)
    n = len(src_arr)
    b5 = np.full(n, np.nan)
    dev5 = np.full(n, np.nan)
    oc = np.full(n, np.nan)

    cum_abs = 0.0

    for i in range(n):
        src15 = src_arr[i]

        # nz(b5[1], src15)
        b5_prev = b5[i - 1] if i > 0 else np.nan
        prev_nz = src15 if np.isnan(b5_prev) else b5_prev

        # a15 = cum(abs(src15 - nz(b5[1],src15))) / n5 * p, n5 = cum(1)-1 = bar_index
        abs_term = abs(src15 - prev_nz) if (not np.isnan(src15) and not np.isnan(prev_nz)) else np.nan
        if not np.isnan(abs_term):
            cum_abs += abs_term
        n5 = float(i)
        a15 = (cum_abs / n5) * p if n5 != 0 else np.nan

        # b5 := src15 > nz(b5[1],src15) + a15 ? src15 :
        #       src15 < nz(b5[1],src15) - a15 ? src15 : nz(b5[1],src15)
        cond_up = (src15 > (prev_nz + a15)) if (not np.isnan(src15) and not np.isnan(prev_nz + a15)) else False
        cond_dn = (src15 < (prev_nz - a15)) if (not np.isnan(src15) and not np.isnan(prev_nz - a15)) else False
        if cond_up or cond_dn:
            b5_i = src15
        else:
            b5_i = prev_nz
        b5[i] = b5_i

        # dev5 := change(b5) ? a15 : nz(dev5[1],a15)
        b5_change = b5_i - b5_prev if (i > 0 and not np.isnan(b5_i) and not np.isnan(b5_prev)) else np.nan
        dev5_prev = dev5[i - 1] if i > 0 else np.nan
        dev5_nz = a15 if np.isnan(dev5_prev) else dev5_prev
        if not np.isnan(b5_change) and b5_change != 0:
            dev5[i] = a15
        else:
            dev5[i] = dev5_nz

        # oc := change(b5) > 0 ? 1 : change(b5) < 0 ? -1 : nz(oc[1])
        oc_prev = oc[i - 1] if i > 0 else np.nan
        if not np.isnan(b5_change) and b5_change > 0:
            oc[i] = 1.0
        elif not np.isnan(b5_change) and b5_change < 0:
            oc[i] = -1.0
        else:
            oc[i] = oc_prev

    idx = src.index
    return pd.Series(b5, index=idx), pd.Series(dev5, index=idx), pd.Series(oc, index=idx)


def _highestbars_abs(series: pd.Series, length: int) -> pd.Series:
    """Pine-like abs(highestbars(series, length))."""
    values = np.asarray(series, dtype=float)
    out = np.full(len(values), np.nan)
    for i in range(len(values)):
        start = max(0, i - length + 1)
        window = values[start : i + 1]
        if len(window) == 0 or np.all(np.isnan(window)):
            continue
        # highestbars returns offset to most recent highest (0 means current bar)
        max_val = np.nanmax(window)
        rel_idxs = np.where(window == max_val)[0]
        rel_idx = rel_idxs[-1]
        abs_idx = start + rel_idx
        out[i] = abs(i - abs_idx)
    return pd.Series(out, index=series.index)


def _lowestbars_abs(series: pd.Series, length: int) -> pd.Series:
    """Pine-like abs(lowestbars(series, length))."""
    values = np.asarray(series, dtype=float)
    out = np.full(len(values), np.nan)
    for i in range(len(values)):
        start = max(0, i - length + 1)
        window = values[start : i + 1]
        if len(window) == 0 or np.all(np.isnan(window)):
            continue
        min_val = np.nanmin(window)
        rel_idxs = np.where(window == min_val)[0]
        rel_idx = rel_idxs[-1]
        abs_idx = start + rel_idx
        out[i] = abs(i - abs_idx)
    return pd.Series(out, index=series.index)


def obv_macd_indicator(
    df: pd.DataFrame,
    *,
    window_len: int = 28,
    v_len: int = 14,
    obv_ema_len: int = 1,
    ma_type: str = "DEMA",
    ma_len: int = 9,
    slow_length: int = 26,
    slope_len: int = 2,
    slope_offset: int = 0,
    xbars: int = 50,
    trend_signal_window: int = 63,
) -> pd.DataFrame:
    """
    Compute OBV MACD indicator (Pine port).

    Expects df with columns: High, Low, Close, Volume.
    Returns df with columns: out, obvema, ma, macd, tt1, b5, oc, and inputs preserved.
    """
    high = df["High"]
    low = df["Low"]
    close = df["Close"]
    volume = df["Volume"]

    src1 = close
    price_spread = _stdev_pine(high - low, window_len).replace(0, np.nan)

    change_close = src1.diff()
    sign_change = np.sign(change_close).fillna(0)
    v = (sign_change * volume).cumsum()
    smooth = _sma(v, v_len)
    v_spread = _stdev_pine(v - smooth, window_len).replace(0, np.nan)
    shadow = (v - smooth) / v_spread * price_spread
    out = pd.Series(np.where(shadow > 0, high + shadow, low + shadow), index=df.index)

    obvema = _ema(out, obv_ema_len)
    src = obvema

    ma = _myma(src, ma_len, ma_type)
    slow_ma = _ema(close, slow_length)
    macd = ma - slow_ma

    slope_s, avg_s, intercept_s = calc_slope(macd, slope_len)
    tt1 = intercept_s + slope_s * (slope_len - slope_offset)
    # No ffill/bfill: first slope_len bars are NaN (not enough data for regression). Keeps calculation
    # strictly point-in-time (no future information). T-Channels handles leading NaN.

    # ts (trend signal): rolling z-score of tt1 — primary signal for downstream use
    ts_roll_mean = tt1.rolling(trend_signal_window, min_periods=trend_signal_window).mean()
    ts_roll_std = tt1.rolling(trend_signal_window, min_periods=trend_signal_window).std(ddof=0).replace(0, np.nan)
    ts = (tt1 - ts_roll_mean) / ts_roll_std

    b5, dev5, oc = _t_channels(tt1, p=1.0)

    # DIVS/pivot section from Pine
    upper = tt1
    lower = tt1
    hb = _highestbars_abs(upper, xbars)
    lb = _lowestbars_abs(lower, xbars)

    max_close = pd.Series(np.nan, index=df.index)
    max_upper = pd.Series(np.nan, index=df.index)
    min_close = pd.Series(np.nan, index=df.index)
    min_lower = pd.Series(np.nan, index=df.index)
    pivoth = pd.Series(np.nan, index=df.index, dtype=float)
    pivotl = pd.Series(np.nan, index=df.index, dtype=float)

    for i in range(len(df)):
        c = close.iloc[i]
        u = upper.iloc[i]
        l = lower.iloc[i]
        hb_i = hb.iloc[i]
        lb_i = lb.iloc[i]

        prev_max = max_close.iloc[i - 1] if i > 0 else np.nan
        prev_max_upper = max_upper.iloc[i - 1] if i > 0 else np.nan
        prev_min = min_close.iloc[i - 1] if i > 0 else np.nan
        prev_min_lower = min_lower.iloc[i - 1] if i > 0 else np.nan

        max_i = c if hb_i == 0 else (c if np.isnan(prev_max) else prev_max)
        max_upper_i = u if hb_i == 0 else (u if np.isnan(prev_max_upper) else prev_max_upper)
        min_i = c if lb_i == 0 else (c if np.isnan(prev_min) else prev_min)
        min_lower_i = l if lb_i == 0 else (l if np.isnan(prev_min_lower) else prev_min_lower)

        if not np.isnan(c) and (np.isnan(max_i) or c > max_i):
            max_i = c
        if not np.isnan(u) and (np.isnan(max_upper_i) or u > max_upper_i):
            max_upper_i = u
        # keep original Pine typo/logic intent from script
        if not np.isnan(c) and not np.isnan(min_lower_i) and c < min_lower_i:
            min_lower_i = l
        if not np.isnan(l) and (np.isnan(min_lower_i) or l < min_lower_i):
            min_lower_i = l

        max_close.iloc[i] = max_i
        max_upper.iloc[i] = max_upper_i
        min_close.iloc[i] = min_i
        min_lower.iloc[i] = min_lower_i

        if i >= 3:
            mu0, mu2, mu3 = max_upper.iloc[i], max_upper.iloc[i - 2], max_upper.iloc[i - 3]
            ml0, ml2, ml3 = min_lower.iloc[i], min_lower.iloc[i - 2], min_lower.iloc[i - 3]
            pivoth.iloc[i] = 1.0 if (mu0 == mu2 and mu2 != mu3) else np.nan
            pivotl.iloc[i] = 1.0 if (ml0 == ml2 and ml2 != ml3) else np.nan

    result = df.copy()
    result["obv_cum"] = v
    result["out"] = out
    result["obvema"] = obvema
    result["ma"] = ma
    result["macd"] = macd
    result["tt1"] = tt1
    result["ts"] = ts
    result["b5"] = b5
    result["oc"] = oc
    result["hb"] = hb
    result["lb"] = lb
    result["max_upper"] = max_upper
    result["min_lower"] = min_lower
    result["pivoth"] = pivoth
    result["pivotl"] = pivotl
    return result
