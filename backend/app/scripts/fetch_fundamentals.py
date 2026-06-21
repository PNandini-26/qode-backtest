"""
Step 2 of data ingestion: fetch fundamental data (P&L, Balance Sheet, Cash Flow)
for each company using yfinance, store into `financials`, then compute
derived ratios (ROCE, ROE, P/E, etc.) into `metrics`.

Run from the backend/ directory (after fetch_prices.py):
    python -m app.scripts.fetch_fundamentals

NOTE: yfinance typically returns the last ~4 years of annual financials for
NSE-listed tickers. This is sufficient to demonstrate the full pipeline
(filtering, ranking, point-in-time lookups). For deeper history, the script
can be extended to scrape Screener.in (see backend/app/scripts/screener_scraper.py
for a stub showing the pattern).
"""
import sys
import time

import yfinance as yf
import pandas as pd
from sqlalchemy import text

sys.path.append(".")

from app.core.database import SessionLocal
from app.scripts.universe import NSE_UNIVERSE


def safe_get(df: pd.DataFrame, row_name: str, col):
    try:
        if row_name in df.index:
            val = df.loc[row_name, col]
            return float(val) if pd.notna(val) else None
    except Exception:
        pass
    return None


def fetch_company_fundamentals(symbol: str):
    """Returns a list of dicts, one per fiscal year end, with raw financial fields."""
    t = yf.Ticker(symbol)
    try:
        income = t.financials          # annual P&L
        balance = t.balance_sheet      # annual balance sheet
        cashflow = t.cashflow          # annual cash flow
    except Exception as e:
        print(f"   could not fetch statements for {symbol}: {e}")
        return []

    if income is None or income.empty:
        return []

    records = []
    for col in income.columns:  # columns are period-end Timestamps
        period_end = col.date() if hasattr(col, "date") else col

        revenue = safe_get(income, "Total Revenue", col)
        op_profit = safe_get(income, "Operating Income", col)
        net_profit = safe_get(income, "Net Income", col)
        eps = safe_get(income, "Basic EPS", col)

        total_assets = safe_get(balance, "Total Assets", col) if balance is not None else None
        total_equity = safe_get(balance, "Stockholders Equity", col) if balance is not None else None
        total_debt = safe_get(balance, "Total Debt", col) if balance is not None else None
        current_assets = safe_get(balance, "Current Assets", col) if balance is not None else None
        current_liabilities = safe_get(balance, "Current Liabilities", col) if balance is not None else None

        ocf = safe_get(cashflow, "Operating Cash Flow", col) if cashflow is not None else None
        icf = safe_get(cashflow, "Investing Cash Flow", col) if cashflow is not None else None
        fcf_financing = safe_get(cashflow, "Financing Cash Flow", col) if cashflow is not None else None
        free_cf = safe_get(cashflow, "Free Cash Flow", col) if cashflow is not None else None

        records.append({
            "period_end": period_end,
            "period_type": "annual",
            "revenue": revenue,
            "operating_profit": op_profit,
            "net_profit": net_profit,
            "eps": eps,
            "total_assets": total_assets,
            "total_equity": total_equity,
            "total_debt": total_debt,
            "current_assets": current_assets,
            "current_liabilities": current_liabilities,
            "operating_cash_flow": ocf,
            "investing_cash_flow": icf,
            "financing_cash_flow": fcf_financing,
            "free_cash_flow": free_cf,
        })
    return records


def store_financials(db, company_id: int, records: list):
    insert_sql = text("""
        INSERT INTO financials (
            company_id, period_end, period_type, revenue, operating_profit, net_profit, eps,
            total_assets, total_equity, total_debt, current_assets, current_liabilities,
            operating_cash_flow, investing_cash_flow, financing_cash_flow, free_cash_flow
        ) VALUES (
            :company_id, :period_end, :period_type, :revenue, :operating_profit, :net_profit, :eps,
            :total_assets, :total_equity, :total_debt, :current_assets, :current_liabilities,
            :operating_cash_flow, :investing_cash_flow, :financing_cash_flow, :free_cash_flow
        )
        ON DUPLICATE KEY UPDATE
            revenue=VALUES(revenue), operating_profit=VALUES(operating_profit),
            net_profit=VALUES(net_profit), eps=VALUES(eps),
            total_assets=VALUES(total_assets), total_equity=VALUES(total_equity),
            total_debt=VALUES(total_debt), current_assets=VALUES(current_assets),
            current_liabilities=VALUES(current_liabilities),
            operating_cash_flow=VALUES(operating_cash_flow),
            investing_cash_flow=VALUES(investing_cash_flow),
            financing_cash_flow=VALUES(financing_cash_flow),
            free_cash_flow=VALUES(free_cash_flow)
    """)
    for r in records:
        db.execute(insert_sql, {"company_id": company_id, **r})
    db.commit()


