# Architecture & Module Documentation

## 1. High-level flow

```
Yahoo Finance (yfinance)
        │
        ▼
 ingestion scripts (backend/app/scripts/)
        │
        ▼
   MySQL database  ◄───────────────┐
        │                          │
        ▼                          │
  BacktestEngine (pandas, in-memory)
        │
        ▼
  FastAPI routes (/api/backtest/run)
        │
        ▼
  React frontend (StrategyForm → results)
```

The database is the single source of truth for prices and fundamentals.
The backtest engine loads what it needs into pandas DataFrames once per run
(for speed), executes the simulation entirely in memory, then persists the
run summary + equity curve + holdings log back to MySQL for history.

---

## 2. Database schema (`database/schema.sql`)

| Table | Purpose |
|---|---|
| `companies` | Master list of tickers (symbol, name, sector, exchange) |
| `stock_prices` | Daily OHLCV per company, indexed on `(company_id, trade_date)` |
| `financials` | Raw P&L / Balance Sheet / Cash Flow line items per reporting period |
| `metrics` | Derived ratios (ROCE, ROE, P/E, P/B, margins, growth, market cap) per `as_of_date` — this is what filtering and ranking operate on |
| `backtest_runs` | One row per backtest execution: config snapshot (as JSON) + summary metrics |
| `backtest_equity_curve` | Time series of portfolio value / benchmark value / drawdown per run |
| `backtest_holdings` | Every holding at every rebalance: weight, entry/exit price, return, rank score |
| `benchmark_prices` | Nifty 50 daily close, used for the benchmark overlay |

Design choices:
- `financials` stores **raw** statement data; `metrics` stores **derived**
  ratios. Separating these means re-computing ratios (e.g. fixing a formula)
  doesn't require re-fetching raw data.
- `metrics.as_of_date` matches `financials.period_end` — this is the anchor
  used for point-in-time lookups during backtesting (see below).
- Foreign keys cascade on delete so removing a company cleans up its prices/
  financials/metrics automatically.
- Indexes on `trade_date`, `as_of_date`, `roce`, `market_cap_cr` support the
  filter/rank queries the backtest engine runs repeatedly.

---

## 3. Backend modules (`backend/app/`)

### `core/config.py`
Loads `.env` into a `Settings` object (DB credentials, frontend origin for CORS).

### `core/database.py`
SQLAlchemy engine + session factory. `get_db()` is the FastAPI dependency
used by every route that touches the database.

### `models/models.py`
SQLAlchemy ORM models mirroring `schema.sql` exactly — used for inserts via
the ORM (e.g. saving a completed backtest run).

### `schemas/schemas.py`
Pydantic models defining the API contract:
- `BacktestRequest` — what the frontend sends (dates, rebalance frequency,
  portfolio size, weighting method, filters, ranking rules)
- `FilterRule` / `RankRule` — the building blocks of the filter and ranking
  config, each just `{field, operator, value}` / `{field, direction, weight}`
- `BacktestResponse` — what comes back: metrics, equity curve, holdings log,
  top winners/losers

### `services/backtest_engine.py` — the core logic
This is the heart of the assignment. Key pieces:

- **`generate_rebalance_dates()`** — builds the list of rebalance dates
  between start/end at the chosen frequency (monthly/quarterly/yearly).

- **`BacktestEngine.load_data()`** — pulls companies, prices (date-bounded),
  and metrics (`as_of_date <= end_date`) into pandas DataFrames once, instead
  of querying MySQL inside the simulation loop (this is what makes a
  multi-year, multi-rebalance backtest fast).

- **`get_metrics_as_of(as_of)`** — **this is the no-future-leakage
  guarantee.** For a given rebalance date, it filters `metrics` to rows
  where `as_of_date <= as_of`, then keeps only the latest known row per
  company. A backtest run on, say, June 2021 will never see a financial
  statement published in 2022.

- **`apply_filters()`** — applies every `FilterRule` as an AND condition
  (market cap range, ROCE > X, PAT > 0, etc.) against the point-in-time
  metrics snapshot.

- **`apply_ranking()`** — supports both single-metric ranking and
  **composite ranking**: each metric is converted to a per-stock rank
  (1 = best), then ranks are averaged (optionally weighted) into one
  `composite_rank` score. Lower composite rank = better, and the universe
  is sorted ascending by it before taking the top N.

- **`compute_weights()`** — implements the three position-sizing modes:
  - `equal` — `1/N` per holding
  - `market_cap` — proportional to each holding's market cap
  - `metric` — proportional to a chosen metric (e.g. ROCE-weighted)

- **`run()`** — the main loop: for each rebalance window, look up
  point-in-time metrics → filter → rank → select top N → size positions →
  look up entry/exit prices (entry on/after rebalance date, exit on/before
  the next rebalance date — again, no leakage) → compute the period return
  → compound capital forward. At the end it computes CAGR, Sharpe ratio,
  max drawdown, volatility, win rate, and (if enabled) compares against the
  Nifty 50 benchmark loaded from `benchmark_prices`.

