-- ============================================================
-- Qode Backtesting Platform - MySQL Schema
-- ============================================================
-- Run this once to create the database and all tables.
-- Usage:
--   mysql -u root -p < schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS qode_backtest
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE qode_backtest;

-- ------------------------------------------------------------
-- 1. COMPANIES (master table)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS companies (
    company_id      INT AUTO_INCREMENT PRIMARY KEY,
    symbol          VARCHAR(32)  NOT NULL UNIQUE,      -- e.g. RELIANCE.NS
    name            VARCHAR(255) NOT NULL,
    sector          VARCHAR(128),
    industry        VARCHAR(128),
    exchange        VARCHAR(16) DEFAULT 'NSE',
    isin            VARCHAR(32),
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_symbol (symbol),
    INDEX idx_sector (sector)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 2. STOCK PRICES (daily OHLCV)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS stock_prices (
    price_id        BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id      INT NOT NULL,
    trade_date      DATE NOT NULL,
    open            DECIMAL(18,4),
    high            DECIMAL(18,4),
    low             DECIMAL(18,4),
    close           DECIMAL(18,4),
    adj_close       DECIMAL(18,4),
    volume          BIGINT,
    market_cap      DECIMAL(20,2),                      -- close * shares_outstanding (Cr)
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_price_company FOREIGN KEY (company_id)
        REFERENCES companies(company_id) ON DELETE CASCADE,
    UNIQUE KEY uq_company_date (company_id, trade_date),
    INDEX idx_trade_date (trade_date),
    INDEX idx_company_date (company_id, trade_date)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 3. FINANCIALS (quarterly / annual P&L, Balance Sheet, Cash Flow)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS financials (
    financial_id        BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id           INT NOT NULL,
    period_end           DATE NOT NULL,                 -- quarter/year end date
    period_type           ENUM('quarterly','annual') NOT NULL DEFAULT 'annual',

    -- P&L
    revenue               DECIMAL(20,2),
    operating_profit       DECIMAL(20,2),
    net_profit            DECIMAL(20,2),                -- PAT
    eps                   DECIMAL(12,4),

    -- Balance sheet
    total_assets          DECIMAL(20,2),
    total_equity           DECIMAL(20,2),
    total_debt             DECIMAL(20,2),
    current_assets          DECIMAL(20,2),
    current_liabilities     DECIMAL(20,2),

    -- Cash flow
    operating_cash_flow    DECIMAL(20,2),
    investing_cash_flow    DECIMAL(20,2),
    financing_cash_flow    DECIMAL(20,2),
    free_cash_flow         DECIMAL(20,2),

    shares_outstanding      BIGINT,

    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_fin_company FOREIGN KEY (company_id)
        REFERENCES companies(company_id) ON DELETE CASCADE,
    UNIQUE KEY uq_company_period (company_id, period_end, period_type),
    INDEX idx_period_end (period_end)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 4. RATIOS / METRICS (derived, point-in-time, used for filter+rank)
--    One row per company per "as of" date (we use period_end of the
--    financial statement, so backtests can look up "latest known
--    metric as of rebalance date" without future leakage).
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS metrics (
    metric_id        BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id        INT NOT NULL,
    as_of_date         DATE NOT NULL,                   -- = financials.period_end
    roce               DECIMAL(10,4),
    roe                DECIMAL(10,4),
    pe_ratio            DECIMAL(10,4),
    pb_ratio            DECIMAL(10,4),
    debt_to_equity       DECIMAL(10,4),
    current_ratio         DECIMAL(10,4),
    operating_margin       DECIMAL(10,4),
    net_margin            DECIMAL(10,4),
    sales_growth_yoy        DECIMAL(10,4),
    profit_growth_yoy       DECIMAL(10,4),
    dividend_yield          DECIMAL(10,4),
    market_cap_cr            DECIMAL(20,2),               -- market cap in INR Crores
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_metric_company FOREIGN KEY (company_id)
        REFERENCES companies(company_id) ON DELETE CASCADE,
    UNIQUE KEY uq_company_asof (company_id, as_of_date),
    INDEX idx_as_of_date (as_of_date),
    INDEX idx_roce (roce),
    INDEX idx_market_cap (market_cap_cr)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 5. BACKTEST RUNS (saved configs + summary results)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS backtest_runs (
    run_id             VARCHAR(36) PRIMARY KEY,          -- UUID
    run_name            VARCHAR(255),
    start_date          DATE NOT NULL,
    end_date            DATE NOT NULL,
    rebalance_freq        ENUM('monthly','quarterly','yearly') NOT NULL,
    portfolio_size         INT NOT NULL,
    weighting_method        ENUM('equal','market_cap','metric') NOT NULL,
    weighting_metric        VARCHAR(64),                  -- if weighting_method = metric
    initial_capital        DECIMAL(20,2) NOT NULL,
    filters_json            JSON,                          -- filter config snapshot
    ranking_json             JSON,                          -- ranking config snapshot
    final_value             DECIMAL(20,2),
    cagr                    DECIMAL(10,4),
    sharpe_ratio             DECIMAL(10,4),
    max_drawdown              DECIMAL(10,4),
    volatility                DECIMAL(10,4),
    win_rate                   DECIMAL(10,4),
    benchmark_cagr              DECIMAL(10,4),
    status                       ENUM('running','completed','failed') DEFAULT 'running',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_created (created_at)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 6. BACKTEST EQUITY CURVE (daily/periodic portfolio value)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS backtest_equity_curve (
    id                BIGINT AUTO_INCREMENT PRIMARY KEY,
    run_id            VARCHAR(36) NOT NULL,
    date_point         DATE NOT NULL,
    portfolio_value      DECIMAL(20,2) NOT NULL,
    benchmark_value       DECIMAL(20,2),
    drawdown               DECIMAL(10,4),
    CONSTRAINT fk_curve_run FOREIGN KEY (run_id)
        REFERENCES backtest_runs(run_id) ON DELETE CASCADE,
    INDEX idx_run_date (run_id, date_point)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 7. BACKTEST PORTFOLIO LOGS (holdings at each rebalance)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS backtest_holdings (
    id                BIGINT AUTO_INCREMENT PRIMARY KEY,
    run_id            VARCHAR(36) NOT NULL,
    rebalance_date      DATE NOT NULL,
    company_id           INT NOT NULL,
    weight                  DECIMAL(10,6) NOT NULL,        -- 0..1
    entry_price             DECIMAL(18,4),
    exit_price                DECIMAL(18,4),
    period_return             DECIMAL(10,4),                -- return for that holding period
    rank_score                  DECIMAL(10,4),
    CONSTRAINT fk_hold_run FOREIGN KEY (run_id)
        REFERENCES backtest_runs(run_id) ON DELETE CASCADE,
    CONSTRAINT fk_hold_company FOREIGN KEY (company_id)
        REFERENCES companies(company_id),
    INDEX idx_run_rebal (run_id, rebalance_date)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 8. BENCHMARK PRICES (Nifty 50, for comparison)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS benchmark_prices (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    benchmark_name    VARCHAR(64) NOT NULL DEFAULT 'NIFTY50',
    trade_date          DATE NOT NULL,
    close                DECIMAL(18,4) NOT NULL,
    UNIQUE KEY uq_bench_date (benchmark_name, trade_date)
) ENGINE=InnoDB;
