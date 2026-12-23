from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from ai.auditor import TradeAuditReport


class HealthResponse(BaseModel):
    status: str


class EngineRules(BaseModel):
    execution_mode: str
    initial_capital: float
    max_risk_pct: float
    max_trades_per_day: int
    max_consecutive_losses: int
    atr_stop_multiplier: float
    risk_reward_ratio: float
    entry_logic: str


class DataFreshness(BaseModel):
    total_candles: int = 0
    symbol_count: int = 0
    earliest_date: str | None = None
    latest_date: str | None = None


class DailyStatePoint(BaseModel):
    date: str
    capital: float
    consecutive_losses: int
    is_locked_out: bool
    trades_taken_today: int


class ConfigResponse(BaseModel):
    rules: EngineRules
    data_freshness: DataFreshness
    latest_state: DailyStatePoint | None = None


class PortfolioSummary(BaseModel):
    closed_trades: int
    winning_trades: int
    win_rate_pct: float
    total_net_pnl: float
    total_fees_paid: float
    blocked_shadow_signals: int
    latest_date: str | None = None
    final_cash: float
    consecutive_losses: int
    is_locked_out: bool
    trades_taken_today: int


class RuleViolations(BaseModel):
    daily_cap_violations: list[dict[str, Any]]
    invalid_stop_violations: list[dict[str, Any]]
    violation_count: int


class SummaryResponse(BaseModel):
    portfolio: PortfolioSummary
    violations: RuleViolations


class AuditRecord(BaseModel):
    id: int
    timestamp: str
    audit_type: str
    model_name: str
    latency_ms: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    violations_found: int
    raw_json: str
    report: dict[str, Any] | None = None


class AuditRunResponse(BaseModel):
    report: TradeAuditReport
    grounding_passed: bool
    flagged_numbers: list[str]
    compliance_passed: bool
    flagged_phrases: list[str]


class SimulationDiff(BaseModel):
    closed_trades_delta: int
    blocked_shadow_delta: int
    net_pnl_delta: float
    ending_capital_delta: float


class SimulationRunResponse(BaseModel):
    status: str
    result: dict[str, float | int | bool]
    portfolio: PortfolioSummary
    violations: RuleViolations
    diff: SimulationDiff


class DataRefreshResponse(BaseModel):
    status: str
    period: str
    rows_processed: int
    new_rows_added: int
    previous_latest_date: str | None = None
    latest_date: str | None = None
    total_candles: int
    symbol_count: int
