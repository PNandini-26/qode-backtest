import { formatPercent, formatDate } from "../lib/format";

function MoversList({ title, items, positive }) {
  return (
    <div className="bg-panel border border-rule">
      <h3 className="font-serif text-base text-ink px-5 pt-4 pb-3 border-b border-rule">
        {title}
      </h3>
      <table className="w-full text-sm">
        <tbody>
          {items.length === 0 && (
            <tr>
              <td className="px-5 py-4 text-ledger/50 italic text-sm">No data for this run.</td>
            </tr>
          )}
          {items.map((m, i) => (
            <tr key={`${m.symbol}-${m.rebalance_date}-${i}`} className="border-b border-rule last:border-0">
              <td className="px-5 py-2.5">
                <div className="font-medium text-ink">{m.name}</div>
                <div className="text-xs text-ledger/50 font-mono">{m.symbol}</div>
              </td>
              <td className="px-3 py-2.5 text-xs text-ledger/60 font-mono whitespace-nowrap">
                {formatDate(m.rebalance_date)}
              </td>
              <td
                className={`px-5 py-2.5 text-right font-mono font-semibold tabular ${
                  positive ? "text-positive" : "text-negative"
                }`}
              >
                {formatPercent(m.return_pct)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function TopMovers({ winners, losers }) {
  return (
    <div className="grid md:grid-cols-2 gap-4">
      <MoversList title="Top Winners" items={winners} positive />
      <MoversList title="Top Losers" items={losers} positive={false} />
    </div>
  );
}
