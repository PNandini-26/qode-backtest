"""
API routes - backtest execution, history, export.
"""
import io
from datetime import datetime

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import get_db
from app.schemas.schemas import BacktestRequest, BacktestResponse, RunSummaryOut
from app.services.backtest_engine import BacktestEngine
from app.services.persistence import save_backtest_result

router = APIRouter(prefix="/api/backtest", tags=["backtest"])

# simple in-memory cache of last results, keyed by run_id, for CSV export
_RESULT_CACHE: dict = {}


@router.post("/run", response_model=BacktestResponse)
def run_backtest(req: BacktestRequest, db: Session = Depends(get_db)):
    if req.start_date >= req.end_date:
        raise HTTPException(400, "start_date must be before end_date")
    if req.weighting_method == "metric" and not req.weighting_metric:
        raise HTTPException(400, "weighting_metric is required when weighting_method = 'metric'")

    engine = BacktestEngine(db, req)
    try:
        result = engine.run()
    except Exception as e:
        raise HTTPException(500, f"Backtest failed: {str(e)}")

    try:
        save_backtest_result(db, req, result)
    except Exception:
        db.rollback()  # don't fail the request if saving history fails

    _RESULT_CACHE[result["run_id"]] = result
    return result


@router.get("/history", response_model=list[RunSummaryOut])
def get_history(db: Session = Depends(get_db), limit: int = 20):
    rows = db.execute(
        text("""
            SELECT run_id, run_name, start_date, end_date, cagr, sharpe_ratio,
                   max_drawdown, final_value, created_at
            FROM backtest_runs
            ORDER BY created_at DESC
            LIMIT :limit
        """),
        {"limit": limit},
    ).mappings().all()
    return [
        {**dict(r), "created_at": r["created_at"].isoformat() if r["created_at"] else None}
        for r in rows
    ]


@router.get("/{run_id}/export/csv")
def export_csv(run_id: str):
    result = _RESULT_CACHE.get(run_id)
    if not result:
        raise HTTPException(404, "Run not found in cache. Re-run the backtest to export.")

    holdings_df = pd.DataFrame(result["holdings_log"])
    buf = io.StringIO()
    holdings_df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=backtest_{run_id}.csv"},
    )


@router.get("/{run_id}/export/excel")
def export_excel(run_id: str):
    result = _RESULT_CACHE.get(run_id)
    if not result:
        raise HTTPException(404, "Run not found in cache. Re-run the backtest to export.")

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        pd.DataFrame(result["equity_curve"]).to_excel(writer, sheet_name="Equity Curve", index=False)
        pd.DataFrame(result["holdings_log"]).to_excel(writer, sheet_name="Holdings Log", index=False)
        pd.DataFrame([result["metrics"]]).to_excel(writer, sheet_name="Metrics", index=False)
        pd.DataFrame(result["top_winners"]).to_excel(writer, sheet_name="Top Winners", index=False)
        pd.DataFrame(result["top_losers"]).to_excel(writer, sheet_name="Top Losers", index=False)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=backtest_{run_id}.xlsx"},
    )
