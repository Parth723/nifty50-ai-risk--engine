"use client";

import { StatChip } from "@/components/ui/StatChip";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { deltaTone, formatSignedInr, formatSignedNumber } from "@/lib/format";
import type { ReceiptBanner as ReceiptBannerData } from "@/lib/types";

interface ReceiptBannerProps {
  receipt: ReceiptBannerData;
  onDismiss: () => void;
}

const TITLES: Record<ReceiptBannerData["kind"], string> = {
  refresh: "Data Refresh Receipt",
  simulation: "Simulation Run Diff",
  audit: "AI Audit Receipt",
};

export function ReceiptBanner({ receipt, onDismiss }: ReceiptBannerProps) {
  return (
    <section className="rounded-xl border border-indigo-500/35 bg-indigo-500/10 p-4 flex flex-wrap items-start justify-between gap-4">
      <div className="space-y-2 flex-1 min-w-[260px]">
        <div className="flex items-center gap-2 text-xs">
          <StatusBadge label={TITLES[receipt.kind]} tone="indigo" />
          <span className="text-slate-400">at {receipt.timestamp}</span>
        </div>

        {receipt.kind === "refresh" && (
          <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
            <StatChip
              label="Rows Processed"
              value={receipt.data.rows_processed.toLocaleString("en-IN")}
            />
            <StatChip
              label="New Rows Added"
              value={formatSignedNumber(receipt.data.new_rows_added)}
              tone={receipt.data.new_rows_added > 0 ? "pos" : "neutral"}
            />
            <StatChip
              label="Latest Candle"
              value={`${receipt.data.previous_latest_date ?? "—"} → ${receipt.data.latest_date ?? "—"}`}
              tone={
                receipt.data.previous_latest_date !== receipt.data.latest_date
                  ? "pos"
                  : "neutral"
              }
            />
            <StatChip
              label="Total Stored"
              value={`${receipt.data.total_candles.toLocaleString("en-IN")} (${receipt.data.symbol_count} symbols)`}
            />
          </div>
        )}

        {receipt.kind === "simulation" && (
          <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
            <StatChip
              label="Closed Trades"
              value={formatSignedNumber(receipt.diff.closed_trades_delta)}
              tone={deltaTone(receipt.diff.closed_trades_delta)}
            />
            <StatChip
              label="Blocked Shadow"
              value={formatSignedNumber(receipt.diff.blocked_shadow_delta)}
            />
            <StatChip
              label="Net P&L Δ"
              value={formatSignedInr(receipt.diff.net_pnl_delta)}
              tone={deltaTone(receipt.diff.net_pnl_delta)}
            />
            <StatChip
              label="Ending Capital Δ"
              value={formatSignedInr(receipt.diff.ending_capital_delta)}
              tone={deltaTone(receipt.diff.ending_capital_delta)}
            />
          </div>
        )}

        {receipt.kind === "audit" && (
          <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
            <StatChip
              label="Verdict"
              value={receipt.data.report.status}
              tone={receipt.data.report.status === "PASS" ? "pos" : "neg"}
            />
            <StatChip
              label="Numeric Grounding"
              value={
                receipt.data.grounding_passed
                  ? "Verified (0 ungrounded numbers)"
                  : `${receipt.data.flagged_numbers.length} flagged: ${receipt.data.flagged_numbers.join(", ")}`
              }
              tone={receipt.data.grounding_passed ? "pos" : "neg"}
            />
            <StatChip
              label="Compliance Policy"
              value={
                receipt.data.compliance_passed
                  ? "Passed (neutral language)"
                  : `${receipt.data.flagged_phrases.length} flagged: ${receipt.data.flagged_phrases.join(", ")}`
              }
              tone={receipt.data.compliance_passed ? "pos" : "neg"}
            />
          </div>
        )}
      </div>

      <button
        onClick={onDismiss}
        className="text-xs text-slate-400 hover:text-slate-100 px-2 py-1 rounded hover:bg-slate-800/60 transition cursor-pointer"
        aria-label="Dismiss banner"
      >
        Dismiss
      </button>
    </section>
  );
}
