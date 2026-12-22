type ValueTone = "pos" | "neg" | "neutral";

const VALUE_STYLES: Record<ValueTone, string> = {
  pos: "text-emerald-300",
  neg: "text-red-300",
  neutral: "text-slate-100",
};

interface KpiCardProps {
  label: string;
  value: string;
  sub?: string;
  tone?: ValueTone;
}

export function KpiCard({
  label,
  value,
  sub,
  tone = "neutral",
}: KpiCardProps) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
      <p className="text-xs text-slate-400">{label}</p>
      <p className={`text-xl font-semibold font-mono mt-1 ${VALUE_STYLES[tone]}`}>
        {value}
      </p>
      {sub && <p className="text-[11px] text-slate-500 mt-1">{sub}</p>}
    </div>
  );
}
