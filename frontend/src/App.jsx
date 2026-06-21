import { useState } from "react";
import Header from "./components/Header";
import StrategyForm from "./components/StrategyForm";
import MetricsPanel from "./components/MetricsPanel";
import EquityCurveChart from "./components/EquityCurveChart";
import DrawdownChart from "./components/DrawdownChart";
import TopMovers from "./components/TopMovers";
import HoldingsTable from "./components/HoldingsTable";
import RunHistory from "./components/RunHistory";
import { runBacktest } from "./lib/api";

function App() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [historyRefreshKey, setHistoryRefreshKey] = useState(0);

  const handleRun = async (formPayload) => {
    setLoading(true);
    setError(null);
    try {
      const data = await runBacktest(formPayload);
      setResult(data);
      setHistoryRefreshKey((k) => k + 1);
    } catch (err) {
      console.error(err);
      const detail = err?.response?.data?.detail || err.message || "Something went wrong.";
      setError(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-paper text-ink">
      <Header />

      <main className="max-w-7xl mx-auto px-6 py-8 grid grid-cols-1 lg:grid-cols-[460px_1fr] gap-8">
        {/* Left column: configuration */}
        <aside className="space-y-6">
          <div className="bg-panel border border-rule p-6">
            <h2 className="font-serif text-xl text-ink mb-1">Configure Strategy</h2>
            <p className="text-xs text-ledger/55 mb-6">
              Define filters, ranking, and rebalancing rules, then run the backtest.
            </p>
            <StrategyForm onRun={handleRun} loading={loading} />
          </div>

          <RunHistory refreshKey={historyRefreshKey} />
        </aside>

        {/* Right column: results */}
        <section className="space-y-6">
          {error && (
            <div className="bg-negative/5 border border-negative/30 text-negative px-4 py-3 text-sm">
              <span className="font-semibold">Backtest failed: </span>
              {error}
            </div>
          )}

          {!result && !error && (
            <div className="bg-panel border border-rule px-8 py-16 text-center">
              <p className="font-serif text-lg text-ink mb-2">No backtest run yet</p>
              <p className="text-sm text-ledger/55 max-w-sm mx-auto">
                Configure your strategy on the left — set your filters, ranking metrics, and
                position sizing — then click "Run backtest" to see results here.
              </p>
            </div>
          )}

          {loading && (
            <div className="bg-panel border border-rule px-8 py-16 text-center">
              <p className="font-serif text-lg text-ink mb-2">Running backtest…</p>
              <p className="text-sm text-ledger/55">
                Loading prices, applying filters, ranking universe, and compounding returns
                across each rebalance.
              </p>
            </div>
          )}

          {result && !loading && (
            <>
              <div className="flex items-baseline justify-between">
                <h2 className="font-serif text-2xl text-ink">{result.run_name}</h2>
                <span className="text-xs font-mono text-ledger/50">
                  Run ID: {result.run_id.slice(0, 8)}
                </span>
              </div>

              <MetricsPanel metrics={result.metrics} />
              <EquityCurveChart data={result.equity_curve} />
              <DrawdownChart data={result.equity_curve} />
              <TopMovers winners={result.top_winners} losers={result.top_losers} />
              <HoldingsTable holdings={result.holdings_log} runId={result.run_id} />
            </>
          )}
        </section>
      </main>

      <footer className="border-t border-rule py-6 mt-8">
        <div className="max-w-7xl mx-auto px-6 text-xs text-ledger/40 font-mono">
          Qode Backtesting Desk — fundamental equity strategy research platform
        </div>
      </footer>
    </div>
  );
}

export default App;
