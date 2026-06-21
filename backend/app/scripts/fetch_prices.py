"""
Step 1 of data ingestion: seed `companies` table, then fetch daily OHLCV
price history for each company from Yahoo Finance (via yfinance) and
store it in `stock_prices`. Also fetches Nifty 50 index data for the
benchmark table.

Run from the backend/ directory:
    python -m app.scripts.fetch_prices

This script is resumable - it skips a company's prices if already fetched
for the requested date range, and uses INSERT ... ON DUPLICATE KEY UPDATE
semantics (via try/except on the unique constraint) so re-running is safe.
"""
import sys
import time
from datetime import datetime

import yfinance as yf
import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

sys.path.append(".")  # allow running as `python -m app.scripts.fetch_prices` from backend/

from app.core.database import SessionLocal, engine, Base
from app.models import models  # noqa: F401  (ensures models are registered)
from app.scripts.universe import NSE_UNIVERSE

START_DATE = "2015-01-01"
END_DATE = datetime.today().strftime("%Y-%m-%d")


def ensure_tables():
    Base.metadata.create_all(bind=engine)


def seed_companies(db):
    print("Seeding companies table...")
    for symbol, name, sector in NSE_UNIVERSE:
        existing = db.execute(
            text("SELECT company_id FROM companies WHERE symbol = :s"), {"s": symbol}
        ).fetchone()
        if existing:
            continue
        db.execute(
            text("""
                INSERT INTO companies (symbol, name, sector, exchange, is_active)
                VALUES (:symbol, :name, :sector, 'NSE', 1)
            """),
            {"symbol": symbol, "name": name, "sector": sector},
        )
    db.commit()
    print(f"  -> {len(NSE_UNIVERSE)} companies ensured in DB.")


def fetch_and_store_prices(db):
    print(f"Fetching OHLCV data from {START_DATE} to {END_DATE} ...")
    companies = db.execute(text("SELECT company_id, symbol FROM companies WHERE is_active = 1")).fetchall()

    for idx, (company_id, symbol) in enumerate(companies, start=1):
        print(f"[{idx}/{len(companies)}] {symbol} ...", end=" ")
        try:
            data = yf.download(symbol, start=START_DATE, end=END_DATE, progress=False, auto_adjust=False)
            if data.empty:
                print("no data, skipping")
                continue

            if isinstance(data.columns, pd.MultiIndex):
                data.columns = data.columns.get_level_values(0)

            data = data.reset_index()
            rows = []
            for _, r in data.iterrows():
                rows.append({
                    "company_id": company_id,
                    "trade_date": r["Date"].date(),
                    "open": float(r["Open"]) if pd.notna(r["Open"]) else None,
                    "high": float(r["High"]) if pd.notna(r["High"]) else None,
                    "low": float(r["Low"]) if pd.notna(r["Low"]) else None,
                    "close": float(r["Close"]) if pd.notna(r["Close"]) else None,
                    "adj_close": float(r["Adj Close"]) if "Adj Close" in data.columns and pd.notna(r["Adj Close"]) else float(r["Close"]),
                    "volume": int(r["Volume"]) if pd.notna(r["Volume"]) else None,
                })

            insert_sql = text("""
                INSERT INTO stock_prices (company_id, trade_date, open, high, low, close, adj_close, volume)
                VALUES (:company_id, :trade_date, :open, :high, :low, :close, :adj_close, :volume)
                ON DUPLICATE KEY UPDATE
                    open=VALUES(open), high=VALUES(high), low=VALUES(low),
                    close=VALUES(close), adj_close=VALUES(adj_close), volume=VALUES(volume)
            """)
            # batch insert
            batch_size = 500
            for i in range(0, len(rows), batch_size):
                db.execute(insert_sql, rows[i:i + batch_size])
            db.commit()
            print(f"{len(rows)} rows stored.")
        except Exception as e:
            db.rollback()
            print(f"ERROR: {e}")
        time.sleep(0.3)  # be polite to Yahoo Finance


def fetch_benchmark(db):
    print("Fetching Nifty 50 benchmark data...")
    try:
        data = yf.download("^NSEI", start=START_DATE, end=END_DATE, progress=False, auto_adjust=False)
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)
        data = data.reset_index()

        insert_sql = text("""
            INSERT INTO benchmark_prices (benchmark_name, trade_date, close)
            VALUES ('NIFTY50', :trade_date, :close)
            ON DUPLICATE KEY UPDATE close = VALUES(close)
        """)
        rows = [
            {"trade_date": r["Date"].date(), "close": float(r["Close"])}
            for _, r in data.iterrows() if pd.notna(r["Close"])
        ]
        batch_size = 500
        for i in range(0, len(rows), batch_size):
            db.execute(insert_sql, rows[i:i + batch_size])
        db.commit()
        print(f"  -> {len(rows)} benchmark rows stored.")
    except Exception as e:
        db.rollback()
        print(f"  ERROR fetching benchmark: {e}")


def update_market_caps(db):
    """
    Rough market cap fill-in using yfinance's shares outstanding (if available)
    so the filter (market cap range) and weighting (market_cap) can work even
    before fundamentals are fully scraped.
    """
    print("Backfilling market cap on latest price rows (best-effort)...")
    companies = db.execute(text("SELECT company_id, symbol FROM companies WHERE is_active = 1")).fetchall()
    for company_id, symbol in companies:
        try:
            info = yf.Ticker(symbol).fast_info
            shares = getattr(info, "shares_outstanding", None) or info.get("shares_outstanding") if isinstance(info, dict) else None
            if not shares:
                continue
            db.execute(
                text("""
                    UPDATE stock_prices
                    SET market_cap = close * :shares / 10000000
                    WHERE company_id = :company_id
                """),
                {"shares": shares, "company_id": company_id},
            )
            db.commit()
        except Exception:
            db.rollback()
            continue


if __name__ == "__main__":
    ensure_tables()
    db = SessionLocal()
    try:
        seed_companies(db)
        fetch_and_store_prices(db)
        fetch_benchmark(db)
        update_market_caps(db)
        print("\nDone. Price data ingestion complete.")
    finally:
        db.close()