### `services/persistence.py`
Saves a completed run (config + metrics + equity curve + holdings) into
`backtest_runs`, `backtest_equity_curve`, and `backtest_holdings` so it shows
up in **Recent Runs** on the frontend.

### `api/backtest_routes.py`
- `POST /api/backtest/run` — runs `BacktestEngine`, persists the result,
  returns the full response to the frontend
- `GET /api/backtest/history` — lists past runs (for the sidebar)
- `GET /api/backtest/{run_id}/export/csv` / `/export/excel` — streams the
  holdings log (and, for Excel, equity curve + metrics + top movers too) as
  a downloadable file

### `api/meta_routes.py`
- `GET /api/meta/filter-fields` — the list of metric fields the frontend's
  filter/ranking builders can offer (keeps the UI in sync with what the
  engine actually supports)
- `GET /api/meta/companies` — company list (sector, name) for reference
- `GET /api/meta/stats` — row counts per table, used as a quick "is my data
  loaded?" sanity check

### `scripts/` — data ingestion
- `universe.py` — static list of ~110 NSE-listed companies (symbol, name,
  sector) used to seed the `companies` table
- `fetch_prices.py` — seeds companies, then pulls daily OHLCV from Yahoo
  Finance (`yfinance.download`) since 2015, plus Nifty 50 index data for
  the benchmark table. Idempotent: uses `INSERT ... ON DUPLICATE KEY UPDATE`
  so re-running is safe.
- `fetch_fundamentals.py` — pulls annual P&L / Balance Sheet / Cash Flow via
  `yfinance.Ticker().financials/balance_sheet/cashflow`, stores raw figures
  in `financials`, then computes ROCE/ROE/P-E/P-B/margins/growth into
  `metrics`, using the closest price on/before each fiscal year-end.
- `screener_scraper.py` — optional/bonus: a working BeautifulSoup-based
  scraper stub for Screener.in, for anyone who wants deeper fundamental
  history than `yfinance` provides.
- `run_all_ingestion.py` — runs `fetch_prices` then `fetch_fundamentals` in
  sequence.

---

## 4. Frontend modules (`frontend/src/`)

### `lib/api.js`
Thin axios wrapper around the backend: `runBacktest()`, `getHistory()`,
`getFilterFields()`, `exportCsvUrl()` / `exportExcelUrl()`.

### `lib/format.js`
Shared formatting helpers — INR currency, percentages, dates — so every
component displays numbers consistently.

### `components/StrategyForm.jsx`
The main configuration form: date range, rebalance frequency, portfolio
size, position sizing method, and embeds `FilterBuilder` + `RankingBuilder`.

### `components/FilterBuilder.jsx`
Lets the user add/remove filter rules (field, operator, value), pulling the
list of available fields from `/api/meta/filter-fields` so it always matches
what the backend supports.

### `components/RankingBuilder.jsx`
Same pattern for ranking rules (field, direction, weight) — supports adding
multiple metrics for composite ranking, with a weight per metric.

### `components/MetricsPanel.jsx`
The headline performance numbers (CAGR, Sharpe, Max Drawdown, etc.) as a
compact grid.

### `components/EquityCurveChart.jsx` / `DrawdownChart.jsx`
Recharts-based visualizations of portfolio value over time (with optional
Nifty 50 overlay) and drawdown.

### `components/TopMovers.jsx`
Two side-by-side lists: best and worst individual holding returns across
the whole backtest.

### `components/HoldingsTable.jsx`
The full portfolio log — every holding at every rebalance, filterable by
rebalance date, with CSV/Excel export buttons.

### `components/RunHistory.jsx`
Sidebar list of past runs pulled from `/api/backtest/history`.

### `App.jsx`
Wires everything together: left column is the strategy form + run history,
right column is the results (metrics, charts, tables) once a backtest
completes.

---

## 5. Design decisions worth calling out

- **In-memory pandas for the simulation, MySQL for storage.** Querying MySQL
  row-by-row inside the rebalance loop would be slow for a multi-year daily
  backtest. Instead, the engine loads the relevant slice once and does all
  filtering/ranking/weighting in pandas.
- **Point-in-time joins, not "current" data.** This is the most important
  correctness property of a fundamentals backtester — using today's ROCE to
  decide what you would have bought five years ago is a classic and serious
  bug. The `as_of_date <= rebalance_date` pattern in `get_metrics_as_of()`
  is the safeguard against that.
- **Composite ranking via rank-averaging**, not score-averaging. Different
  metrics live on different scales (P/E of 15 vs ROCE of 25%), so averaging
  raw values would let one metric dominate. Converting each to a rank first
  makes multi-metric ranking scale-independent.
