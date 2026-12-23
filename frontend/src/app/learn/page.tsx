import Link from "next/link";
import { TopNav } from "@/components/layout/TopNav";
import { CandlePatternsGuide } from "@/components/learn/CandlePatternsGuide";
import { InteractiveRRCalculator } from "@/components/learn/InteractiveRRCalculator";

const CORE_CONCEPTS = [
  {
    tag: "TREND GPS",
    title: "EMA-20 & EMA-50 (Exponential Moving Averages)",
    body: "An average of the last 20 or 50 daily closing prices, giving more weight to recent days. When a stock stays above EMA-50 (medium uptrend) and briefly dips down to touch EMA-20, that's a pullback — buying a dip in an uptrend instead of chasing a spike.",
    rule: "Our entry rule: close > EMA-50, low <= EMA-20, close >= EMA-20",
  },
  {
    tag: "VOLATILITY RULER",
    title: "ATR(14) — Average True Range",
    body: "Measures how many rupees a stock normally swings per day over the last 14 sessions. A calm stock might move ₹15/day; a wild stock might move ₹80/day. A fixed '5% stop-loss' fails both. Setting the stop at 1.5 × ATR adapts to each stock's natural breathing room.",
    rule: "Stop-loss = Entry − (1.5 × ATR-14)",
  },
  {
    tag: "MATH EDGE",
    title: "R:R — Risk-to-Reward Ratio",
    body: "Compares how much you stand to lose (1R) against what you aim to gain. At 1:2 R:R, you risk ₹1,000 to target ₹2,000. That means you don't need to be right most of the time — even winning 4 out of 10 trades (+₹8,000 vs −₹6,000) is profitable before fees.",
    rule: "Our target floor: 2.0R (break-even ≈ 33.3% before fees)",
  },
  {
    tag: "SURVIVAL RULE",
    title: "1% Position Sizing",
    body: "Instead of picking a random share count, we decide the maximum rupee loss first (1% of capital = ₹1,000 on ₹1L). Then we divide ₹1,000 by the stop distance per share. A streak of 5 losses only cuts you down ~5%, not 50%.",
    rule: "Qty = min(floor(1% of Cash / Risk per share), floor(Cash / Entry))",
  },
];

const GUARDRAILS = [
  {
    title: "Zero-Leverage CNC Only",
    why: "Cash-and-Carry delivery means you only spend money you actually own. No borrowed margin, no sudden broker liquidation.",
  },
  {
    title: "1 Trade Per Day Cap",
    why: "Forces ranking: if 4 stocks trigger on the same day, Project X picks the highest-scored setup and logs the rest as BLOCKED_SHADOW.",
  },
  {
    title: "3 Losses → 3-Day Lockout",
    why: "Losing streaks happen in choppy markets. After 3 straight losses, the engine pauses new entries for 3 trading days while still logging shadow signals so you can see what you avoided.",
  },
  {
    title: "Stop-Before-Target Rule",
    why: "In historical daily candles, if both the stop-loss and target sit inside the same day's high/low, we conservatively assume the stop hit first. No fake rosy backtests.",
  },
];

const GLOSSARY = [
  { term: "OHLCV", def: "Open, High, Low, Close, Volume — the 5 exact numbers recorded for every daily candle." },
  { term: "Swing Trading", def: "Holding a stock for several days to a few weeks to catch one price wave, unlike intraday (minutes/hours) or long-term investing (years)." },
  { term: "Slippage", def: "The tiny gap between the price you wanted and the price your order actually fills at. We model 0.05% slippage per leg." },
  { term: "Drawdown", def: "How far your equity dropped from its highest peak so far. Measures the worst pain you had to sit through." },
  { term: "Mark-to-Market Equity", def: "Your remaining cash PLUS the current market value of any open stocks — your true total account value." },
  { term: "BLOCKED_SHADOW", def: "A valid signal that our safety rules refused to take. Saved to the ledger anyway so we can audit whether the rule helped." },
  { term: "Support / Resistance", def: "Price zones where a stock repeatedly stopped falling (support floor) or struggled to break higher (resistance ceiling)." },
  { term: "Win Rate", def: "Percentage of closed trades that ended in net profit after taxes and slippage." },
];

