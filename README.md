# Qode Backtesting Desk

End-to-end backtesting platform for fundamental, equity-based strategies on Indian
listed stocks. Configure filters + ranking + position sizing in the UI, run a
backtest, and see the equity curve, drawdown, performance metrics, portfolio
logs, and top winners/losers — with CSV/Excel export and a Nifty 50 benchmark
comparison.

```
Backend  : Python + FastAPI + SQLAlchemy
Database : MySQL
Frontend : React (Vite) + Tailwind CSS
Data     : Yahoo Finance (yfinance) — prices + fundamentals
```

---

## 1. Project structure

```
qode-backtest/
├── backend/                  FastAPI app + backtest engine + data ingestion scripts
│   ├── app/
│   │   ├── core/             config.py, database.py (DB connection)
│   │   ├── models/           SQLAlchemy ORM models
│   │   ├── schemas/          Pydantic request/response schemas
│   │   ├── services/         backtest_engine.py (the core logic), persistence.py
│   │   ├── api/               FastAPI routes
│   │   ├── scripts/            data ingestion: fetch_prices.py, fetch_fundamentals.py
│   │   └── main.py             FastAPI entrypoint
│   ├── requirements.txt
│   └── .env.example
├── database/
│   └── schema.sql              MySQL schema — run this first
├── frontend/                   React + Vite + Tailwind app
│   ├── src/
│   │   ├── components/         StrategyForm, charts, tables, etc.
│   │   ├── lib/                 api.js (backend client), format.js
│   │   └── App.jsx
│   └── .env.example
└── docs/
    └── ARCHITECTURE.md          module-by-module documentation
```

---

## 2. Installation — what you need first

Install these before anything else:

1. **Python 3.10+** — check with `python3 --version`
2. **Node.js 18+** and npm — check with `node --version`
3. **MySQL 8+** (or MariaDB) running locally — check with `mysql --version`

If you don't have MySQL installed:
- **Windows**: install MySQL Community Server from the official MySQL installer
- **Mac**: `brew install mysql && brew services start mysql`
- **Linux**: `sudo apt install mysql-server && sudo systemctl start mysql`

---

## 3. Step-by-step setup

### Step 1 — Clone and open the project

```bash
git clone <your-repo-url>
cd qode-backtest
```

### Step 2 — Create the database

Log in to MySQL and run the schema file:

```bash
mysql -u root -p < database/schema.sql
```

This creates a database called `qode_backtest` with all required tables
(companies, stock_prices, financials, metrics, backtest_runs, etc.) already
indexed and normalized.

### Step 3 — Backend setup

```bash
cd backend
python3 -m venv venv

# activate the virtual environment
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows

pip install -r requirements.txt
```

Now create your `.env` file:

```bash
cp .env.example .env
```

Open `.env` and fill in your real MySQL credentials:

```
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=qode_backtest
FRONTEND_ORIGIN=http://localhost:3000
```

### Step 4 — Fetch the data (companies, prices, fundamentals)

This populates your MySQL database from Yahoo Finance. It takes a while
(roughly 10–20 minutes for ~110 companies depending on your connection),
since it pulls multi-year daily price history + fundamentals per company.

Still inside `backend/` with the virtual environment active:

```bash
python -m app.scripts.run_all_ingestion
```

This runs, in order:
1. `fetch_prices.py` — seeds the `companies` table (~110 NSE stocks), then
   pulls daily OHLCV price history since 2015 + Nifty 50 benchmark data
2. `fetch_fundamentals.py` — pulls P&L / Balance Sheet / Cash Flow data per
   company and computes ratios (ROCE, ROE, P/E, P/B, margins, growth, etc.)
   into the `metrics` table

You can also run these individually:
```bash
python -m app.scripts.fetch_prices
python -m app.scripts.fetch_fundamentals
```

