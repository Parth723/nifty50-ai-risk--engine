import Link from "next/link";
import type { EngineRules } from "@/lib/types";

interface GuardrailsStripProps {
  rules: EngineRules;
}

export function GuardrailsStrip({ rules }: GuardrailsStripProps) {
  const items = [
    { label: "Capital", value: `₹${rules.initial_capital.toLocaleString("en-IN")}` },
    {
      label: "Max Risk / Trade",
      value: `${(rules.max_risk_pct * 100).toFixed(2).replace(/\.00$/, "")}%`,
    },
    { label: "Stop-Loss", value: `${rules.atr_stop_multiplier}× ATR(14)` },
    { label: "Target R:R", value: `1 : ${rules.risk_reward_ratio.toFixed(1)}` },
    { label: "Daily Cap", value: `${rules.max_trades_per_day} trade / day` },
    { label: "Circuit Breaker", value: `${rules.max_consecutive_losses} losses → pause` },
  ];

  return (
    <section className="rounded-xl border border-slate-800/80 bg-slate-900/35 px-4 py-3.5 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Active Safety Rules
        </h2>
        <Link
          href="/learn"
          className="text-[11px] text-indigo-300 hover:text-indigo-200 transition"
        >
          What do these mean? →
        </Link>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
        {items.map((item) => (
          <div
            key={item.label}
            className="rounded-lg border border-slate-800/80 bg-slate-950/60 px-3 py-2"
          >
            <p className="text-[10px] text-slate-500">{item.label}</p>
            <p className="text-xs font-mono font-semibold text-slate-200 mt-0.5">
              {item.value}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
