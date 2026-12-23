interface PatternItem {
  name: string;
  bias: "Bullish" | "Bearish" | "Neutral";
  meaning: string;
  svg: "marubozu" | "hammer" | "shooting_star" | "doji" | "inside_bar" | "engulfing";
}

const PATTERNS: PatternItem[] = [
  {
    name: "Bullish Marubozu",
    bias: "Bullish",
    meaning: "Long green body, tiny wicks. Buyers stayed in control from open to close.",
    svg: "marubozu",
  },
  {
    name: "Hammer",
    bias: "Bullish",
    meaning: "Small body near the top, long lower wick. Sellers pushed down, buyers fought back.",
    svg: "hammer",
  },
  {
    name: "Shooting Star",
    bias: "Bearish",
    meaning: "Small body near the bottom, long upper wick. Price spiked up and got rejected.",
    svg: "shooting_star",
  },
  {
    name: "Doji",
    bias: "Neutral",
    meaning: "Open and close nearly equal with wicks both ways. Neither side won — indecision.",
    svg: "doji",
  },
  {
    name: "Inside Bar",
    bias: "Neutral",
    meaning: "Today's high and low stay inside yesterday's range. Pause before the next move.",
    svg: "inside_bar",
  },
  {
    name: "Bullish Engulfing",
    bias: "Bullish",
    meaning: "A strong green candle fully covers yesterday's red body — momentum shifting up.",
    svg: "engulfing",
  },
];

const BIAS_CLASS: Record<PatternItem["bias"], string> = {
  Bullish: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  Bearish: "bg-red-500/15 text-red-300 border-red-500/30",
  Neutral: "bg-amber-500/15 text-amber-300 border-amber-500/30",
};

export function CandlePatternsGuide() {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
      {PATTERNS.map((p) => (
        <div
          key={p.name}
          className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 flex items-start gap-3.5"
        >
          <div className="shrink-0 h-16 w-12 rounded-lg bg-slate-950/80 border border-slate-800 flex items-center justify-center">
            <CandleDiagram kind={p.svg} />
          </div>
          <div className="space-y-1.5 min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h4 className="text-sm font-medium text-slate-100">{p.name}</h4>
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] font-semibold border ${BIAS_CLASS[p.bias]}`}
              >
                {p.bias}
              </span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">{p.meaning}</p>
          </div>
        </div>
      ))}
    </div>
  );
}

function CandleDiagram({ kind }: { kind: PatternItem["svg"] }) {
  switch (kind) {
    case "marubozu":
      return (
        <svg viewBox="0 0 40 56" className="h-12 w-9" aria-hidden="true">
          <line x1="20" y1="5" x2="20" y2="51" stroke="#34d399" strokeWidth="2" />
          <rect x="12" y="7" width="16" height="42" rx="1.5" fill="#10b981" />
        </svg>
      );
    case "hammer":
      return (
        <svg viewBox="0 0 40 56" className="h-12 w-9" aria-hidden="true">
          <line x1="20" y1="8" x2="20" y2="50" stroke="#34d399" strokeWidth="2" />
          <rect x="12" y="10" width="16" height="11" rx="1.5" fill="#10b981" />
        </svg>
      );
    case "shooting_star":
      return (
        <svg viewBox="0 0 40 56" className="h-12 w-9" aria-hidden="true">
          <line x1="20" y1="6" x2="20" y2="48" stroke="#f87171" strokeWidth="2" />
          <rect x="12" y="35" width="16" height="11" rx="1.5" fill="#ef4444" />
        </svg>
      );
    case "doji":
      return (
        <svg viewBox="0 0 40 56" className="h-12 w-9" aria-hidden="true">
          <line x1="20" y1="6" x2="20" y2="50" stroke="#fbbf24" strokeWidth="2" />
          <rect x="11" y="27" width="18" height="3" rx="1" fill="#f59e0b" />
        </svg>
      );
    case "inside_bar":
      return (
        <svg viewBox="0 0 40 56" className="h-12 w-9" aria-hidden="true">
          <line x1="12" y1="6" x2="12" y2="50" stroke="#94a3b8" strokeWidth="1.5" />
          <rect x="7" y="11" width="10" height="34" rx="1.5" fill="#475569" />
          <line x1="27" y1="16" x2="27" y2="40" stroke="#fbbf24" strokeWidth="1.5" />
          <rect x="22" y="22" width="10" height="12" rx="1.5" fill="#f59e0b" />
        </svg>
      );
    case "engulfing":
      return (
        <svg viewBox="0 0 40 56" className="h-12 w-9" aria-hidden="true">
          <line x1="12" y1="15" x2="12" y2="42" stroke="#f87171" strokeWidth="1.5" />
          <rect x="8" y="20" width="8" height="16" rx="1" fill="#ef4444" />
          <line x1="27" y1="7" x2="27" y2="49" stroke="#34d399" strokeWidth="1.5" />
          <rect x="20" y="12" width="14" height="31" rx="1.5" fill="#10b981" />
        </svg>
      );
  }
}