export default function LearnPage() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-5 md:p-8 lg:p-10">
      <div className="max-w-6xl mx-auto space-y-10">
        {/* Header */}
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-5">
          <TopNav />
          <Link
            href="/"
            className="text-xs px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-300 transition"
          >
            ← Back to Dashboard
          </Link>
        </header>

        {/* Intro */}
        <section className="space-y-3 max-w-3xl">
          <p className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
            Beginner&apos;s Guide
          </p>
          <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
            How Project X Trades, Manages Risk, and Audits AI
          </h1>
          <p className="text-sm text-slate-400 leading-relaxed">
            New to trading? This page explains every metric, chart rule, and safety switch
            inside Project X in plain English — using real numbers from our ₹1,00,000
            Nifty 50 paper-trading sandbox.
          </p>
        </section>

        {/* 1. Core Building Blocks */}
        <section className="space-y-4">
          <h2 className="text-lg font-medium">1. The Four Core Concepts</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {CORE_CONCEPTS.map((item) => (
              <div
                key={item.title}
                className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 space-y-2.5"
              >
                <span className="inline-block text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                  {item.tag}
                </span>
                <h3 className="text-base font-medium text-slate-100">{item.title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed">{item.body}</p>
                <p className="text-xs font-mono text-emerald-300/90 pt-2 border-t border-slate-800/80">
                  {item.rule}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* 2. Interactive Calculator */}
        <section className="space-y-4">
          <h2 className="text-lg font-medium">2. Interactive ATR & Risk-to-Reward Sandbox</h2>
          <InteractiveRRCalculator />
        </section>

        {/* 3. Hidden Cost: Taxes & Fees */}
        <section className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5 md:p-6 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-medium text-amber-200">
              3. Why Taxes Matter (Real Lesson from Our Simulation)
            </h2>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
              ~0.22% round-trip CNC cost
            </span>
          </div>
          <p className="text-sm text-slate-300 leading-relaxed">
            In India, buying and selling CNC delivery shares triggers statutory charges —
            <strong> STT (0.1% buy + 0.1% sell)</strong>, <strong>Stamp Duty (0.015% buy)</strong>,
            exchange/SEBI fees, and <strong>18% GST</strong> — even at ₹0 brokerage.
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs pt-1">
            <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3.5">
              <p className="text-slate-400">Gross Profit (before fees)</p>
              <p className="font-mono text-lg font-semibold text-emerald-300 mt-1">+₹7,965</p>
              <p className="text-slate-500 mt-0.5">111 trades over 22 months</p>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3.5">
              <p className="text-slate-400">Statutory Fees Paid</p>
              <p className="font-mono text-lg font-semibold text-amber-300 mt-1">−₹4,853</p>
              <p className="text-slate-500 mt-0.5">60.9% of gross profit eaten</p>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3.5">
              <p className="text-slate-400">Net Take-Home Profit</p>
              <p className="font-mono text-lg font-semibold text-slate-100 mt-1">+₹3,112</p>
              <p className="text-slate-500 mt-0.5">Why honest fee modeling matters</p>
            </div>
          </div>
        </section>

        {/* 4. Guardrails */}
        <section className="space-y-4">
          <h2 className="text-lg font-medium">4. Why Each Safety Guardrail Exists</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {GUARDRAILS.map((g) => (
              <div
                key={g.title}
                className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-1.5"
              >
                <h3 className="text-sm font-semibold text-slate-100">{g.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{g.why}</p>
              </div>
            ))}
          </div>
        </section>

        {/* 5. Candlestick Patterns */}
        <section className="space-y-4">
          <div>
            <h2 className="text-lg font-medium">5. Candlestick Patterns (Used in Our Setup Scorecard)</h2>
            <p className="text-xs text-slate-400 mt-1">
              Each daily candle shows the opening price, closing price (thick body), and
              highest/lowest wicks. Green means buyers closed higher than the open; red means lower.
            </p>
          </div>
          <CandlePatternsGuide />
          <p className="text-xs text-slate-400 rounded-lg border border-slate-800 bg-slate-900/40 p-3.5">
            <strong className="text-slate-200">Honest note:</strong> Project X scores every
            candidate out of 8 using trend, support reactions, candle pattern, volume, and room
            to run — and uses that score to rank same-day setups. Always test heuristics against
            real data: in our 22-month 10-stock sample, lower-scoring quiet pullbacks actually
            outperformed textbook high-scoring ones!
          </p>
        </section>

        {/* 6. How Our AI Works */}
        <section className="space-y-4">
          <h2 className="text-lg font-medium">6. How the AI Auditor Stays Honest</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
              <span className="font-mono text-indigo-300">STEP 1 · VERIFIED DATA</span>
              <h3 className="text-sm font-medium text-slate-100">Read-Only SQLite Tools</h3>
              <p className="text-slate-400 leading-relaxed">
                Python calculates exact win rate, P&amp;L, fees, and violations from SQLite in{" "}
                <code className="text-slate-300">?mode=ro</code>. The AI never does math or edits trades.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
              <span className="font-mono text-indigo-300">STEP 2 · STRUCTURED SUMMARY</span>
              <h3 className="text-sm font-medium text-slate-100">Gemini (temp = 0.0)</h3>
              <p className="text-slate-400 leading-relaxed">
                Gemini turns those verified numbers into a strict JSON report (verdict, findings,
                next action) and logs latency/tokens in <code className="text-slate-300">llm_traces</code>.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
              <span className="font-mono text-indigo-300">STEP 3 · TWO-LAYER CHECK</span>
              <h3 className="text-sm font-medium text-slate-100">Grounding + Compliance</h3>
              <p className="text-slate-400 leading-relaxed">
                Code re-scans the AI text to flag any invented numbers AND any banned advisory words
                like <em>buy</em>, <em>sell</em>, <em>hold</em>, or <em>guaranteed</em>.
              </p>
            </div>
          </div>
        </section>

        {/* 7. Quick Glossary */}
        <section className="space-y-4">
          <h2 className="text-lg font-medium">7. Quick Glossary</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {GLOSSARY.map((item) => (
              <div
                key={item.term}
                className="rounded-lg border border-slate-800/80 bg-slate-900/40 px-4 py-3"
              >
                <span className="font-mono text-xs font-semibold text-indigo-300">
                  {item.term}
                </span>
                <p className="text-xs text-slate-400 mt-1 leading-relaxed">{item.def}</p>
              </div>
            ))}
          </div>
        </section>

        <footer className="border-t border-slate-800/80 pt-4 text-center text-[11px] text-slate-500">
          Project X · Educational paper-trading simulator only — not financial advice.
        </footer>
      </div>
    </main>
  );
}
