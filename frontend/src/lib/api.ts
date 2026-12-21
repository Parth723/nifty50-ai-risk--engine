export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export interface PortfolioSummary {
  closed_trades: number;
  winning_trades: number;
  win_rate_pct: number;
  total_net_pnl: number;
  total_fees_paid: number;
  blocked_shadow_signals: number;
  latest_date: string;
  final_cash: number;
  consecutive_losses: number;
  is_locked_out: boolean;
  trades_taken_today: number;
}

export interface RuleViolations {
  daily_cap_violations: unknown[];
  invalid_stop_violations: unknown[];
  violation_count: number;
}

export interface SummaryResponse {
  portfolio: PortfolioSummary;
  violations: RuleViolations;
}

export interface AuditReport {
  status: "PASS" | "VIOLATION";
  executive_summary: string;
  key_findings: string[];
  violations_detected: string[];
  recommended_next_action: string;
}

export interface AuditRecord {
  id: number;
  timestamp: string;
  model_name: string;
  latency_ms: number;
  violations_found: number;
  report: AuditReport | null;
}

export async function fetchSummary(): Promise<SummaryResponse> {
  const res = await fetch(`${API_BASE}/api/summary`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Summary fetch failed: ${res.status}`);
  return res.json();
}

export async function fetchTrades(
  status: "ALL" | "CLOSED" | "OPEN" | "BLOCKED_SHADOW" = "CLOSED",
  limit = 50
): Promise<Record<string, unknown>[]> {
  const res = await fetch(
    `${API_BASE}/api/trades?status=${status}&limit=${limit}`,
    { cache: "no-store" }
  );
  if (!res.ok) throw new Error(`Trades fetch failed: ${res.status}`);
  return res.json();
}

export async function fetchAudits(limit = 5): Promise<AuditRecord[]> {
  const res = await fetch(`${API_BASE}/api/audits?limit=${limit}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Audits fetch failed: ${res.status}`);
  return res.json();
}

export async function runNewAudit() {
  const res = await fetch(`${API_BASE}/api/audits/run`, { method: "POST" });
  if (!res.ok) throw new Error(`Audit run failed: ${res.status}`);
  return res.json();
}