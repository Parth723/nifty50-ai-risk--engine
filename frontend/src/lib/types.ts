export type TradeStatusFilter = "ALL" | "CLOSED" | "OPEN" | "BLOCKED_SHADOW";

export type TradeRow = Record<string, unknown>;

export interface PortfolioSummary {
  closed_trades: number;
  winning_trades: number;
  win_rate_pct: number;
  total_net_pnl: number;
  total_fees_paid: number;
  blocked_shadow_signals: number;
  latest_date: string | null;
  final_cash: number;
  consecutive_losses: number;
  is_locked_out: boolean;
  trades_taken_today: number;
}

export interface RuleViolations {
  daily_cap_violations: Record<string, unknown>[];
  invalid_stop_violations: Record<string, unknown>[];
  violation_count: number;
}

export interface SummaryResponse {
  portfolio: PortfolioSummary;
  violations: RuleViolations;
}

export interface EngineRules {
  execution_mode: string;
  initial_capital: number;
  max_risk_pct: number;
  max_trades_per_day: number;
  max_consecutive_losses: number;
  atr_stop_multiplier: number;
  risk_reward_ratio: number;
  entry_logic: string;
}

export interface DataFreshness {
  total_candles: number;
  symbol_count: number;
  earliest_date: string | null;
  latest_date: string | null;
}

export interface DailyStatePoint {
  date: string;
  capital: number;
  consecutive_losses: number;
  is_locked_out: boolean;
  trades_taken_today: number;
}

export interface EngineConfig {
  rules: EngineRules;
  data_freshness: DataFreshness;
  latest_state: DailyStatePoint | null;
}

export interface DataRefreshResult {
  status: string;
  period: string;
  rows_processed: number;
  new_rows_added: number;
  previous_latest_date: string | null;
  latest_date: string | null;
  total_candles: number;
  symbol_count: number;
}

export interface SimulationDiff {
  closed_trades_delta: number;
  blocked_shadow_delta: number;
  net_pnl_delta: number;
  ending_capital_delta: number;
}

export interface SimulationRunResponse {
  status: string;
  result: Record<string, number | boolean>;
  portfolio: PortfolioSummary;
  violations: RuleViolations;
  diff: SimulationDiff;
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
  audit_type: string;
  model_name: string;
  latency_ms: number;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  violations_found: number;
  report: AuditReport | null;
}

export interface AuditRunResponse {
  report: AuditReport;
  grounding_passed: boolean;
  flagged_numbers: string[];
  compliance_passed: boolean;
  flagged_phrases: string[];
}

export type ReceiptBanner =
  | { kind: "refresh"; data: DataRefreshResult; timestamp: string }
  | { kind: "simulation"; diff: SimulationDiff; timestamp: string }
  | { kind: "audit"; data: AuditRunResponse; timestamp: string };
