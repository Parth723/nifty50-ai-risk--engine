"use client";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { formatSignedInr, formatTradeCell } from "@/lib/format";
import type { PortfolioSummary, TradeRow, TradeStatusFilter } from "@/lib/types";

const TRADE_TABS: { key: TradeStatusFilter; label: string }[] = [
  { key: "CLOSED", label: "Closed" },
  { key: "BLOCKED_SHADOW", label: "Blocked Shadow" },
  { key: "OPEN", label: "Open" },
  { key: "ALL", label: "All" },
];

interface TradeLedgerProps {
  trades: TradeRow[];
  tab: TradeStatusFilter;
  portfolio?: PortfolioSummary;
  onTabChange: (tab: TradeStatusFilter) => void;
}

export function TradeLedger({
  trades,
  tab,
  portfolio,
  onTabChange,
}: TradeLedgerProps) {
  const columns = trades.length > 0 ? Object.keys(trades[0]) : [];

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 p-4 border-b border-slate-800">
        <h2 className="text-lg font-medium">Trade Ledger</h2>
        <div className="flex flex-wrap gap-1.5">
          {TRADE_TABS.map(({ key, label }) => {
            const count =
              key === "CLOSED"
                ? portfolio?.closed_trades
                : key === "BLOCKED_SHADOW"
                ? portfolio?.blocked_shadow_signals
                : undefined;
            return (
              <button
                key={key}
                onClick={() => onTabChange(key)}
                className={`px-3 py-1 rounded-md text-xs font-medium transition cursor-pointer ${
                  tab === key
                    ? "bg-slate-700 text-white"
                    : "text-slate-400 hover:text-white hover:bg-slate-800/70"
                }`}
              >
                {label}
                {count !== undefined ? ` (${count})` : ""}
              </button>
            );
          })}
        </div>
      </div>

      <div className="overflow-x-auto">
        {trades.length === 0 ? (
          <p className="p-6 text-sm text-slate-400">
            No {tab.toLowerCase().replace("_", " ")} rows found.
          </p>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 uppercase tracking-wide">
              <tr>
                {columns.map((col) => (
                  <th key={col} className="px-4 py-3 whitespace-nowrap">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 text-slate-300 font-mono">
              {trades.map((row, i) => (
                <tr key={String(row.id ?? i)} className="hover:bg-slate-800/40">
                  {columns.map((col) => {
                    const val = row[col];
                    if (col === "status" && typeof val === "string") {
                      const tone =
                        val === "CLOSED"
                          ? "slate"
                          : val === "BLOCKED_SHADOW"
                          ? "amber"
                          : "indigo";
                      return (
                        <td key={col} className="px-4 py-2.5 whitespace-nowrap font-sans">
                          <StatusBadge label={val} tone={tone} />
                        </td>
                      );
                    }
                    if (col === "net_pnl" && typeof val === "number") {
                      return (
                        <td
                          key={col}
                          className={`px-4 py-2.5 whitespace-nowrap ${
                            val > 0
                              ? "text-emerald-300"
                              : val < 0
                              ? "text-red-300"
                              : "text-slate-300"
                          }`}
                        >
                          {formatSignedInr(val)}
                        </td>
                      );
                    }
                    return (
                      <td key={col} className="px-4 py-2.5 whitespace-nowrap">
                        {formatTradeCell(col, val)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
