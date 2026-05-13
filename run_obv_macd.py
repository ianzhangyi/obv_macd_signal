"""
Fetch data, compute OBV MACD, plot + CSV.

CLI (parameters for automation / other services):
  python run_obv_macd.py --symbol NFLX --start 2024-04-25 --end 2025-04-25 --interval 1d --vwma-n 30

Or relative window:
  python run_obv_macd.py --symbol SPY --period 2y --interval 1d
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.obv_macd_job import run_obv_macd_job


def _parse_args():
    p = argparse.ArgumentParser(description="OBV MACD: fetch, compute, export CSV + plot")
    p.add_argument("--symbol", "-s", required=True, help="Ticker, e.g. NFLX")
    p.add_argument("--start", help="Start date YYYY-MM-DD (omit with --period)")
    p.add_argument("--end", help="End date YYYY-MM-DD (optional; yfinance end is exclusive)")
    p.add_argument("--period", default=None, help="yfinance period if --start not set (default: 1y)")
    p.add_argument("--interval", "-i", default="1d", help="Bar size: 1d, 1wk, 1mo")
    p.add_argument("--vwma-n", type=int, default=20, help="VWMA length on price chart")
    p.add_argument("--no-plot", action="store_true", help="Only write CSV")
    p.add_argument("--quiet", "-q", action="store_true", help="Do not print table")
    return p.parse_args()


def main():
    args = _parse_args()
    if args.start is None and args.period is None:
        args.period = "1y"

    result = run_obv_macd_job(
        args.symbol,
        start=args.start,
        end=args.end,
        period=args.period,
        interval=args.interval,
        vwma_n=args.vwma_n,
        save_plot=not args.no_plot,
        print_table=not args.quiet,
    )
    print(f"\nSaved csv to  {result['csv_path']}")
    if result.get("plot_path"):
        print(f"Saved plot to {result['plot_path']}")
    return result


if __name__ == "__main__":
    main()
