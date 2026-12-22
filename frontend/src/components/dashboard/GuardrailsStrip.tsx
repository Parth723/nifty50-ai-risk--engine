import type { EngineRules } from "@/lib/types";

interface GuardrailsStripProps {
  rules: EngineRules;
}

export function GuardrailsStrip({ rules }: GuardrailsStripProps) {
  const items = [
    { label: "Mode", value: "CNC · 0x Lev" },
    {
      label: "Initial Capital",
      value: `₹${rules.initial_capital.toLocaleString("en-IN")}`,
    },
    {
      label: "Risk / Trade",
      value: `${(rules.max_risk_pct * 100).toFixed(2).replace(/\.00$/, "")}%`,
    },
    { label: "Stop-Loss", value: `${rules.atr_stop_multiplier}× ATR(14)` },
    { label: "Min R:R Floor", value: `${rules.risk_reward_ratio.toFixed(1)}R` },
    {
      label: "Circuit Breaker",
      value: `${rules.max_consecutive_losses}L · ${rules.max_trades_per_day}/day`,
    },
  ];

  return (
    <section className="rounded-xl border border-slate-800/80 bg-slate-900/40 p-4 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Active Risk Guardrails
        </h2>
        <span className="text-[11px] text-slate-500 font-mono">
          {rules.entry_logic}
        </span>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
        {items.map((item) => (
          <div
            key={item.label}
            className="rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2"
          >
            <p className="text-[10px] uppercase tracking-wider text-slate-500">
              {item.label}
            </p>
            <p className="text-xs font-mono font-semibold text-slate-200 mt-0.5">
              {item.value}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
