"""
Persist a backtest result (run, equity curve, holdings) to MySQL.
"""
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models.models import BacktestRun, BacktestEquityCurve, BacktestHolding, Company
from app.schemas.schemas import BacktestRequest


def save_backtest_result(db: Session, req: BacktestRequest, result: dict):
    run = BacktestRun(
        run_id=result["run_id"],
        run_name=result["run_name"],
        start_date=req.start_date,
        end_date=req.end_date,
        rebalance_freq=req.rebalance_freq,
        portfolio_size=req.portfolio_size,
        weighting_method=req.weighting_method,
        weighting_metric=req.weighting_metric,
        initial_capital=req.initial_capital,
        filters_json=[f.model_dump() for f in req.filters],
        ranking_json=[r.model_dump() for r in req.ranking],
        final_value=result["metrics"]["final_value"],
        cagr=result["metrics"]["cagr"],
        sharpe_ratio=result["metrics"]["sharpe_ratio"],
        max_drawdown=result["metrics"]["max_drawdown"],
        volatility=result["metrics"]["volatility"],
        win_rate=result["metrics"]["win_rate"],
        benchmark_cagr=result["metrics"].get("benchmark_cagr"),
        status="completed",
    )
    db.add(run)
    db.flush()

    for point in result["equity_curve"]:
        db.add(BacktestEquityCurve(
            run_id=run.run_id,
            date_point=point["date"],
            portfolio_value=point["portfolio_value"],
            benchmark_value=point.get("benchmark_value"),
            drawdown=point["drawdown"],
        ))

    # map symbol -> company_id for holdings
    symbol_map = {c.symbol: c.company_id for c in db.query(Company).all()}

    for h in result["holdings_log"]:
        company_id = symbol_map.get(h["symbol"])
        if company_id is None:
            continue
        db.add(BacktestHolding(
            run_id=run.run_id,
            rebalance_date=h["rebalance_date"],
            company_id=company_id,
            weight=h["weight"],
            entry_price=h["entry_price"],
            exit_price=h["exit_price"],
            period_return=h["period_return"],
            rank_score=h.get("rank_score"),
        ))

    db.commit()
    return run.run_id
