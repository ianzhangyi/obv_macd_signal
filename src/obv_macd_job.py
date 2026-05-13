"""
OBV MACD: fetch, compute, export CSV + plot. Used by CLI and HTTP service.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from .data import get_stock_data
from .signals import obv_macd_indicator


def run_obv_macd_job(
    symbol: str,
    *,
    start: str | None = None,
    end: str | None = None,
    period: str | None = "1y",
    interval: str = "1d",
    vwma_n: int = 20,
    results_root: Path | None = None,
    save_plot: bool = True,
    print_table: bool = False,
) -> dict[str, Any]:
    """
    symbol: ticker (e.g. NFLX)
    start/end: YYYY-MM-DD (inclusive start; end is yfinance exclusive, we pass through)
    period: used only when start is None (yfinance period string)
    """
    symbol = symbol.upper().strip()
    if start:
        df = get_stock_data(symbol, start=start, end=end, period=None, interval=interval)
    else:
        df = get_stock_data(symbol, start=None, end=end, period=period or "1y", interval=interval)
    if "Volume" not in df.columns:
        raise ValueError("No Volume in data")
    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()

    out = obv_macd_indicator(df)
    start_date = out.index.min().strftime("%Y%m%d")
    end_date = out.index.max().strftime("%Y%m%d")
    run_tag = f"{symbol}_{interval}_{start_date}_{end_date}"

    export_df = out.reset_index()
    if "Date" not in export_df.columns:
        export_df = export_df.rename(columns={export_df.columns[0]: "Date"})
    export_df["Date"] = export_df["Date"].dt.strftime("%Y-%m-%d")
    export_df = export_df[["Date", "b5", "tt1", "ts", "Open", "High", "Low", "Close", "Volume"]]

    if print_table:
        print("\nDate + OBV signal + OHLCV:")
        print(export_df.to_string(index=False))

    root = results_root or Path(__file__).resolve().parent.parent
    result_dir = root / "results" / symbol
    result_dir.mkdir(parents=True, exist_ok=True)
    out_csv_path = result_dir / f"{run_tag}_obv_macd_data.csv"
    export_df.to_csv(out_csv_path, index=False)

    out_plot_path: Path | None = None
    if save_plot:
        fig, (ax1, ax2, ax3) = plt.subplots(
            3, 1, figsize=(12, 9), height_ratios=[1.2, 1, 1], sharex=True
        )
        fig.suptitle(f"{symbol} — OBV MACD Indicator ({interval})", fontsize=12)

        x = out.index
        oc = out["oc"]
        turn_blue = (oc == 1.0) & (oc.shift(1) == -1.0)
        turn_red = (oc == -1.0) & (oc.shift(1) == 1.0)
        vwma_n_series = (
            (out["Close"] * out["Volume"]).rolling(vwma_n, min_periods=1).sum()
            / out["Volume"].rolling(vwma_n, min_periods=1).sum()
        )

        ax1.plot(x, out["Close"], color="black", linewidth=0.8, label="Close")
        ax1.plot(x, vwma_n_series, color="green", linewidth=1.2, label=f"VWMA({vwma_n})")
        ax1.scatter(
            x[turn_blue], out.loc[turn_blue, "Close"], c="blue", s=60, zorder=5,
            label="OBV turns blue", marker="o", edgecolors="darkblue", linewidths=1.5,
        )
        ax1.scatter(
            x[turn_red], out.loc[turn_red, "Close"], c="red", s=60, zorder=5,
            label="OBV turns red", marker="o", edgecolors="darkred", linewidths=1.5,
        )
        ax1.set_ylabel("Price")
        ax1.legend(loc="upper left")
        ax1.grid(True, alpha=0.3)
        ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))

        ax2.axhline(0, color="black", linewidth=2)
        colors = out["oc"].map({1.0: "blue", -1.0: "red", 0: "gray"}).fillna("gray")
        ax2.scatter(x, out["b5"], c=colors, s=8, alpha=0.8)
        ax2.plot(x, out["b5"], color="gray", linewidth=0.6, alpha=0.5)
        pivot_high = out["pivoth"] == 1.0
        pivot_low = out["pivotl"] == 1.0
        ax2.scatter(
            x[pivot_high], (out.loc[pivot_high, "max_upper"] + 2.0),
            c="red", s=45, marker="v", alpha=0.9, label="Pivot High",
        )
        ax2.scatter(
            x[pivot_low], (out.loc[pivot_low, "min_lower"] - 2.0),
            c="blue", s=45, marker="^", alpha=0.9, label="Pivot Low",
        )
        ax2.set_ylabel("OBV MACD (b5)")
        ax2.grid(True, alpha=0.3)
        ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax2.legend(loc="upper left")

        # Same as ax2 but series is tt1 instead of b5
        ax3.axhline(0, color="black", linewidth=2)
        ax3.scatter(x, out["ts"], c=colors, s=8, alpha=0.8)
        ax3.plot(x, out["ts"], color="gray", linewidth=0.6, alpha=0.5)
        ax3.scatter(
            x[pivot_high], (out.loc[pivot_high, "max_upper"] + 2.0),
            c="red", s=45, marker="v", alpha=0.9, label="Pivot High",
        )
        ax3.scatter(
            x[pivot_low], (out.loc[pivot_low, "min_lower"] - 2.0),
            c="blue", s=45, marker="^", alpha=0.9, label="Pivot Low",
        )
        ax3.set_ylabel("ts (trend signal, z-score of tt1)")
        ax3.set_xlabel("Date")
        ax3.grid(True, alpha=0.3)
        ax3.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax3.legend(loc="upper left")

        plt.tight_layout()
        out_plot_path = result_dir / f"{run_tag}_obv_macd_plot.png"
        plt.savefig(out_plot_path, dpi=150, bbox_inches="tight")
        plt.close(fig)

    return {
        "symbol": symbol,
        "interval": interval,
        "start_date": out.index.min().isoformat()[:10],
        "end_date": out.index.max().isoformat()[:10],
        "rows": len(out),
        "csv_path": str(out_csv_path.resolve()),
        "plot_path": str(out_plot_path.resolve()) if out_plot_path else None,
        "run_tag": run_tag,
    }
