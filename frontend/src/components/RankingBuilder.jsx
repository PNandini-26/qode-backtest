export default function RankingBuilder({ ranking, onChange, fieldOptions }) {
  const addRank = () => {
    onChange([
      ...ranking,
      { field: fieldOptions[0]?.field || "roe", direction: "desc", weight: 1 },
    ]);
  };

  const updateRank = (idx, patch) => {
    onChange(ranking.map((r, i) => (i === idx ? { ...r, ...patch } : r)));
  };

  const removeRank = (idx) => {
    onChange(ranking.filter((_, i) => i !== idx));
  };

  return (
    <div className="space-y-3">
      {ranking.length === 0 && (
        <p className="text-sm text-ledger/60 italic">
          No ranking metric added. Stocks will default to market cap ranking.
        </p>
      )}

      {ranking.map((r, idx) => (
        <div
          key={idx}
          className="flex flex-wrap items-center gap-2 bg-panel border border-rule px-3 py-2.5"
        >
          <span className="text-xs uppercase tracking-wide text-ledger/50 font-mono w-6 shrink-0">
            {String(idx + 1).padStart(2, "0")}
          </span>

          <select
            value={r.field}
            onChange={(e) => updateRank(idx, { field: e.target.value })}
            className="bg-paper border border-rule px-2 py-1.5 text-sm font-medium focus:outline-none focus:border-gold max-w-[160px]"
          >
            {fieldOptions.map((opt) => (
              <option key={opt.field} value={opt.field}>
                {opt.label}
              </option>
            ))}
          </select>

          <select
            value={r.direction}
            onChange={(e) => updateRank(idx, { direction: e.target.value })}
            className="bg-paper border border-rule px-2 py-1.5 text-sm focus:outline-none focus:border-gold"
          >
            <option value="desc">Highest first</option>
            <option value="asc">Lowest first</option>
          </select>

          {ranking.length > 1 && (
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-ledger/50">weight</span>
              <input
                type="number"
                step="0.1"
                min="0"
                value={r.weight}
                onChange={(e) => updateRank(idx, { weight: parseFloat(e.target.value) })}
                className="w-16 bg-paper border border-rule px-2 py-1.5 text-sm font-mono focus:outline-none focus:border-gold"
              />
            </div>
          )}

          <button
            onClick={() => removeRank(idx)}
            className="ml-auto text-xs text-negative/80 hover:text-negative font-medium px-2 py-1"
            type="button"
          >
            Remove
          </button>
        </div>
      ))}

      <button
        type="button"
        onClick={addRank}
        className="text-sm font-medium text-gold hover:text-gold-light border border-gold/40 hover:border-gold px-3 py-1.5 transition-colors"
      >
        + Add ranking metric
      </button>

      {ranking.length > 1 && (
        <p className="text-xs text-ledger/50 italic pt-1">
          With multiple metrics, each stock gets a rank per metric; ranks are averaged
          (weighted) into one composite score — this is composite ranking.
        </p>
      )}
    </div>
  );
}
