from __future__ import annotations

import argparse
from pathlib import Path

from backtest import run_backtest_from_signal_csvs
from obv_macd import generate_signal_csvs


def _parse_args():
    p = argparse.ArgumentParser(
        description="One-shot pipeline: generate OBV MACD signal CSVs, then run backtest from CSVs."
    )
    p.add_argument("--symbols", nargs="+", required=True, help="Stock symbols, e.g. AAPL MSFT NVDA")
    p.add_argument("--start", help="Start date YYYY-MM-DD (omit with --period)")
    p.add_argument("--end", help="End date YYYY-MM-DD (yfinance end is exclusive)")
    p.add_argument("--period", default=None, help="yfinance period if --start not set (default: 1y)")
    p.add_argument("--interval", default="1d", help="Bar size: 1d, 1wk, 1mo")
    p.add_argument("--initial-capital", type=float, default=100000.0, help="Initial capital")
    p.add_argument("--save-signal-plot", action="store_true", help="Also save per-symbol signal plots")
    p.add_argument("--no-backtest-plot", action="store_true", help="Do not save backtest plots")
    return p.parse_args()


def main():
    args = _parse_args()
    if args.start is None and args.period is None:
        args.period = "1y"

    root = Path(__file__).resolve().parent
    signal_result = generate_signal_csvs(
        args.symbols,
        start=args.start,
        end=args.end,
        period=args.period,
        interval=args.interval,
        results_root=root,
        save_plot=args.save_signal_plot,
    )
    signal_map = {item["symbol"]: item["csv_path"] for item in signal_result["files"]}

    backtest_result = run_backtest_from_signal_csvs(
        signal_map,
        interval=args.interval,
        initial_capital=args.initial_capital,
        results_root=root,
        save_plot=not args.no_backtest_plot,
    )

    print("\nSignal CSVs generated:")
    for symbol, csv_path in signal_map.items():
        print(f"- {symbol}: {csv_path}")

    print("\nBacktest completed:")
    print(f"Final equity: {backtest_result['final_equity']:.2f}")
    print(f"Total PnL:    {backtest_result['total_pnl']:.2f}")
    print(f"Total return: {backtest_result['total_return']:.2%}")
    print(f"Max drawdown: {backtest_result['max_drawdown']:.2%}")
    print(f"Equity CSV:   {backtest_result['equity_csv_path']}")
    print(f"Drawdown CSV: {backtest_result['drawdown_csv_path']}")
    print(f"Top10 CSV:    {backtest_result['top10_csv_path']}")
    if backtest_result.get("equity_plot_path"):
        print(f"Equity plot:  {backtest_result['equity_plot_path']}")
    if backtest_result.get("drawdown_plot_path"):
        print(f"DD plot:      {backtest_result['drawdown_plot_path']}")

    print("\nTop contributors:")
    for row in backtest_result["top10_contributors"]:
        print(
            f"- {row['symbol']}: pnl={row['pnl_amount']:.2f}, "
            f"pct_of_total={row['pct_of_total_pnl']:.2%}"
        )


if __name__ == "__main__":
    main()
