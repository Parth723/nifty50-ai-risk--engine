"use client";

import { useState } from "react";
import { inrWhole } from "@/lib/format";

export function InteractiveRRCalculator() {
  const [capital, setCapital] = useState(100_000);
  const [riskPct, setRiskPct] = useState(1.0);
  const [atr, setAtr] = useState(20);
  const [atrMult, setAtrMult] = useState(1.5);
  const [rrRatio, setRrRatio] = useState(2.0);
  const entry = 1000;

  const riskRupees = (capital * riskPct) / 100;
  const stopDistance = atr * atrMult;
  const stopPrice = entry - stopDistance;
  const targetPrice = entry + stopDistance * rrRatio;
  const sharesByRisk = stopDistance > 0 ? Math.floor(riskRupees / stopDistance) : 0;
  const sharesByCash = Math.floor((capital * 0.995) / entry);
  const shares = Math.max(0, Math.min(sharesByRisk, sharesByCash));
  const actualRisk = shares * stopDistance;
  const potentialReward = shares * stopDistance * rrRatio;
  const positionValue = shares * entry;
  const estFees = positionValue * 0.0022;
  const breakEvenWinRate = (1 / (1 + rrRatio)) * 100;

  const riskBarPct = 100 / (1 + rrRatio);
  const rewardBarPct = 100 - riskBarPct;

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 md:p-6 space-y-5">
      <div>
        <h3 className="text-base font-semibold text-slate-100">
          Try It: Position Sizing, ATR Stop & R:R Sandbox
        </h3>
        <p className="text-xs text-slate-400 mt-1">
          Example stock priced at <span className="font-mono text-slate-200">₹1,000</span>.
          Move the sliders to see how Project X sizes every trade automatically.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 text-xs">
        <Slider
          label="Capital"
          valueLabel={inrWhole.format(capital)}
          min={50_000}
          max={500_000}
          step={25_000}
          value={capital}
          onChange={setCapital}
        />
        <Slider
          label="Risk / Trade"
          valueLabel={`${riskPct.toFixed(1)}%`}
          min={0.5}
          max={2.5}
          step={0.5}
          value={riskPct}
          onChange={setRiskPct}
        />
        <Slider
          label="ATR(14) Volatility"
          valueLabel={`₹${atr}`}
          min={10}
          max={60}
          step={5}
          value={atr}
          onChange={setAtr}
        />
        <Slider
          label="Stop Multiplier"
          valueLabel={`${atrMult.toFixed(1)}× ATR`}
          min={1.0}
          max={2.5}
          step={0.5}
          value={atrMult}
          onChange={setAtrMult}
        />
        <Slider
          label="R:R Target"
          valueLabel={`1 : ${rrRatio.toFixed(1)}`}
          min={1.5}
          max={3.5}
          step={0.5}
          value={rrRatio}
          onChange={setRrRatio}
        />
      </div>

      {/* Visual Risk vs Reward Bar */}
      <div className="space-y-1.5">
        <div className="flex justify-between text-xs font-mono">
          <span className="text-red-300">
            Risk 1R: −{inrWhole.format(actualRisk)} (Stop ₹{stopPrice.toFixed(0)})
          </span>
          <span className="text-emerald-300">
            Reward {rrRatio.toFixed(1)}R: +{inrWhole.format(potentialReward)} (Target ₹
            {targetPrice.toFixed(0)})
          </span>
        </div>
        <div className="h-3 w-full rounded-full overflow-hidden flex border border-slate-700/60">
          <div
            className="bg-red-500/80 h-full transition-all"
            style={{ width: `${riskBarPct}%` }}
          />
          <div
            className="bg-emerald-500/80 h-full transition-all"
            style={{ width: `${rewardBarPct}%` }}
          />
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs pt-1">
        <MiniStat
          label="Shares to Buy"
          value={`${shares} shares`}
          sub={`Invested: ${inrWhole.format(positionValue)}`}
        />
        <MiniStat
          label="Stop Distance"
          value={`₹${stopDistance.toFixed(0)} / share`}
          sub={`${((stopDistance / entry) * 100).toFixed(1)}% below entry`}
        />
        <MiniStat
          label="Est. CNC Fees"
          value={`~${inrWhole.format(estFees)}`}
          sub={
            actualRisk > 0
              ? `${((estFees / actualRisk) * 100).toFixed(1)}% of 1R risk`
              : "—"
          }
        />
        <MiniStat
          label="Break-Even Win Rate"
          value={`${breakEvenWinRate.toFixed(1)}%`}
          sub="Before taxes & slippage"
        />
      </div>
    </div>
  );
}

function Slider({
  label,
  valueLabel,
  min,
  max,
  step,
  value,
  onChange,
}: {
  label: string;
  valueLabel: string;
  min: number;
  max: number;
  step: number;
  value: number;
  onChange: (val: number) => void;
}) {
  return (
    <label className="space-y-1.5 block">
      <div className="flex items-center justify-between">
        <span className="text-slate-400">{label}</span>
        <span className="font-mono font-semibold text-slate-200">{valueLabel}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full accent-indigo-500 cursor-pointer"
      />
    </label>
  );
}

function MiniStat({
  label,
  value,
  sub,
}: {
  label: string;
  value: string;
  sub: string;
}) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
      <p className="text-[10px] uppercase tracking-wider text-slate-500">{label}</p>
      <p className="font-mono text-sm font-semibold text-slate-100 mt-0.5">{value}</p>
      <p className="text-[11px] text-slate-500 mt-0.5">{sub}</p>
    </div>
  );
}
