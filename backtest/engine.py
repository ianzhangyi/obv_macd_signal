from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def _compute_ts_from_tt1(tt1: pd.Series, window: int = 63) -> pd.Series:
    roll_mean = tt1.rolling(window, min_periods=window).mean()
    roll_std = tt1.rolling(window, min_periods=window).std(ddof=0).replace(0, np.nan)
    return (tt1 - roll_mean) / roll_std


def _read_signal_csv(path: Path, symbol: str, ts_window: int = 63) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "Date" not in df.columns or "Close" not in df.columns:
        raise ValueError(f"{path} must contain Date and Close columns")
    if "ts" in df.columns:
        out = df[["Date", "Close", "ts"]].copy()
    elif "tt1" in df.columns:
        tmp = df[["Date", "Close", "tt1"]].copy()
        tt1 = pd.to_numeric(tmp["tt1"], errors="coerce")
        tmp["ts"] = _compute_ts_from_tt1(tt1, ts_window)
        out = tmp[["Date", "Close", "ts"]]
    else:
        raise ValueError(f"{path} must contain ts or tt1 column")
    out["Date"] = pd.to_datetime(out["Date"])
    out = out.sort_values("Date").set_index("Date")
    return out.rename(columns={"Close": f"{symbol}_Close", "ts": f"{symbol}_ts"})


