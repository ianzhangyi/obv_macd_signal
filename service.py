"""
OBV MACD HTTP microservice for backtest / other services to call.

Run from project root:
  uvicorn service:app --host 0.0.0.0 --port 8080
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.obv_macd_job import run_obv_macd_job

app = FastAPI(title="OBV MACD", version="1.0.0")


class ObvMacdRequest(BaseModel):
    symbol: str = Field(..., description="Ticker, e.g. NFLX")
    start: str | None = Field(None, description="Start date YYYY-MM-DD (use with end or alone)")
    end: str | None = Field(None, description="End date YYYY-MM-DD (yfinance exclusive)")
    period: str | None = Field("1y", description="yfinance period if start is omitted")
    interval: str = Field("1d", description="1d, 1wk, 1mo")
    vwma_n: int = Field(20, ge=1, le=500)
    save_plot: bool = True


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/obv-macd")
def obv_macd(req: ObvMacdRequest):
    try:
        return run_obv_macd_job(
            req.symbol,
            start=req.start,
            end=req.end,
            period=req.period,
            interval=req.interval,
            vwma_n=req.vwma_n,
            results_root=ROOT,
            save_plot=req.save_plot,
            print_table=False,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