def compute_and_store_metrics(db, company_id: int, symbol: str):
    """
    Compute ratios for each fiscal year using financials + price near that
    period end (for P/E, P/B, market cap). Stored with as_of_date = period_end
    so the backtest engine can look these up point-in-time without leakage.
    """
    financials = db.execute(
        text("SELECT * FROM financials WHERE company_id = :cid ORDER BY period_end"),
        {"cid": company_id},
    ).mappings().all()

    if not financials:
        return

    for i, f in enumerate(financials):
        period_end = f["period_end"]

        price_row = db.execute(
            text("""
                SELECT close FROM stock_prices
                WHERE company_id = :cid AND trade_date <= :pe
                ORDER BY trade_date DESC LIMIT 1
            """),
            {"cid": company_id, "pe": period_end},
        ).fetchone()
        price = float(price_row[0]) if price_row else None

        roce = None
        if f["operating_profit"] and f["total_assets"] and f["current_liabilities"] is not None:
            capital_employed = float(f["total_assets"]) - float(f["current_liabilities"] or 0)
            if capital_employed:
                roce = float(f["operating_profit"]) / capital_employed * 100

        roe = None
        if f["net_profit"] and f["total_equity"]:
            roe = float(f["net_profit"]) / float(f["total_equity"]) * 100

        debt_to_equity = None
        if f["total_debt"] is not None and f["total_equity"]:
            debt_to_equity = float(f["total_debt"]) / float(f["total_equity"])

        current_ratio = None
        if f["current_assets"] and f["current_liabilities"]:
            current_ratio = float(f["current_assets"]) / float(f["current_liabilities"])

        operating_margin = None
        if f["operating_profit"] and f["revenue"]:
            operating_margin = float(f["operating_profit"]) / float(f["revenue"]) * 100

        net_margin = None
        if f["net_profit"] and f["revenue"]:
            net_margin = float(f["net_profit"]) / float(f["revenue"]) * 100

        sales_growth = None
        profit_growth = None
        if i > 0:
            prev = financials[i - 1]
            if prev["revenue"] and f["revenue"]:
                sales_growth = (float(f["revenue"]) - float(prev["revenue"])) / abs(float(prev["revenue"])) * 100
            if prev["net_profit"] and f["net_profit"]:
                profit_growth = (float(f["net_profit"]) - float(prev["net_profit"])) / abs(float(prev["net_profit"])) * 100

        pe_ratio = None
        if price and f["eps"] and float(f["eps"]) != 0:
            pe_ratio = price / float(f["eps"])

        shares_outstanding_row = db.execute(
            text("SELECT shares_outstanding FROM financials WHERE company_id=:cid AND period_end=:pe"),
            {"cid": company_id, "pe": period_end},
        ).fetchone()

        market_cap_cr = None
        pb_ratio = None
        if price and f["net_profit"] and f["eps"] and float(f["eps"]) != 0:
            implied_shares = float(f["net_profit"]) / float(f["eps"])
            market_cap_cr = (price * implied_shares) / 1e7  # convert to Crores
            if f["total_equity"]:
                book_value_per_share = float(f["total_equity"]) / implied_shares
                if book_value_per_share:
                    pb_ratio = price / book_value_per_share

        upsert_sql = text("""
            INSERT INTO metrics (
                company_id, as_of_date, roce, roe, pe_ratio, pb_ratio, debt_to_equity,
                current_ratio, operating_margin, net_margin, sales_growth_yoy,
                profit_growth_yoy, market_cap_cr
            ) VALUES (
                :company_id, :as_of_date, :roce, :roe, :pe_ratio, :pb_ratio, :debt_to_equity,
                :current_ratio, :operating_margin, :net_margin, :sales_growth_yoy,
                :profit_growth_yoy, :market_cap_cr
            )
            ON DUPLICATE KEY UPDATE
                roce=VALUES(roce), roe=VALUES(roe), pe_ratio=VALUES(pe_ratio), pb_ratio=VALUES(pb_ratio),
                debt_to_equity=VALUES(debt_to_equity), current_ratio=VALUES(current_ratio),
                operating_margin=VALUES(operating_margin), net_margin=VALUES(net_margin),
                sales_growth_yoy=VALUES(sales_growth_yoy), profit_growth_yoy=VALUES(profit_growth_yoy),
                market_cap_cr=VALUES(market_cap_cr)
        """)
        db.execute(upsert_sql, {
            "company_id": company_id, "as_of_date": period_end, "roce": roce, "roe": roe,
            "pe_ratio": pe_ratio, "pb_ratio": pb_ratio, "debt_to_equity": debt_to_equity,
            "current_ratio": current_ratio, "operating_margin": operating_margin,
            "net_margin": net_margin, "sales_growth_yoy": sales_growth,
            "profit_growth_yoy": profit_growth, "market_cap_cr": market_cap_cr,
        })
    db.commit()


if __name__ == "__main__":
    db = SessionLocal()
    try:
        companies = db.execute(text("SELECT company_id, symbol FROM companies WHERE is_active = 1")).fetchall()
        print(f"Fetching fundamentals for {len(companies)} companies...")
        for idx, (company_id, symbol) in enumerate(companies, start=1):
            print(f"[{idx}/{len(companies)}] {symbol} ...", end=" ")
            try:
                records = fetch_company_fundamentals(symbol)
                if not records:
                    print("no fundamentals found, skipping")
                    continue
                store_financials(db, company_id, records)
                compute_and_store_metrics(db, company_id, symbol)
                print(f"{len(records)} periods stored + metrics computed.")
            except Exception as e:
                db.rollback()
                print(f"ERROR: {e}")
            time.sleep(0.5)
        print("\nDone. Fundamentals ingestion complete.")
    finally:
        db.close()
