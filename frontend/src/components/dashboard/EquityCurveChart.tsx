"use client";

import { useMemo } from "react";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Filler,
  Legend,
  type ChartOptions,
  type ChartData,
  type ScriptableContext,
} from "chart.js";
import { Line } from "react-chartjs-2";
import { compactInr, inrWhole } from "@/lib/format";
import type { DailyStatePoint } from "@/lib/types";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Filler,
  Legend
);

interface EquityCurveChartProps {
  data: DailyStatePoint[];
  initialCapital?: number;
}

export function EquityCurveChart({
  data,
  initialCapital = 500_000,
}: EquityCurveChartProps) {
  const stats = useMemo(() => {
    if (data.length === 0) return null;
    const start = data[0].capital;
    const latest = data[data.length - 1].capital;
    const peak = data.reduce((m, d) => (d.capital > m ? d.capital : m), start);
    const lockedOutDays = data.filter((d) => d.is_locked_out).length;
    const maxDrawdownPct = data.reduce(
      (acc, d) => {
        const nextPeak = Math.max(acc.peak, d.capital);
        const dd = nextPeak > 0 ? ((d.capital - nextPeak) / nextPeak) * 100 : 0;
        return { peak: nextPeak, maxDd: Math.min(acc.maxDd, dd) };
      },
      { peak: start, maxDd: 0 }
    ).maxDd;
    const netReturnPct =
      initialCapital > 0 ? ((latest - initialCapital) / initialCapital) * 100 : 0;

    return { peak, lockedOutDays, maxDrawdownPct, netReturnPct };
  }, [data, initialCapital]);

  const chartData: ChartData<"line"> = useMemo(() => {
    const labels = data.map((d) => d.date);
    const capitals = data.map((d) => d.capital);
    const isLocked = data.map((d) => d.is_locked_out);

    return {
      labels,
      datasets: [
        {
          label: "Portfolio Capital",
          data: capitals,
          borderColor: "#10b981",
          borderWidth: 2,
          tension: 0.18,
          fill: true,
          backgroundColor: (context: ScriptableContext<"line">) => {
            const { chart } = context;
            const { ctx, chartArea } = chart;
            if (!chartArea) return "rgba(16, 185, 129, 0.12)";
            const gradient = ctx.createLinearGradient(
              0,
              chartArea.top,
              0,
              chartArea.bottom
            );
            gradient.addColorStop(0, "rgba(16, 185, 129, 0.24)");
            gradient.addColorStop(1, "rgba(16, 185, 129, 0.01)");
            return gradient;
          },
          pointRadius: (ctx) => (isLocked[ctx.dataIndex] ? 4.5 : 0),
          pointHoverRadius: (ctx) => (isLocked[ctx.dataIndex] ? 7 : 5),
          pointBackgroundColor: (ctx) =>
            isLocked[ctx.dataIndex] ? "#ef4444" : "#10b981",
          pointBorderColor: (ctx) =>
            isLocked[ctx.dataIndex] ? "#fecaca" : "#022c22",
          pointBorderWidth: (ctx) => (isLocked[ctx.dataIndex] ? 1.5 : 1),
        },
        {
          label: `Initial Capital (${inrWhole.format(initialCapital)})`,
          data: labels.map(() => initialCapital),
          borderColor: "rgba(148, 163, 184, 0.4)",
          borderWidth: 1,
          borderDash: [5, 5],
          pointRadius: 0,
          pointHoverRadius: 0,
          fill: false,
        },
      ],
    };
  }, [data, initialCapital]);

  const options: ChartOptions<"line"> = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: "index",
        intersect: false,
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "rgba(15, 23, 42, 0.96)",
          borderColor: "rgba(71, 85, 105, 0.8)",
          borderWidth: 1,
          titleColor: "#f1f5f9",
          bodyColor: "#cbd5e1",
          padding: 12,
          cornerRadius: 8,
          displayColors: false,
          callbacks: {
            title: (items) => {
              const idx = items[0]?.dataIndex;
              if (idx === undefined) return "";
              const point = data[idx];
              return point.is_locked_out
                ? `${point.date}  ·  LOCKED OUT`
                : point.date;
            },
            label: (item) => {
              if (item.datasetIndex !== 0) return "";
              const point = data[item.dataIndex];
              const delta = point.capital - initialCapital;
              const pct =
                initialCapital > 0 ? (delta / initialCapital) * 100 : 0;
              const sign = delta >= 0 ? "+" : "";
              return [
                `Capital: ${inrWhole.format(point.capital)}`,
                `vs Base: ${sign}${inrWhole.format(delta)} (${sign}${pct.toFixed(2)}%)`,
                `Loss Streak: ${point.consecutive_losses}  ·  Trades: ${point.trades_taken_today}`,
              ];
            },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          border: { color: "rgba(51, 65, 85, 0.6)" },
          ticks: {
            color: "#94a3b8",
            maxTicksLimit: 8,
            maxRotation: 0,
            font: { size: 11 },
          },
        },
        y: {
          grid: { color: "rgba(51, 65, 85, 0.35)" },
          border: { display: false },
          ticks: {
            color: "#94a3b8",
            maxTicksLimit: 6,
            font: { size: 11 },
            callback: (val) => {
              const num = Number(val);
              if (num >= 100_000) {
                return `₹${compactInr.format(num / 100_000)}L`;
              }
              return `₹${Math.round(num / 1000)}k`;
            },
          },
        },
      },
    }),
    [data, initialCapital]
  );

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 md:p-6 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-medium">Equity Curve</h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Daily portfolio capital across {data.length} trading sessions
            {stats ? ` · ${data[0].date} to ${data[data.length - 1].date}` : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-4 text-xs">
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
            Capital
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2.5 w-2.5 rounded-full bg-red-500 ring-2 ring-red-200/40" />
            Locked-Out Day{stats ? ` (${stats.lockedOutDays})` : ""}
          </span>
          <span className="flex items-center gap-1.5 text-slate-400">
            <span className="h-0.5 w-4 border-t border-dashed border-slate-400" />
            Base {inrWhole.format(initialCapital)}
          </span>
        </div>
      </div>

      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs border-y border-slate-800/80 py-3">
          <div>
            <span className="text-slate-400">Return vs Base</span>
            <p
              className={`font-mono font-semibold mt-0.5 ${
                stats.netReturnPct >= 0 ? "text-emerald-300" : "text-red-300"
              }`}
            >
              {stats.netReturnPct >= 0 ? "+" : ""}
              {stats.netReturnPct.toFixed(2)}%
            </p>
          </div>
          <div>
            <span className="text-slate-400">Peak Capital</span>
            <p className="font-mono font-semibold text-slate-200 mt-0.5">
              {inrWhole.format(stats.peak)}
            </p>
          </div>
          <div>
            <span className="text-slate-400">Max Drawdown</span>
            <p className="font-mono font-semibold text-amber-300 mt-0.5">
              {stats.maxDrawdownPct.toFixed(2)}%
            </p>
          </div>
          <div>
            <span className="text-slate-400">Circuit-Breaker Days</span>
            <p
              className={`font-mono font-semibold mt-0.5 ${
                stats.lockedOutDays > 0 ? "text-red-300" : "text-emerald-300"
              }`}
            >
              {stats.lockedOutDays}
            </p>
          </div>
        </div>
      )}

      {data.length === 0 ? (
        <div className="h-64 flex items-center justify-center rounded-lg border border-dashed border-slate-800 text-sm text-slate-400">
          No daily state history yet. Run a simulation to generate the equity
          curve.
        </div>
      ) : (
        <div className="h-72 w-full">
          <Line data={chartData} options={options} />
        </div>
      )}
    </section>
  );
}
