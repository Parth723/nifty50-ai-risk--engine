type StatTone = "pos" | "neg" | "warn" | "neutral";

const TONE_CLASSES: Record<StatTone, string> = {
  pos: "text-emerald-300",
  neg: "text-red-300",
  warn: "text-amber-300",
  neutral: "text-slate-100",
};

interface StatChipProps {
  label: string;
  value: string;
  tone?: StatTone;
}

export function StatChip({ label, value, tone = "neutral" }: StatChipProps) {
  return (
    <div className="flex items-baseline gap-1.5">
      <span className="text-xs text-slate-400">{label}:</span>
      <span className={`font-mono font-semibold ${TONE_CLASSES[tone]}`}>
        {value}
      </span>
    </div>
  );
}
