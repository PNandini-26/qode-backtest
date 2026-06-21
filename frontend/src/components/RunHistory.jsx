import { useEffect, useState } from "react";
import { getHistory } from "../lib/api";
import { formatPercent, formatDate } from "../lib/format";

export default function RunHistory({ refreshKey }) {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    getHistory()
      .then(setRuns)
      .catch(() => setRuns([]))
      .finally(() => setLoading(false));
  }, [refreshKey]);

  return (
    <div className="bg-panel border border-rule">
      <h3 className="font-serif text-base text-ink px-5 pt-4 pb-3 border-b border-rule">
        Recent Runs
      </h3>
      <div className="max-h-[460px] overflow-y-auto">
        {loading && <p className="px-5 py-4 text-sm text-ledger/50">Loading…</p>}
        {!loading && runs.length === 0 && (
          <p className="px-5 py-4 text-sm text-ledger/50 italic">
            No saved runs yet. Run a backtest to see it here.
          </p>
        )}
        {runs.map((r) => (
          <div key={r.run_id} className="px-5 py-3 border-b border-rule last:border-0">
            <div className="font-medium text-sm text-ink truncate">{r.run_name || "Untitled"}</div>
            <div className="text-xs text-ledger/50 font-mono mb-1.5">
              {formatDate(r.start_date)} – {formatDate(r.end_date)}
            </div>
            <div className="flex gap-4 text-xs font-mono">
              <span className={r.cagr >= 0 ? "text-positive" : "text-negative"}>
                CAGR {formatPercent(r.cagr)}
              </span>
              <span className="text-ledger/60">Sharpe {r.sharpe_ratio?.toFixed(2) ?? "—"}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
