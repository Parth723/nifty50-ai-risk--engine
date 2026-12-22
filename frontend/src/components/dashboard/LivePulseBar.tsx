import { StatChip } from "@/components/ui/StatChip";
import { StatusBadge } from "@/components/ui/StatusBadge";
import type { DataFreshness, EngineRules, RuleViolations } from "@/lib/types";

interface LivePulseBarProps {
  isLockedOut: boolean;
  latestDate: string | null;
  freshness?: DataFreshness;
  consecutiveLosses: number;
  tradesTakenToday: number;
  rules?: EngineRules;
  violations?: RuleViolations;
}

export function LivePulseBar({
  isLockedOut,
  latestDate,
  freshness,
  consecutiveLosses,
  tradesTakenToday,
  rules,
  violations,
}: LivePulseBarProps) {
  const maxLosses = rules?.max_consecutive_losses ?? 3;
  const maxDailyTrades = rules?.max_trades_per_day ?? 1;
  const lossTone =
    consecutiveLosses >= maxLosses
      ? "neg"
      : consecutiveLosses > 0
      ? "warn"
      : "neutral";

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/80 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${
              isLockedOut ? "bg-amber-400 animate-pulse" : "bg-emerald-400"
            }`}
          />
          <StatusBadge
            label={isLockedOut ? "LOCKED OUT" : "ACTIVE"}
            tone={isLockedOut ? "amber" : "emerald"}
            pill
          />
        </div>

        <StatChip
          label="Latest Candle"
          value={freshness?.latest_date ?? latestDate ?? "—"}
        />
        <StatChip
          label="Coverage"
          value={
            freshness
              ? `${freshness.symbol_count} symbols · ${freshness.total_candles.toLocaleString("en-IN")} bars`
              : "—"
          }
        />
        <StatChip
          label="Loss Streak"
          value={`${consecutiveLosses} / ${maxLosses}`}
          tone={lossTone}
        />
        <StatChip
          label="Trades Today"
          value={`${tradesTakenToday} / ${maxDailyTrades}`}
        />
      </div>

      <StatusBadge
        label={
          violations
            ? `${violations.violation_count} Rule Violations`
            : "Checks pending"
        }
        tone={(violations?.violation_count ?? 0) === 0 ? "emerald" : "red"}
        pill
      />
    </section>
  );
}
