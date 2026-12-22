type Tone = "emerald" | "amber" | "red" | "indigo" | "slate";

const TONE_STYLES: Record<Tone, string> = {
  emerald: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  amber: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  red: "bg-red-500/15 text-red-300 border-red-500/30",
  indigo: "bg-indigo-500/15 text-indigo-300 border-indigo-500/30",
  slate: "bg-slate-700/80 text-slate-200 border-slate-600/50",
};

interface StatusBadgeProps {
  label: string;
  tone?: Tone;
  pill?: boolean;
}

export function StatusBadge({
  label,
  tone = "slate",
  pill = false,
}: StatusBadgeProps) {
  return (
    <span
      className={`px-2.5 py-0.5 border text-[11px] font-semibold tracking-wide ${
        pill ? "rounded-full" : "rounded"
      } ${TONE_STYLES[tone]}`}
    >
      {label}
    </span>
  );
}
