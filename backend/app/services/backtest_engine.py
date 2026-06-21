"""
Backtest Engine
================
Implements:
  - User-defined start/end dates
  - Rebalancing frequency: monthly / quarterly / yearly
  - Portfolio size (top N)
  - Position sizing: equal / market_cap / metric-weighted
  - Filtering applied once at the start, re-applied at every rebalance
  - Single or composite (multi-metric averaged rank) ranking
  - Compounding of capital across rebalances
  - No future data leakage: at each rebalance date we only use the
    latest financial metrics whose `as_of_date <= rebalance_date`,
    and prices as of/just before the rebalance date.
"""
from __future__ import annotations

import uuid
from datetime import date
from dateutil.relativedelta import relativedelta
from typing import List, Dict, Optional

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.schemas.schemas import BacktestRequest, FilterRule, RankRule


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

OPERATOR_MAP = {
    "gt": lambda s, v, v2: s > v,
    "gte": lambda s, v, v2: s >= v,
    "lt": lambda s, v, v2: s < v,
    "lte": lambda s, v, v2: s <= v,
    "eq": lambda s, v, v2: s == v,
    "between": lambda s, v, v2: (s >= v) & (s <= v2),
}


def generate_rebalance_dates(start: date, end: date, freq: str) -> List[date]:
    """Generate rebalance dates from start to end at the given frequency."""
    step_map = {
        "monthly": relativedelta(months=1),
        "quarterly": relativedelta(months=3),
        "yearly": relativedelta(years=1),
    }
    step = step_map[freq]
    dates = []
    cur = start
    while cur <= end:
        dates.append(cur)
        cur = cur + step
    if not dates or dates[-1] < end:
        dates.append(end)
    return dates


# ------------------------------------------------------------------
# Engine
# ------------------------------------------------------------------

