"""
API routes for reference data - companies list, available metric fields, sectors.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import get_db

router = APIRouter(prefix="/api/meta", tags=["meta"])

AVAILABLE_FILTER_FIELDS = [
    {"field": "market_cap_cr", "label": "Market Cap (Cr)"},
    {"field": "roce", "label": "ROCE (%)"},
    {"field": "roe", "label": "ROE (%)"},
    {"field": "pe_ratio", "label": "P/E Ratio"},
    {"field": "pb_ratio", "label": "P/B Ratio"},
    {"field": "debt_to_equity", "label": "Debt to Equity"},
    {"field": "current_ratio", "label": "Current Ratio"},
    {"field": "operating_margin", "label": "Operating Margin (%)"},
    {"field": "net_margin", "label": "Net Margin (%)"},
    {"field": "sales_growth_yoy", "label": "Sales Growth YoY (%)"},
    {"field": "profit_growth_yoy", "label": "Profit Growth YoY (%)"},
    {"field": "dividend_yield", "label": "Dividend Yield (%)"},
]


@router.get("/filter-fields")
def get_filter_fields():
    return AVAILABLE_FILTER_FIELDS


@router.get("/companies")
def get_companies(db: Session = Depends(get_db)):
    rows = db.execute(
        text("SELECT company_id, symbol, name, sector FROM companies WHERE is_active = 1 ORDER BY name")
    ).mappings().all()
    return [dict(r) for r in rows]


@router.get("/stats")
def get_db_stats(db: Session = Depends(get_db)):
    """Quick sanity-check endpoint: counts of rows in each table."""
    out = {}
    for table in ["companies", "stock_prices", "financials", "metrics", "backtest_runs", "benchmark_prices"]:
        count = db.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
        out[table] = count
    return out
