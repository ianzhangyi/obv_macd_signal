from __future__ import annotations

from pathlib import Path
from typing import Any

from src.obv_macd_job import run_obv_macd_job


def generate_signal_csvs(
    symbols: list[str],
    *,
    start: str | None = None,
    end: str | None = None,
    period: str | None = "1y",
    interval: str = "1d",
    results_root: Path | None = None,
    save_plot: bool = False,
) -> dict[str, Any]:
    """
    Generate OBV-MACD signal CSV for each symbol.

    Returns dict with per-symbol output paths and metadata.
    """
    clean_symbols = [s.upper().strip() for s in symbols if s and s.strip()]
    if not clean_symbols:
        raise ValueError("symbols must not be empty")

    outputs: list[dict[str, Any]] = []
    for symbol in clean_symbols:
        result = run_obv_macd_job(
            symbol,
            start=start,
            end=end,
            period=period,
            interval=interval,
            results_root=results_root,
            save_plot=save_plot,
            print_table=False,
        )
        outputs.append(result)

    return {
        "symbols": clean_symbols,
        "interval": interval,
        "start": start,
        "end": end,
        "period": period,
        "files": outputs,
    }
