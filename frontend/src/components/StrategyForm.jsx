import { useState, useEffect } from "react";
import FilterBuilder from "./FilterBuilder";
import RankingBuilder from "./RankingBuilder";
import { getFilterFields } from "../lib/api";

const DEFAULT_FORM = {
  run_name: "Quality Compounders Strategy",
  start_date: "2018-01-01",
  end_date: "2024-12-31",
  rebalance_freq: "quarterly",
  portfolio_size: 20,
  weighting_method: "equal",
  weighting_metric: "roce",
  initial_capital: 1000000,
  filters: [
    { field: "market_cap_cr", operator: "between", value: 1000, value2: 10000 },
    { field: "roce", operator: "gt", value: 15, value2: null },
    { field: "net_margin", operator: "gt", value: 0, value2: null },
  ],
  ranking: [{ field: "roe", direction: "desc", weight: 1 }],
  compare_to_benchmark: true,
};

export default function StrategyForm({ onRun, loading }) {
  const [form, setForm] = useState(DEFAULT_FORM);
  const [fieldOptions, setFieldOptions] = useState([
    { field: "roce", label: "ROCE (%)" },
    { field: "roe", label: "ROE (%)" },
    { field: "market_cap_cr", label: "Market Cap (Cr)" },
  ]);

  useEffect(() => {
    getFilterFields()
      .then(setFieldOptions)
      .catch(() => {
        /* keep fallback defaults if API not reachable yet */
      });
  }, []);

  const update = (patch) => setForm((f) => ({ ...f, ...patch }));

  const handleSubmit = (e) => {
    e.preventDefault();
    onRun(form);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-8">
      {/* Strategy name */}
      <div>
        <label className="block text-xs uppercase tracking-widest text-ledger/60 font-semibold mb-2">
          Strategy name
        </label>
        <input
          type="text"
          value={form.run_name}
          onChange={(e) => update({ run_name: e.target.value })}
          className="w-full bg-panel border border-rule px-3 py-2.5 text-sm font-medium focus:outline-none focus:border-gold"
        />
      </div>

      {/* Date range + capital */}
      <section>
        <h3 className="font-serif text-lg text-ink mb-3 border-b border-rule pb-2">
          Period &amp; Capital
        </h3>
        <div className="grid grid-cols-2 gap-4">
          <Field label="Start date">
            <input
              type="date"
              value={form.start_date}
              onChange={(e) => update({ start_date: e.target.value })}
              className="input-field"
            />
          </Field>
          <Field label="End date">
            <input
              type="date"
              value={form.end_date}
              onChange={(e) => update({ end_date: e.target.value })}
              className="input-field"
            />
          </Field>
          <Field label="Rebalance frequency">
            <select
              value={form.rebalance_freq}
              onChange={(e) => update({ rebalance_freq: e.target.value })}
              className="input-field"
            >
              <option value="monthly">Monthly</option>
              <option value="quarterly">Quarterly</option>
              <option value="yearly">Yearly</option>
            </select>
          </Field>
          <Field label="Initial capital (Rs.)">
            <input
              type="number"
              value={form.initial_capital}
              onChange={(e) => update({ initial_capital: parseFloat(e.target.value) })}
              className="input-field font-mono"
            />
          </Field>
        </div>
      </section>

      {/* Portfolio construction */}
      <section>
        <h3 className="font-serif text-lg text-ink mb-3 border-b border-rule pb-2">
          Portfolio Construction
        </h3>
        <div className="grid grid-cols-2 gap-4">
          <Field label="Portfolio size (stocks)">
            <input
              type="number"
              min="1"
              max="200"
              value={form.portfolio_size}
              onChange={(e) => update({ portfolio_size: parseInt(e.target.value, 10) })}
              className="input-field font-mono"
            />
          </Field>
          <Field label="Position sizing">
            <select
              value={form.weighting_method}
              onChange={(e) => update({ weighting_method: e.target.value })}
              className="input-field"
            >
              <option value="equal">Equal-weighted</option>
              <option value="market_cap">Market cap-weighted</option>
              <option value="metric">Metric-weighted</option>
            </select>
          </Field>
          {form.weighting_method === "metric" && (
            <Field label="Weighting metric" full>
              <select
                value={form.weighting_metric}
                onChange={(e) => update({ weighting_metric: e.target.value })}
                className="input-field"
              >
                {fieldOptions.map((opt) => (
                  <option key={opt.field} value={opt.field}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </Field>
          )}
        </div>
      </section>

      {/* Filters */}
      <section>
        <h3 className="font-serif text-lg text-ink mb-1 border-b border-rule pb-2">
          Filtering Rules
        </h3>
        <p className="text-xs text-ledger/50 mb-3 mt-2">
          Applied once at the start, then re-checked against the latest known data at every rebalance.
        </p>
        <FilterBuilder
          filters={form.filters}
          onChange={(filters) => update({ filters })}
          fieldOptions={fieldOptions}
        />
      </section>

      {/* Ranking */}
      <section>
        <h3 className="font-serif text-lg text-ink mb-1 border-b border-rule pb-2">
          Ranking Logic
        </h3>
        <p className="text-xs text-ledger/50 mb-3 mt-2">
          Stocks passing the filters are ranked; the top N (portfolio size) are selected.
        </p>
        <RankingBuilder
          ranking={form.ranking}
          onChange={(ranking) => update({ ranking })}
          fieldOptions={fieldOptions}
        />
      </section>

      {/* Benchmark toggle */}
      <section className="flex items-center gap-2">
        <input
          type="checkbox"
          id="benchmark"
          checked={form.compare_to_benchmark}
          onChange={(e) => update({ compare_to_benchmark: e.target.checked })}
          className="w-4 h-4 accent-gold"
        />
        <label htmlFor="benchmark" className="text-sm text-ink">
          Compare results against Nifty 50 benchmark
        </label>
      </section>

      <button
        type="submit"
        disabled={loading}
        className="w-full bg-ink text-paper font-semibold py-3.5 tracking-wide hover:bg-ledger transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {loading ? "Running backtest…" : "Run backtest"}
      </button>
    </form>
  );
}

function Field({ label, children, full }) {
  return (
    <div className={full ? "col-span-2" : ""}>
      <label className="block text-xs uppercase tracking-widest text-ledger/60 font-semibold mb-1.5">
        {label}
      </label>
      {children}
    </div>
  );
}
