"use client";

import { AuditPanel } from "@/components/dashboard/AuditPanel";
import { ControlHeader } from "@/components/dashboard/ControlHeader";
import { EquityCurveChart } from "@/components/dashboard/EquityCurveChart";
import { GuardrailsStrip } from "@/components/dashboard/GuardrailsStrip";
import { LivePulseBar } from "@/components/dashboard/LivePulseBar";
import { ReceiptBanner } from "@/components/dashboard/ReceiptBanner";
import { TradeLedger } from "@/components/dashboard/TradeLedger";
import { KpiCard } from "@/components/ui/KpiCard";
import { useDashboard } from "@/hooks/useDashboard";
import { formatSignedInr, inr } from "@/lib/format";

export default function DashboardPage() {
  const {
    config,
    summary,
    dailyState,
    trades,
    audits,
    tab,
    loading,
    refreshingData,
    runningSim,
    runningAudit,
    isBusy,
    receipt,
    error,
    dismissReceipt,
    retry,
    handleTabChange,
    handleRefreshData,
    handleRunSimulation,
    handleRunAudit,
  } = useDashboard();

  const p = summary?.portfolio;
  const rules = config?.rules;
  const liveState = config?.latest_state;
  const initialCapital = rules?.initial_capital ?? 500_000;
  const returnPct =
    p && initialCapital > 0
      ? ((p.final_cash - initialCapital) / initialCapital) * 100
      : null;

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-5 md:p-8 lg:p-10">
      <div className="max-w-7xl mx-auto space-y-6">
        <ControlHeader
          refreshingData={refreshingData}
          runningSim={runningSim}
          runningAudit={runningAudit}
          isBusy={isBusy}
          onRefreshData={handleRefreshData}
          onRunSimulation={handleRunSimulation}
          onRunAudit={handleRunAudit}
        />

        <LivePulseBar
          isLockedOut={liveState?.is_locked_out ?? p?.is_locked_out ?? false}
          latestDate={p?.latest_date ?? null}
          freshness={config?.data_freshness}
          consecutiveLosses={
            liveState?.consecutive_losses ?? p?.consecutive_losses ?? 0
          }
          tradesTakenToday={
            liveState?.trades_taken_today ?? p?.trades_taken_today ?? 0
          }
          rules={rules}
          violations={summary?.violations}
        />

        {rules && <GuardrailsStrip rules={rules} />}

        {receipt && (
          <ReceiptBanner receipt={receipt} onDismiss={dismissReceipt} />
        )}

        {error && (
          <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-200 flex items-center justify-between gap-4">
            <span>
              {error} — confirm FastAPI is running on{" "}
              <code className="text-xs bg-red-950/60 px-1.5 py-0.5 rounded">
                http://127.0.0.1:8000
              </code>
            </span>
            <button
              onClick={retry}
              className="text-xs px-2.5 py-1 rounded bg-red-500/20 hover:bg-red-500/30 border border-red-500/40 cursor-pointer shrink-0"
            >
              Retry
            </button>
          </div>
        )}

        <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard
            label="Net P&L"
            value={p ? formatSignedInr(p.total_net_pnl) : loading ? "..." : "—"}
            sub={
              p
                ? `Fees paid: ₹${p.total_fees_paid.toLocaleString("en-IN")}`
                : undefined
            }
            tone={p ? (p.total_net_pnl >= 0 ? "pos" : "neg") : "neutral"}
          />
          <KpiCard
            label="Final Cash"
            value={p ? inr.format(p.final_cash) : loading ? "..." : "—"}
            sub={
              returnPct !== null
                ? `${returnPct >= 0 ? "+" : ""}${returnPct.toFixed(2)}% vs ₹${(initialCapital / 100_000).toFixed(0)}L base`
                : undefined
            }
          />
          <KpiCard
            label="Win Rate"
            value={p ? `${p.win_rate_pct}%` : loading ? "..." : "—"}
            sub={
              p
                ? `${p.winning_trades} wins / ${p.closed_trades} closed`
                : undefined
            }
          />
          <KpiCard
            label="Shadow Signals Blocked"
            value={
              p ? String(p.blocked_shadow_signals) : loading ? "..." : "—"
            }
            sub="Intercepted during circuit-breaker lockout"
          />
        </section>

        <EquityCurveChart data={dailyState} initialCapital={initialCapital} />

        <AuditPanel audit={audits[0]} />

        <TradeLedger
          trades={trades}
          tab={tab}
          portfolio={p}
          onTabChange={handleTabChange}
        />
      </div>
    </main>
  );
}
