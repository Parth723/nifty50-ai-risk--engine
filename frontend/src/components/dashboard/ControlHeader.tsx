"use client";

import { TopNav } from "@/components/layout/TopNav";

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
    <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
      <TopNav />

      <div className="flex flex-wrap items-center gap-2">
        <button
          onClick={onRefreshData}
          disabled={isBusy}
          className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700 disabled:opacity-50 text-xs font-medium transition cursor-pointer disabled:cursor-not-allowed"
        >
          {refreshingData ? "Refreshing..." : "Refresh Data"}
        </button>
        <button
          onClick={onRunSimulation}
          disabled={isBusy}
          className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-600 disabled:opacity-50 text-xs font-medium transition cursor-pointer disabled:cursor-not-allowed"
        >
          {runningSim ? "Simulating..." : "Run Simulation"}
        </button>
        <button
          onClick={onRunAudit}
          disabled={isBusy}
          className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-xs font-medium transition cursor-pointer disabled:cursor-not-allowed"
        >
          {runningAudit ? "Running Audit..." : "Run AI Audit"}
        </button>
      </div>
    </header>
  );
}
