import { formatINR, formatPercent, formatNumber } from "../lib/format";

export default function MetricsPanel({ metrics }) {
  const items = [
    { label: "Final Portfolio Value", value: formatINR(metrics.final_value), accent: true },
    { label: "Total Return", value: formatPercent(metrics.total_return_pct) },
    { label: "CAGR", value: formatPercent(metrics.cagr) },
    { label: "Sharpe Ratio", value: formatNumber(metrics.sharpe_ratio) },
    { label: "Max Drawdown", value: formatPercent(metrics.max_drawdown), negative: true },
    { label: "Volatility (annualised)", value: formatPercent(metrics.volatility) },
    { label: "Win Rate", value: formatPercent(metrics.win_rate) },
  ];

  if (metrics.benchmark_cagr !== null && metrics.benchmark_cagr !== undefined) {
    items.push({ label: "Nifty 50 CAGR", value: formatPercent(metrics.benchmark_cagr) });
  }

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-px bg-rule border border-rule">
      {items.map((item) => (
        <div key={item.label} className="bg-panel px-4 py-4">
          <div className="text-[11px] uppercase tracking-widest text-ledger/50 font-semibold mb-1.5">
            {item.label}
          </div>
          <div
            className={`font-mono text-xl tabular ${
              item.accent
                ? "text-gold font-semibold"
                : item.negative
                ? "text-negative font-semibold"
                : "text-ink font-medium"
            }`}
          >
            {item.value}
          </div>
        </div>
      ))}
    </div>
  );
}
