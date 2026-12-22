"use client";

interface ControlHeaderProps {
  refreshingData: boolean;
  runningSim: boolean;
  runningAudit: boolean;
  isBusy: boolean;
  onRefreshData: () => void;
  onRunSimulation: () => void;
  onRunAudit: () => void;
}

export function ControlHeader({
  refreshingData,
  runningSim,
  runningAudit,
  isBusy,
  onRefreshData,
  onRunSimulation,
  onRunAudit,
}: ControlHeaderProps) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          Nifty 50 AI Risk Engine
        </h1>
        <p className="text-sm text-slate-400 mt-0.5">
          Zero-Leverage CNC Paper Ledger · Deterministic Risk Guardrails ·
          Grounded Gemini Auditor
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <button
          onClick={onRefreshData}
          disabled={isBusy}
          className="px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700 disabled:opacity-50 text-sm font-medium transition cursor-pointer disabled:cursor-not-allowed"
        >
          {refreshingData ? "Refreshing..." : "Refresh Data"}
        </button>
        <button
          onClick={onRunSimulation}
          disabled={isBusy}
          className="px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-600 disabled:opacity-50 text-sm font-medium transition cursor-pointer disabled:cursor-not-allowed"
        >
          {runningSim ? "Simulating..." : "Run Simulation"}
        </button>
        <button
          onClick={onRunAudit}
          disabled={isBusy}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-sm font-medium transition cursor-pointer disabled:cursor-not-allowed"
        >
          {runningAudit ? "Running Audit..." : "Run AI Audit"}
        </button>
      </div>
    </header>
  );
}