def run_backtest_from_signal_csvs(
    signal_csv_by_symbol: dict[str, str | Path],
    *,
    interval: str = "1d",
    initial_capital: float = 100_000.0,
    results_root: Path | None = None,
    save_plot: bool = True,
) -> dict[str, Any]:
    """
    Backtest rule:
    - First day only collects signal, no holdings.
    - On date t, invest equally in symbols where ts[t] > ts[t-1] (ts = trend signal, z-score of tt1).
    - Rebalance daily at close.
    """
    if not signal_csv_by_symbol:
        raise ValueError("signal_csv_by_symbol must not be empty")
    if initial_capital <= 0:
        raise ValueError("initial_capital must be > 0")

    clean_symbols = sorted([s.upper().strip() for s in signal_csv_by_symbol.keys() if s.strip()])
    frames: list[pd.DataFrame] = []
    normalized_paths: dict[str, Path] = {}
    for symbol in clean_symbols:
        csv_path = Path(signal_csv_by_symbol[symbol]).resolve()
        if not csv_path.exists():
            raise ValueError(f"Signal CSV not found for {symbol}: {csv_path}")
        normalized_paths[symbol] = csv_path
        frames.append(_read_signal_csv(csv_path, symbol))

    merged = pd.concat(frames, axis=1, join="inner").dropna()
    if len(merged) < 3:
        raise ValueError("Not enough aligned rows across signal CSVs for backtest")

    close_cols = [f"{s}_Close" for s in clean_symbols]
    ts_cols = [f"{s}_ts" for s in clean_symbols]

    close_df = merged[close_cols].copy()
    ts_df = merged[ts_cols].copy()
    close_returns = close_df.pct_change().fillna(0.0)
    signal_up = ts_df.gt(ts_df.shift(1))
    signal_up.columns = clean_symbols

    dates = merged.index
    equity_curve: list[float] = [float(initial_capital)]
    daily_pnl_rows: list[dict[str, Any]] = []
    contribution = {s: 0.0 for s in clean_symbols}
    capital = float(initial_capital)

    weights_prev = {s: 0.0 for s in clean_symbols}
    daily_pnl_rows.append({"Date": dates[0].strftime("%Y-%m-%d"), "PortfolioPnL": 0.0})

    for i in range(1, len(dates)):
        dt = dates[i]

        pnl_today = 0.0
        for s in clean_symbols:
            r = float(close_returns.loc[dt, f"{s}_Close"])
            pnl_s = capital * weights_prev[s] * r
            contribution[s] += pnl_s
            pnl_today += pnl_s
        capital += pnl_today
        equity_curve.append(capital)
        daily_pnl_rows.append({"Date": dt.strftime("%Y-%m-%d"), "PortfolioPnL": pnl_today})

        investable = [s for s in clean_symbols if bool(signal_up.loc[dt, s])]
        if investable:
            w = 1.0 / len(investable)
            weights_prev = {s: (w if s in investable else 0.0) for s in clean_symbols}
        else:
            weights_prev = {s: 0.0 for s in clean_symbols}

    equity_series = pd.Series(equity_curve, index=dates, name="Equity")
    cummax = equity_series.cummax()
    drawdown_series = (equity_series / cummax) - 1.0
    total_pnl = float(equity_series.iloc[-1] - initial_capital)
    total_return = float((equity_series.iloc[-1] / initial_capital) - 1.0)

    contrib_df = (
        pd.DataFrame([{"symbol": s, "pnl_amount": float(v)} for s, v in contribution.items()])
        .sort_values("pnl_amount", ascending=False)
        .reset_index(drop=True)
    )
    if abs(total_pnl) > 1e-12:
        contrib_df["pct_of_total_pnl"] = contrib_df["pnl_amount"] / total_pnl
    else:
        contrib_df["pct_of_total_pnl"] = 0.0
    top10 = contrib_df.head(10).copy()

    root = results_root or Path(__file__).resolve().parent.parent
    result_dir = root / "results" / "backtest"
    result_dir.mkdir(parents=True, exist_ok=True)

    run_start = dates.min().strftime("%Y%m%d")
    run_end = dates.max().strftime("%Y%m%d")
    run_tag = f"{'-'.join(clean_symbols)}_{interval}_{run_start}_{run_end}"

    equity_path = result_dir / f"{run_tag}_equity_curve.csv"
    drawdown_path = result_dir / f"{run_tag}_drawdown_curve.csv"
    pnl_path = result_dir / f"{run_tag}_daily_pnl.csv"
    top10_path = result_dir / f"{run_tag}_top10_contributors.csv"

    equity_series.rename("equity").to_csv(equity_path, index_label="Date")
    drawdown_series.rename("drawdown").to_csv(drawdown_path, index_label="Date")
    pd.DataFrame(daily_pnl_rows).to_csv(pnl_path, index=False)
    top10.to_csv(top10_path, index=False)

    equity_plot_path: Path | None = None
    drawdown_plot_path: Path | None = None
    if save_plot:
        fig1, ax1 = plt.subplots(figsize=(11, 5))
        ax1.plot(equity_series.index, equity_series.values, color="navy", linewidth=1.6)
        ax1.set_title("Portfolio Equity Curve")
        ax1.set_ylabel("Portfolio Value")
        ax1.set_xlabel("Date")
        ax1.grid(True, alpha=0.3)
        fig1.tight_layout()
        equity_plot_path = result_dir / f"{run_tag}_equity_curve.png"
        fig1.savefig(equity_plot_path, dpi=150, bbox_inches="tight")
        plt.close(fig1)

        fig2, ax2 = plt.subplots(figsize=(11, 5))
        ax2.plot(drawdown_series.index, drawdown_series.values, color="crimson", linewidth=1.6)
        ax2.fill_between(drawdown_series.index, drawdown_series.values, 0.0, color="crimson", alpha=0.2)
        ax2.set_title("Portfolio Drawdown Curve")
        ax2.set_ylabel("Drawdown")
        ax2.set_xlabel("Date")
        ax2.grid(True, alpha=0.3)
        fig2.tight_layout()
        drawdown_plot_path = result_dir / f"{run_tag}_drawdown_curve.png"
        fig2.savefig(drawdown_plot_path, dpi=150, bbox_inches="tight")
        plt.close(fig2)

    return {
        "symbols": clean_symbols,
        "interval": interval,
        "start_date": dates.min().isoformat()[:10],
        "end_date": dates.max().isoformat()[:10],
        "initial_capital": initial_capital,
        "final_equity": float(equity_series.iloc[-1]),
        "total_pnl": total_pnl,
        "total_return": total_return,
        "max_drawdown": float(drawdown_series.min()),
        "rows": int(len(dates)),
        "run_tag": run_tag,
        "signal_csv_by_symbol": {k: str(v) for k, v in normalized_paths.items()},
        "equity_csv_path": str(equity_path.resolve()),
        "drawdown_csv_path": str(drawdown_path.resolve()),
        "daily_pnl_csv_path": str(pnl_path.resolve()),
        "top10_csv_path": str(top10_path.resolve()),
        "equity_plot_path": str(equity_plot_path.resolve()) if equity_plot_path else None,
        "drawdown_plot_path": str(drawdown_plot_path.resolve()) if drawdown_plot_path else None,
        "top10_contributors": top10.to_dict(orient="records"),
    }