class BacktestEngine:
    def __init__(self, db: Session, request: BacktestRequest):
        self.db = db
        self.req = request
        self.run_id = str(uuid.uuid4())

        # Caches loaded once from DB
        self.prices_df: Optional[pd.DataFrame] = None
        self.metrics_df: Optional[pd.DataFrame] = None
        self.companies_df: Optional[pd.DataFrame] = None
        self.benchmark_df: Optional[pd.DataFrame] = None

    # ---------------- Data loading ----------------

    def load_data(self):
        """Pull all relevant data once into memory (pandas) for speed."""
        self.companies_df = pd.read_sql(
            text("SELECT company_id, symbol, name, sector FROM companies WHERE is_active = 1"),
            self.db.bind,
        )

        self.prices_df = pd.read_sql(
            text("""
                SELECT company_id, trade_date, open, high, low, close, adj_close, volume, market_cap
                FROM stock_prices
                WHERE trade_date BETWEEN :start AND :end
            """),
            self.db.bind,
            params={"start": self.req.start_date, "end": self.req.end_date},
            parse_dates=["trade_date"],
        )

        self.metrics_df = pd.read_sql(
            text("""
                SELECT m.*, c.symbol, c.name FROM metrics m
                JOIN companies c ON c.company_id = m.company_id
                WHERE m.as_of_date <= :end
            """),
            self.db.bind,
            params={"end": self.req.end_date},
            parse_dates=["as_of_date"],
        )

        if self.req.compare_to_benchmark:
            self.benchmark_df = pd.read_sql(
                text("""
                    SELECT trade_date, close FROM benchmark_prices
                    WHERE benchmark_name = 'NIFTY50' AND trade_date BETWEEN :start AND :end
                    ORDER BY trade_date
                """),
                self.db.bind,
                params={"start": self.req.start_date, "end": self.req.end_date},
                parse_dates=["trade_date"],
            )

        for col in ["open", "high", "low", "close", "adj_close", "volume", "market_cap"]:
            if col in self.prices_df.columns:
                self.prices_df[col] = pd.to_numeric(self.prices_df[col], errors="coerce")

        metric_cols = [c for c in self.metrics_df.columns if c not in ("metric_id", "company_id", "as_of_date", "symbol", "name", "created_at")]
        for col in metric_cols:
            self.metrics_df[col] = pd.to_numeric(self.metrics_df[col], errors="coerce")

    # ---------------- Point-in-time lookups (no leakage) ----------------

    def get_metrics_as_of(self, as_of: pd.Timestamp) -> pd.DataFrame:
        """
        For each company, return the most recent metrics row whose
        as_of_date <= as_of. This is what prevents future data leakage:
        we never use a financial statement that wasn't yet published
        relative to the rebalance date.
        """
        df = self.metrics_df[self.metrics_df["as_of_date"] <= as_of]
        if df.empty:
            return df
        # keep latest known row per company
        df = df.sort_values("as_of_date").groupby("company_id", as_index=False).last()
        return df

    def get_price_on_or_before(self, company_id: int, as_of: pd.Timestamp) -> Optional[float]:
        sub = self.prices_df[
            (self.prices_df["company_id"] == company_id) & (self.prices_df["trade_date"] <= as_of)
        ]
        if sub.empty:
            return None
        return float(sub.sort_values("trade_date").iloc[-1]["adj_close"] or sub.sort_values("trade_date").iloc[-1]["close"])

    def get_price_on_or_after(self, company_id: int, as_of: pd.Timestamp) -> Optional[float]:
        sub = self.prices_df[
            (self.prices_df["company_id"] == company_id) & (self.prices_df["trade_date"] >= as_of)
        ]
        if sub.empty:
            return None
        row = sub.sort_values("trade_date").iloc[0]
        return float(row["adj_close"] or row["close"])

    # ---------------- Filtering ----------------

    def apply_filters(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply the filter rules (intersection / AND logic)."""
        result = df.copy()
        for rule in self.req.filters:
            if rule.field not in result.columns:
                continue
            fn = OPERATOR_MAP[rule.operator]
            mask = fn(result[rule.field], rule.value, rule.value2)
            result = result[mask.fillna(False)]
        return result

    # ---------------- Ranking ----------------

    def apply_ranking(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Rank by single or multiple metrics. For composite ranking,
        each metric is converted to a rank (1 = best) and then
        averaged (weighted) into a single composite_rank score.
        Lower composite_rank = better. We then sort ascending.
        """
        if not self.req.ranking:
            # default: rank by market cap desc if nothing specified
            df = df.copy()
            df["composite_rank"] = df["market_cap_cr"].rank(ascending=False, method="min")
            return df.sort_values("composite_rank")

        df = df.copy()
        rank_components = []
        total_weight = 0.0
        for rule in self.req.ranking:
            if rule.field not in df.columns:
                continue
            ascending = rule.direction == "asc"
            col_rank = df[rule.field].rank(ascending=ascending, method="min", na_option="bottom")
            rank_components.append(col_rank * rule.weight)
            total_weight += rule.weight

        if not rank_components or total_weight == 0:
            df["composite_rank"] = df["market_cap_cr"].rank(ascending=False, method="min")
        else:
            df["composite_rank"] = sum(rank_components) / total_weight

        return df.sort_values("composite_rank")

    # ---------------- Position sizing ----------------

    def compute_weights(self, selected: pd.DataFrame) -> pd.Series:
        method = self.req.weighting_method
        if method == "equal":
            n = len(selected)
            return pd.Series([1.0 / n] * n, index=selected.index)

        if method == "market_cap":
            mc = selected["market_cap_cr"].fillna(0)
            if mc.sum() == 0:
                n = len(selected)
                return pd.Series([1.0 / n] * n, index=selected.index)
            return mc / mc.sum()

        if method == "metric":
            field = self.req.weighting_metric or "market_cap_cr"
            if field not in selected.columns:
                n = len(selected)
                return pd.Series([1.0 / n] * n, index=selected.index)
            vals = selected[field].fillna(0)
            vals = vals.clip(lower=0)  # weighting metric should be non-negative
            if vals.sum() == 0:
                n = len(selected)
                return pd.Series([1.0 / n] * n, index=selected.index)
            return vals / vals.sum()

        n = len(selected)
        return pd.Series([1.0 / n] * n, index=selected.index)

    # ---------------- Main run loop ----------------

    def run(self) -> Dict:
        self.load_data()

        rebalance_dates = generate_rebalance_dates(self.req.start_date, self.req.end_date, self.req.rebalance_freq)
        rebalance_dates = [pd.Timestamp(d) for d in rebalance_dates]

        capital = float(self.req.initial_capital)
        equity_curve = []
        holdings_log = []
        period_returns_for_sharpe = []

        for i in range(len(rebalance_dates) - 1):
            period_start = rebalance_dates[i]
            period_end = rebalance_dates[i + 1]

            metrics_now = self.get_metrics_as_of(period_start)
            if metrics_now.empty:
                equity_curve.append({"date": period_start.date(), "portfolio_value": capital})
                continue

            filtered = self.apply_filters(metrics_now)
            if filtered.empty:
                equity_curve.append({"date": period_start.date(), "portfolio_value": capital})
                continue

            ranked = self.apply_ranking(filtered)
            selected = ranked.head(self.req.portfolio_size).copy()
            if selected.empty:
                equity_curve.append({"date": period_start.date(), "portfolio_value": capital})
                continue

            weights = self.compute_weights(selected)
            selected["weight"] = weights.values

            # Get entry/exit prices (no leakage: entry at/after period_start, exit at/before period_end)
            entry_prices, exit_prices, valid_idx = [], [], []
            for idx, row in selected.iterrows():
                ep = self.get_price_on_or_after(int(row["company_id"]), period_start)
                xp = self.get_price_on_or_before(int(row["company_id"]), period_end)
                if ep is None or xp is None or ep <= 0:
                    continue
                entry_prices.append(ep)
                exit_prices.append(xp)
                valid_idx.append(idx)

            selected = selected.loc[valid_idx].copy()
            if selected.empty:
                equity_curve.append({"date": period_start.date(), "portfolio_value": capital})
                continue

            selected["entry_price"] = entry_prices
            selected["exit_price"] = exit_prices
            # renormalize weights after dropping invalid rows
            selected["weight"] = selected["weight"] / selected["weight"].sum()
            selected["period_return"] = (selected["exit_price"] - selected["entry_price"]) / selected["entry_price"]

            portfolio_period_return = float((selected["weight"] * selected["period_return"]).sum())
            period_returns_for_sharpe.append(portfolio_period_return)

            capital_before = capital
            capital = capital * (1 + portfolio_period_return)

            equity_curve.append({"date": period_start.date(), "portfolio_value": round(capital_before, 2)})

            for _, row in selected.iterrows():
                holdings_log.append({
                    "rebalance_date": period_start.date(),
                    "symbol": row["symbol"],
                    "name": row["name"],
                    "weight": round(float(row["weight"]), 6),
                    "entry_price": round(float(row["entry_price"]), 4),
                    "exit_price": round(float(row["exit_price"]), 4),
                    "period_return": round(float(row["period_return"]), 6),
                    "rank_score": round(float(row["composite_rank"]), 4) if "composite_rank" in row else None,
                })

        # final point on equity curve
        equity_curve.append({"date": rebalance_dates[-1].date(), "portfolio_value": round(capital, 2)})

        # ---------------- Benchmark ----------------
        benchmark_curve = None
        benchmark_cagr = None
        if self.req.compare_to_benchmark and self.benchmark_df is not None and not self.benchmark_df.empty:
            bdf = self.benchmark_df.sort_values("trade_date")
            base_price = float(bdf.iloc[0]["close"])
            bdf = bdf.copy()
            bdf["bench_value"] = self.req.initial_capital * (bdf["close"].astype(float) / base_price)
            benchmark_curve = bdf[["trade_date", "bench_value"]]
            years = (self.req.end_date - self.req.start_date).days / 365.25
            if years > 0:
                end_val = float(bdf.iloc[-1]["bench_value"])
                benchmark_cagr = (end_val / self.req.initial_capital) ** (1 / years) - 1

        # ---------------- Merge equity curve with benchmark + compute drawdown ----------------
        ec_df = pd.DataFrame(equity_curve)
        ec_df["date"] = pd.to_datetime(ec_df["date"])
        ec_df = ec_df.drop_duplicates(subset="date").sort_values("date")
        ec_df["running_max"] = ec_df["portfolio_value"].cummax()
        ec_df["drawdown"] = (ec_df["portfolio_value"] - ec_df["running_max"]) / ec_df["running_max"]

        if benchmark_curve is not None:
            merged = pd.merge_asof(
                ec_df.sort_values("date"),
                benchmark_curve.rename(columns={"trade_date": "date"}).sort_values("date"),
                on="date",
                direction="backward",
            )
            merged["bench_value"] = merged["bench_value"].fillna(method="bfill")
        else:
            merged = ec_df
            merged["bench_value"] = None

        equity_curve_out = [
            {
                "date": r["date"].date(),
                "portfolio_value": float(r["portfolio_value"]),
                "benchmark_value": float(r["bench_value"]) if pd.notna(r["bench_value"]) else None,
                "drawdown": round(float(r["drawdown"]), 6),
            }
            for _, r in merged.iterrows()
        ]

        # ---------------- Performance metrics ----------------
        final_value = float(ec_df["portfolio_value"].iloc[-1])
        total_return_pct = (final_value / self.req.initial_capital - 1) * 100
        years = max((self.req.end_date - self.req.start_date).days / 365.25, 1e-6)
        cagr = (final_value / self.req.initial_capital) ** (1 / years) - 1

        rets = np.array(period_returns_for_sharpe)
        periods_per_year = {"monthly": 12, "quarterly": 4, "yearly": 1}[self.req.rebalance_freq]
        if len(rets) > 1 and rets.std() != 0:
            sharpe = (rets.mean() / rets.std()) * np.sqrt(periods_per_year)
        else:
            sharpe = 0.0
        volatility = float(rets.std() * np.sqrt(periods_per_year)) if len(rets) > 1 else 0.0
        max_dd = float(ec_df["drawdown"].min())
        win_rate = float((rets > 0).sum() / len(rets)) if len(rets) > 0 else 0.0

        metrics_out = {
            "final_value": round(final_value, 2),
            "total_return_pct": round(total_return_pct, 2),
            "cagr": round(float(cagr) * 100, 2),
            "sharpe_ratio": round(float(sharpe), 2),
            "max_drawdown": round(max_dd * 100, 2),
            "volatility": round(volatility * 100, 2),
            "win_rate": round(win_rate * 100, 2),
            "benchmark_cagr": round(float(benchmark_cagr) * 100, 2) if benchmark_cagr is not None else None,
            "benchmark_total_return_pct": (
                round((float(benchmark_curve["bench_value"].iloc[-1]) / self.req.initial_capital - 1) * 100, 2)
                if benchmark_curve is not None else None
            ),
        }

        # ---------------- Top winners / losers ----------------
        hl_df = pd.DataFrame(holdings_log)
        top_winners, top_losers = [], []
        if not hl_df.empty:
            sorted_df = hl_df.sort_values("period_return", ascending=False)
            top_winners = sorted_df.head(10)[["symbol", "name", "period_return", "rebalance_date"]].rename(
                columns={"period_return": "return_pct"}
            )
            top_winners["return_pct"] = top_winners["return_pct"] * 100
            top_winners = top_winners.to_dict("records")

            top_losers = sorted_df.tail(10).sort_values("period_return")[["symbol", "name", "period_return", "rebalance_date"]].rename(
                columns={"period_return": "return_pct"}
            )
            top_losers["return_pct"] = top_losers["return_pct"] * 100
            top_losers = top_losers.to_dict("records")

        return {
            "run_id": self.run_id,
            "run_name": self.req.run_name or "Untitled Strategy",
            "metrics": metrics_out,
            "equity_curve": equity_curve_out,
            "holdings_log": holdings_log,
            "top_winners": top_winners,
            "top_losers": top_losers,
        }
