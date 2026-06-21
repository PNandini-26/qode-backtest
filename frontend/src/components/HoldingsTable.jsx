import { useState, useMemo } from "react";
import { formatPercent, formatDate, formatNumber } from "../lib/format";
import { exportCsvUrl, exportExcelUrl } from "../lib/api";

export default function HoldingsTable({ holdings, runId }) {
  const [rebalanceFilter, setRebalanceFilter] = useState("all");

  const rebalanceDates = useMemo(() => {
    const set = new Set(holdings.map((h) => h.rebalance_date));
    return Array.from(set).sort();
  }, [holdings]);

  const filtered = useMemo(() => {
    if (rebalanceFilter === "all") return holdings;
    return holdings.filter((h) => h.rebalance_date === rebalanceFilter);
  }, [holdings, rebalanceFilter]);

  return (
    <div className="bg-panel border border-rule">
      <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 border-b border-rule">
        <h3 className="font-serif text-base text-ink">Portfolio Log</h3>
        <div className="flex items-center gap-3">
          <select
            value={rebalanceFilter}
            onChange={(e) => setRebalanceFilter(e.target.value)}
            className="bg-paper border border-rule px-2 py-1.5 text-xs font-mono focus:outline-none focus:border-gold"
          >
            <option value="all">All rebalance dates</option>
            {rebalanceDates.map((d) => (
              <option key={d} value={d}>
                {formatDate(d)}
              </option>
            ))}
          </select>
          <a
            href={exportCsvUrl(runId)}
            className="text-xs font-semibold text-gold hover:text-gold-light border border-gold/40 hover:border-gold px-3 py-1.5 transition-colors"
          >
            Export CSV
          </a>
          <a
            href={exportExcelUrl(runId)}
            className="text-xs font-semibold text-gold hover:text-gold-light border border-gold/40 hover:border-gold px-3 py-1.5 transition-colors"
          >
            Export Excel
          </a>
        </div>
      </div>

      <div className="overflow-x-auto max-h-[420px] overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-paper">
            <tr className="text-left text-[11px] uppercase tracking-wider text-ledger/50 font-semibold border-b border-rule">
              <th className="px-5 py-2.5">Rebalance</th>
              <th className="px-3 py-2.5">Stock</th>
              <th className="px-3 py-2.5 text-right">Weight</th>
              <th className="px-3 py-2.5 text-right">Entry</th>
              <th className="px-3 py-2.5 text-right">Exit</th>
              <th className="px-5 py-2.5 text-right">Return</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((h, i) => (
              <tr key={i} className="border-b border-rule last:border-0 hover:bg-paper/60">
                <td className="px-5 py-2 text-xs font-mono text-ledger/70 whitespace-nowrap">
                  {formatDate(h.rebalance_date)}
                </td>
                <td className="px-3 py-2">
                  <div className="font-medium text-ink text-sm">{h.name}</div>
                  <div className="text-xs text-ledger/50 font-mono">{h.symbol}</div>
                </td>
                <td className="px-3 py-2 text-right font-mono tabular">
                  {formatNumber(h.weight * 100, 1)}%
                </td>
                <td className="px-3 py-2 text-right font-mono tabular text-ledger/70">
                  ₹{formatNumber(h.entry_price)}
                </td>
                <td className="px-3 py-2 text-right font-mono tabular text-ledger/70">
                  ₹{formatNumber(h.exit_price)}
                </td>
                <td
                  className={`px-5 py-2 text-right font-mono font-semibold tabular ${
                    h.period_return >= 0 ? "text-positive" : "text-negative"
                  }`}
                >
                  {formatPercent(h.period_return * 100)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
