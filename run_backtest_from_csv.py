from __future__ import annotations

import argparse
from pathlib import Path

from backtest import run_backtest_from_signal_csvs


def _parse_args():
    p = argparse.ArgumentParser(description="Run backtest from existing per-symbol OBV MACD CSV files.")
    p.add_argument("--symbol-csv", nargs="+", required=True, help="Pairs like AAPL=path.csv MSFT=path.csv")
    p.add_argument("--interval", default="1d", help="Bar size label used in output file names")
    p.add_argument("--initial-capital", type=float, default=100000.0, help="Initial capital")
    p.add_argument("--no-plot", action="store_true", help="Do not save backtest plots")
    return p.parse_args()


def _parse_symbol_csv_pairs(items: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Invalid --symbol-csv entry: {item}. Expected SYMBOL=path.csv")
        symbol, csv_path = item.split("=", 1)
        symbol = symbol.upper().strip()
        csv_path = csv_path.strip()
        if not symbol or not csv_path:
            raise ValueError(f"Invalid --symbol-csv entry: {item}")
        mapping[symbol] = csv_path
    return mapping


def main():
    args = _parse_args()
    signal_map = _parse_symbol_csv_pairs(args.symbol_csv)
    root = Path(__file__).resolve().parent

    result = run_backtest_from_signal_csvs(
        signal_map,
        interval=args.interval,
        initial_capital=args.initial_capital,
        results_root=root,
        save_plot=not args.no_plot,
    )
    print(f"Final equity: {result['final_equity']:.2f}")
    print(f"Total return: {result['total_return']:.2%}")
    print(f"Max drawdown: {result['max_drawdown']:.2%}")
    print(f"Top10 CSV:    {result['top10_csv_path']}")


if __name__ == "__main__":
    main()
