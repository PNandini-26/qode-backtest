"""
Pydantic schemas - define the shape of API requests and responses.
"""
from datetime import date
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


# ---------- Filter / Ranking config (used inside BacktestRequest) ----------

class FilterRule(BaseModel):
    field: str                      # e.g. "roce", "market_cap_cr", "net_profit"
    operator: Literal["gt", "gte", "lt", "lte", "eq", "between"]
    value: float
    value2: Optional[float] = None  # used when operator == "between"


class RankRule(BaseModel):
    field: str                      # e.g. "roe", "pe_ratio"
    direction: Literal["asc", "desc"] = "desc"
    weight: float = 1.0             # used for composite ranking (averaging)


# ---------- Backtest request ----------

class BacktestRequest(BaseModel):
    run_name: Optional[str] = "Untitled Strategy"
    start_date: date
    end_date: date
    rebalance_freq: Literal["monthly", "quarterly", "yearly"]
    portfolio_size: int = Field(gt=0, le=200)
    weighting_method: Literal["equal", "market_cap", "metric"]
    weighting_metric: Optional[str] = None   # required if weighting_method == "metric"
    initial_capital: float = Field(gt=0)
    filters: List[FilterRule] = []
    ranking: List[RankRule] = []
    compare_to_benchmark: bool = True


# ---------- Backtest response pieces ----------

class EquityCurvePoint(BaseModel):
    date: date
    portfolio_value: float
    benchmark_value: Optional[float] = None
    drawdown: float


class HoldingLog(BaseModel):
    rebalance_date: date
    symbol: str
    name: str
    weight: float
    entry_price: Optional[float]
    exit_price: Optional[float]
    period_return: Optional[float]
    rank_score: Optional[float]


class PerformanceMetrics(BaseModel):
    final_value: float
    total_return_pct: float
    cagr: float
    sharpe_ratio: float
    max_drawdown: float
    volatility: float
    win_rate: float
    benchmark_cagr: Optional[float] = None
    benchmark_total_return_pct: Optional[float] = None


class TopMover(BaseModel):
    symbol: str
    name: str
    return_pct: float
    rebalance_date: date


class BacktestResponse(BaseModel):
    run_id: str
    run_name: str
    metrics: PerformanceMetrics
    equity_curve: List[EquityCurvePoint]
    holdings_log: List[HoldingLog]
    top_winners: List[TopMover]
    top_losers: List[TopMover]


# ---------- Misc ----------

class CompanyOut(BaseModel):
    company_id: int
    symbol: str
    name: str
    sector: Optional[str]

    class Config:
        from_attributes = True


class RunSummaryOut(BaseModel):
    run_id: str
    run_name: Optional[str]
    start_date: date
    end_date: date
    cagr: Optional[float]
    sharpe_ratio: Optional[float]
    max_drawdown: Optional[float]
    final_value: Optional[float]
    created_at: Optional[str]

    class Config:
        from_attributes = True
