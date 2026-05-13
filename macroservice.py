"""
Macro backtest HTTP microservice.

Run from project root:
  uvicorn macroservice:app --host 127.0.0.1 --port 8090
"""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macro_backtest_job import run_macro_backtest_job

app = FastAPI(title="OBV MACD Macro Backtest", version="1.0.0")


class MacroBacktestRequest(BaseModel):
    symbols: list[str] = Field(..., min_length=1, description="Stock universe, e.g. ['AAPL','MSFT']")
    start: str | None = Field(None, description="Start date YYYY-MM-DD")
    end: str | None = Field(None, description="End date YYYY-MM-DD (yfinance exclusive)")
    period: str | None = Field("1y", description="Used when start is omitted")
    interval: str = Field("1d", description="1d, 1wk, 1mo")
    initial_capital: float = Field(100000.0, gt=0)
    save_plot: bool = True


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/macro-backtest")
def macro_backtest(req: MacroBacktestRequest):
    try:
        return run_macro_backtest_job(
            req.symbols,
            start=req.start,
            end=req.end,
            period=req.period,
            interval=req.interval,
            initial_capital=req.initial_capital,
            results_root=ROOT,
            save_plot=req.save_plot,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
