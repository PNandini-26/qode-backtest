export default function Header() {
  return (
    <header className="border-b border-rule bg-panel">
      <div className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-baseline gap-3">
          <span className="font-serif text-2xl text-ink tracking-tight">Qode</span>
          <span className="text-xs uppercase tracking-[0.2em] text-gold font-semibold border-l border-rule pl-3">
            Backtesting Desk
          </span>
        </div>
        <div className="text-xs text-ledger/50 font-mono hidden sm:block">
          Equity Strategy Research Platform
        </div>
      </div>
    </header>
  );
}
