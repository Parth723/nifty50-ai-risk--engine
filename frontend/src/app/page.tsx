"use client";

import { useEffect, useState } from "react";
import {
  AuditRecord,
  SummaryResponse,
  fetchAudits,
  fetchSummary,
  fetchTrades,
  runNewAudit,
} from "@/lib/api";

export default function DashboardPage() {
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [trades, setTrades] = useState<Record<string, unknown>[]>([]);
  const [audits, setAudits] = useState<AuditRecord[]>([]);
  const [tab, setTab] = useState<"CLOSED" | "BLOCKED_SHADOW">("CLOSED");
  const [runningAudit, setRunningAudit] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadAll(selectedTab: "CLOSED" | "BLOCKED_SHADOW" = tab) {
    try {
      setError(null);
      const [sumData, tradeData, auditData] = await Promise.all([
        fetchSummary(),
        fetchTrades(selectedTab, 50),
        fetchAudits(5),
      ]);
      setSummary(sumData);
      setTrades(tradeData);
      setAudits(auditData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load data");
    }
  }

  useEffect(() => {
    loadAll(tab);
  }, [tab]);

  async function handleRunAudit() {
    setRunningAudit(true);
    setError(null);
    try {
      await runNewAudit();
      const auditData = await fetchAudits(5);
      setAudits(auditData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Audit failed");
    } finally {
      setRunningAudit(false);
    }
  }

  const p = summary?.portfolio;
  const latestAudit = audits[0]?.report;

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-6 md:p-10">
      <div className="max-w-6xl mx-auto space-y-8">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-5">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">
              Nifty 50 AI Risk Engine
            </h1>
            <p className="text-sm text-slate-400">
              CNC Paper-Trading Ledger & Gemini Post-Market Auditor
              {p?.latest_date ? ` · As of ${p.latest_date}` : ""}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span
              className={`px-3 py-1 rounded-full text-xs font-medium ${
                p?.is_locked_out
                  ? "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                  : "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
              }`}
            >
              {p?.is_locked_out ? "LOCKED OUT" : "ACTIVE"}
            </span>
            <button
              onClick={handleRunAudit}
              disabled={runningAudit}
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-sm font-medium transition"
            >
              {runningAudit ? "Running Audit..." : "Run AI Audit"}
            </button>
          </div>
        </header>

        {error && (
          <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-200">
            {error} — confirm FastAPI is running on http://127.0.0.1:8000
          </div>
        )}

        {/* KPI Grid */}
        <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <KpiCard
            label="Net P&L"
            value={p ? `₹${p.total_net_pnl.toLocaleString("en-IN")}` : "—"}
          />
          <KpiCard
            label="Final Cash"
            value={p ? `₹${p.final_cash.toLocaleString("en-IN")}` : "—"}
          />
          <KpiCard
            label="Win Rate"
            value={p ? `${p.win_rate_pct}% (${p.winning_trades}/${p.closed_trades})` : "—"}
          />
          <KpiCard
            label="Shadow Signals Blocked"
            value={p ? String(p.blocked_shadow_signals) : "—"}
          />
        </section>

        {/* Latest AI Audit */}
        <section className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-medium">Latest AI Risk Audit</h2>
            {latestAudit && (
              <span
                className={`px-2.5 py-0.5 rounded text-xs font-semibold ${
                  latestAudit.status === "PASS"
                    ? "bg-emerald-500/15 text-emerald-300"
                    : "bg-red-500/15 text-red-300"
                }`}
              >
                {latestAudit.status} · {audits[0].model_name} · {audits[0].latency_ms}ms
              </span>
            )}
          </div>
          {latestAudit ? (
            <>
              <p className="text-sm text-slate-300">{latestAudit.executive_summary}</p>
              <ul className="list-disc list-inside text-sm text-slate-400 space-y-1">
                {latestAudit.key_findings.map((finding, idx) => (
                  <li key={idx}>{finding}</li>
                ))}
              </ul>
              <p className="text-xs text-slate-500 pt-1">
                Next action: {latestAudit.recommended_next_action}
              </p>
            </>
          ) : (
            <p className="text-sm text-slate-400">
              No audit report yet. Click “Run AI Audit” above.
            </p>
          )}
        </section>

        {/* Trades & Shadow Signals Table */}
        <section className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
          <div className="flex items-center justify-between p-4 border-b border-slate-800">
            <h2 className="text-lg font-medium">Trade Ledger</h2>
            <div className="flex gap-2">
              <button
                onClick={() => setTab("CLOSED")}
                className={`px-3 py-1 rounded text-xs font-medium ${
                  tab === "CLOSED"
                    ? "bg-slate-700 text-white"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                Closed ({p?.closed_trades ?? 0})
              </button>
              <button
                onClick={() => setTab("BLOCKED_SHADOW")}
                className={`px-3 py-1 rounded text-xs font-medium ${
                  tab === "BLOCKED_SHADOW"
                    ? "bg-slate-700 text-white"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                Blocked Shadow ({p?.blocked_shadow_signals ?? 0})
              </button>
            </div>
          </div>

          <div className="overflow-x-auto">
            {trades.length === 0 ? (
              <p className="p-6 text-sm text-slate-400">No rows found.</p>
            ) : (
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-400 uppercase">
                  <tr>
                    {Object.keys(trades[0]).map((col) => (
                      <th key={col} className="px-4 py-3 whitespace-nowrap">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800 text-slate-300">
                  {trades.map((row, i) => (
                    <tr key={i} className="hover:bg-slate-800/40">
                      {Object.keys(trades[0]).map((col) => (
                        <td key={col} className="px-4 py-2.5 whitespace-nowrap">
                          {row[col] == null ? "—" : String(row[col])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}

function KpiCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="text-xl font-semibold mt-1">{value}</p>
    </div>
  );
}