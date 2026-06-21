"""
SQLAlchemy ORM models - mirror the tables defined in database/schema.sql
"""
from sqlalchemy import (
    Column, Integer, BigInteger, String, Date, DateTime, DECIMAL,
    Boolean, ForeignKey, Enum, JSON, UniqueConstraint, func
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class Company(Base):
    __tablename__ = "companies"

    company_id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    sector = Column(String(128), index=True)
    industry = Column(String(128))
    exchange = Column(String(16), default="NSE")
    isin = Column(String(32))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    prices = relationship("StockPrice", back_populates="company", cascade="all, delete-orphan")
    financials = relationship("Financial", back_populates="company", cascade="all, delete-orphan")
    metrics = relationship("Metric", back_populates="company", cascade="all, delete-orphan")


class StockPrice(Base):
    __tablename__ = "stock_prices"
    __table_args__ = (UniqueConstraint("company_id", "trade_date", name="uq_company_date"),)

    price_id = Column(BigInteger, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    trade_date = Column(Date, nullable=False, index=True)
    open = Column(DECIMAL(18, 4))
    high = Column(DECIMAL(18, 4))
    low = Column(DECIMAL(18, 4))
    close = Column(DECIMAL(18, 4))
    adj_close = Column(DECIMAL(18, 4))
    volume = Column(BigInteger)
    market_cap = Column(DECIMAL(20, 2))
    created_at = Column(DateTime, server_default=func.now())

    company = relationship("Company", back_populates="prices")


class Financial(Base):
    __tablename__ = "financials"
    __table_args__ = (
        UniqueConstraint("company_id", "period_end", "period_type", name="uq_company_period"),
    )

    financial_id = Column(BigInteger, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    period_end = Column(Date, nullable=False, index=True)
    period_type = Column(Enum("quarterly", "annual", name="period_type_enum"), default="annual")

    revenue = Column(DECIMAL(20, 2))
    operating_profit = Column(DECIMAL(20, 2))
    net_profit = Column(DECIMAL(20, 2))
    eps = Column(DECIMAL(12, 4))

    total_assets = Column(DECIMAL(20, 2))
    total_equity = Column(DECIMAL(20, 2))
    total_debt = Column(DECIMAL(20, 2))
    current_assets = Column(DECIMAL(20, 2))
    current_liabilities = Column(DECIMAL(20, 2))

    operating_cash_flow = Column(DECIMAL(20, 2))
    investing_cash_flow = Column(DECIMAL(20, 2))
    financing_cash_flow = Column(DECIMAL(20, 2))
    free_cash_flow = Column(DECIMAL(20, 2))

    shares_outstanding = Column(BigInteger)
    created_at = Column(DateTime, server_default=func.now())

    company = relationship("Company", back_populates="financials")


class Metric(Base):
    __tablename__ = "metrics"
    __table_args__ = (UniqueConstraint("company_id", "as_of_date", name="uq_company_asof"),)

    metric_id = Column(BigInteger, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    as_of_date = Column(Date, nullable=False, index=True)

    roce = Column(DECIMAL(10, 4))
    roe = Column(DECIMAL(10, 4))
    pe_ratio = Column(DECIMAL(10, 4))
    pb_ratio = Column(DECIMAL(10, 4))
    debt_to_equity = Column(DECIMAL(10, 4))
    current_ratio = Column(DECIMAL(10, 4))
    operating_margin = Column(DECIMAL(10, 4))
    net_margin = Column(DECIMAL(10, 4))
    sales_growth_yoy = Column(DECIMAL(10, 4))
    profit_growth_yoy = Column(DECIMAL(10, 4))
    dividend_yield = Column(DECIMAL(10, 4))
    market_cap_cr = Column(DECIMAL(20, 2), index=True)
    created_at = Column(DateTime, server_default=func.now())

    company = relationship("Company", back_populates="metrics")


class BacktestRun(Base):
    __tablename__ = "backtest_runs"

    run_id = Column(String(36), primary_key=True)
    run_name = Column(String(255))
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    rebalance_freq = Column(Enum("monthly", "quarterly", "yearly", name="rebal_freq_enum"), nullable=False)
    portfolio_size = Column(Integer, nullable=False)
    weighting_method = Column(Enum("equal", "market_cap", "metric", name="weighting_enum"), nullable=False)
    weighting_metric = Column(String(64))
    initial_capital = Column(DECIMAL(20, 2), nullable=False)
    filters_json = Column(JSON)
    ranking_json = Column(JSON)

    final_value = Column(DECIMAL(20, 2))
    cagr = Column(DECIMAL(10, 4))
    sharpe_ratio = Column(DECIMAL(10, 4))
    max_drawdown = Column(DECIMAL(10, 4))
    volatility = Column(DECIMAL(10, 4))
    win_rate = Column(DECIMAL(10, 4))
    benchmark_cagr = Column(DECIMAL(10, 4))
    status = Column(Enum("running", "completed", "failed", name="status_enum"), default="running")
    created_at = Column(DateTime, server_default=func.now())


class BacktestEquityCurve(Base):
    __tablename__ = "backtest_equity_curve"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    run_id = Column(String(36), ForeignKey("backtest_runs.run_id", ondelete="CASCADE"), nullable=False)
    date_point = Column(Date, nullable=False)
    portfolio_value = Column(DECIMAL(20, 2), nullable=False)
    benchmark_value = Column(DECIMAL(20, 2))
    drawdown = Column(DECIMAL(10, 4))


class BacktestHolding(Base):
    __tablename__ = "backtest_holdings"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    run_id = Column(String(36), ForeignKey("backtest_runs.run_id", ondelete="CASCADE"), nullable=False)
    rebalance_date = Column(Date, nullable=False)
    company_id = Column(Integer, ForeignKey("companies.company_id"), nullable=False)
    weight = Column(DECIMAL(10, 6), nullable=False)
    entry_price = Column(DECIMAL(18, 4))
    exit_price = Column(DECIMAL(18, 4))
    period_return = Column(DECIMAL(10, 4))
    rank_score = Column(DECIMAL(10, 4))


class BenchmarkPrice(Base):
    __tablename__ = "benchmark_prices"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    benchmark_name = Column(String(64), default="NIFTY50")
    trade_date = Column(Date, nullable=False)
    close = Column(DECIMAL(18, 4), nullable=False)