Sanity check — confirm data landed in MySQL:
```bash
mysql -u root -p qode_backtest -e "SELECT COUNT(*) FROM companies; SELECT COUNT(*) FROM stock_prices; SELECT COUNT(*) FROM metrics;"
```

### Step 5 — Start the backend API

Still inside `backend/`:

```bash
uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://localhost:8000`. Interactive API docs (Swagger)
are auto-generated at `http://localhost:8000/docs` — useful to test endpoints
directly without the frontend.

### Step 6 — Frontend setup

Open a **new terminal window** (keep the backend running in the first one):

```bash
cd frontend
npm install
cp .env.example .env
```

The default `.env` already points to `http://localhost:8000` — only change
it if your backend runs elsewhere.

```bash
npm run dev
```

Open `http://localhost:3000` (or whatever port Vite prints) in your browser.

---

## 4. Using the app

1. On the left panel, configure your strategy:
   - Date range, rebalance frequency, portfolio size
   - Position sizing: equal-weighted, market cap-weighted, or metric-weighted
   - Filters (e.g. Market Cap between ₹1000–10000 Cr, ROCE > 15%, PAT > 0)
   - Ranking (single metric, or multiple metrics combined into a composite rank)
2. Click **Run backtest**.
3. On the right, you'll see:
   - Performance metrics (CAGR, Sharpe, Max Drawdown, Volatility, Win Rate)
   - Equity curve (with Nifty 50 overlay if enabled)
   - Drawdown chart
   - Top winners / losers
   - Full portfolio log (every holding at every rebalance, with weights and
     returns) — exportable as CSV or Excel
4. Past runs are saved automatically and listed under **Recent Runs**.

---

## 5. Notes, assumptions, and known limitations

- **Data depth**: `yfinance` typically returns ~4 years of annual fundamentals
  for NSE tickers. This is enough to demonstrate the full pipeline (filtering,
  ranking, point-in-time lookups, rebalancing) but limits how far back a
  fundamentals-driven backtest can usefully go. For longer history, see
  `backend/app/scripts/screener_scraper.py` — a working stub for extending
  ingestion to Screener.in.
- **No future data leakage**: at every rebalance date, the engine only looks
  up the most recent financial metrics whose `as_of_date <= rebalance_date`.
  It never uses a financial statement that wouldn't have been published yet
  relative to that rebalance.
- **Market cap**: computed from price × implied shares outstanding (derived
  from net profit / EPS) since most free APIs don't expose a clean historical
  shares-outstanding series. This is a reasonable approximation but will
  drift slightly from official market cap figures.
- **Universe**: ~110 NSE-listed companies across sectors (see
  `backend/app/scripts/universe.py` — easy to extend, just add `(symbol, name,
  sector)` tuples).
- **Currency**: all monetary figures are in INR; market cap filters are
  expressed in ₹ Crores to match how Indian investors typically describe
  filters (e.g. "₹1000 Cr to ₹10000 Cr").

## 6. Optional / bonus features implemented

- ✅ REST API via FastAPI (`/api/backtest/run`, `/api/backtest/history`, etc.)
- ✅ Benchmark comparison against Nifty 50
- ✅ CSV and Excel export of full portfolio logs
- ✅ Run history (every backtest is saved to MySQL and browsable)

Not implemented (left as future work): strategy-vs-strategy comparison view,
pre-built strategy templates with one-click results.

---

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `Access denied for user 'root'@'localhost'` | Check `DB_PASSWORD` in `backend/.env` matches your MySQL root password |
| `yfinance` returns empty data for a symbol | Some NSE tickers occasionally fail on Yahoo's side — re-run the ingestion script, it's safe to re-run (upserts on duplicate keys) |
| Frontend shows "Network Error" | Make sure the backend (`uvicorn`) is running on port 8000 and `FRONTEND_ORIGIN` in backend `.env` matches your frontend's actual URL |
| CORS error in browser console | Confirm `frontend/.env`'s `VITE_API_BASE_URL` matches where your backend is actually running |
