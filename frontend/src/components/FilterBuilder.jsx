import { useState } from "react";

const OPERATORS = [
  { value: "gt", label: "greater than" },
  { value: "gte", label: "at least" },
  { value: "lt", label: "less than" },
  { value: "lte", label: "at most" },
  { value: "eq", label: "equal to" },
  { value: "between", label: "between" },
];

export default function FilterBuilder({ filters, onChange, fieldOptions }) {
  const addFilter = () => {
    onChange([
      ...filters,
      { field: fieldOptions[0]?.field || "roce", operator: "gt", value: 0, value2: null },
    ]);
  };

  const updateFilter = (idx, patch) => {
    const next = filters.map((f, i) => (i === idx ? { ...f, ...patch } : f));
    onChange(next);
  };

  const removeFilter = (idx) => {
    onChange(filters.filter((_, i) => i !== idx));
  };

  return (
    <div className="space-y-3">
      {filters.length === 0 && (
        <p className="text-sm text-ledger/60 italic">
          No filters added. The full universe will be considered at every rebalance.
        </p>
      )}

      {filters.map((f, idx) => (
        <div
          key={idx}
          className="flex flex-wrap items-center gap-2 bg-panel border border-rule px-3 py-2.5"
        >
          <span className="text-xs uppercase tracking-wide text-ledger/50 font-mono w-6 shrink-0">
            {String(idx + 1).padStart(2, "0")}
          </span>

          <select
            value={f.field}
            onChange={(e) => updateFilter(idx, { field: e.target.value })}
            className="bg-paper border border-rule px-2 py-1.5 text-sm font-medium focus:outline-none focus:border-gold max-w-[160px]"
          >
            {fieldOptions.map((opt) => (
              <option key={opt.field} value={opt.field}>
                {opt.label}
              </option>
            ))}
          </select>

          <select
            value={f.operator}
            onChange={(e) => updateFilter(idx, { operator: e.target.value })}
            className="bg-paper border border-rule px-2 py-1.5 text-sm focus:outline-none focus:border-gold max-w-[130px]"
          >
            {OPERATORS.map((op) => (
              <option key={op.value} value={op.value}>
                {op.label}
              </option>
            ))}
          </select>

          <input
            type="number"
            value={f.value}
            onChange={(e) => updateFilter(idx, { value: parseFloat(e.target.value) })}
            className="w-24 bg-paper border border-rule px-2 py-1.5 text-sm font-mono focus:outline-none focus:border-gold"
          />

          {f.operator === "between" && (
            <>
              <span className="text-sm text-ledger/50">and</span>
              <input
                type="number"
                value={f.value2 ?? ""}
                onChange={(e) => updateFilter(idx, { value2: parseFloat(e.target.value) })}
                className="w-24 bg-paper border border-rule px-2 py-1.5 text-sm font-mono focus:outline-none focus:border-gold"
              />
            </>
          )}

          <button
            onClick={() => removeFilter(idx)}
            className="ml-auto text-xs text-negative/80 hover:text-negative font-medium px-2 py-1"
            type="button"
          >
            Remove
          </button>
        </div>
      ))}

      <button
        type="button"
        onClick={addFilter}
        className="text-sm font-medium text-gold hover:text-gold-light border border-gold/40 hover:border-gold px-3 py-1.5 transition-colors"
      >
        + Add filter
      </button>
    </div>
  );
}
