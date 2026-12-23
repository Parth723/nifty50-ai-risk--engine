from __future__ import annotations

import pytest
from pydantic import ValidationError

from ai.tools import get_portfolio_summary
from api.schemas import AuditRunResponse, PortfolioSummary, SimulationDiff
from tests.conftest import insert_daily_state


def test_portfolio_summary_schema_matches_tool_output(temp_db) -> None:
    insert_daily_state(temp_db, date="2026-10-10", capital=500_000.0)
    raw = get_portfolio_summary()
    model = PortfolioSummary(**raw)
    assert model.final_cash == 500_000.0
    assert model.is_locked_out is False


def test_portfolio_summary_rejects_renamed_key() -> None:
    bad_payload = {
        "closed_trades": 1,
        "winning_trades": 1,
        "win_rate_pct": 100.0,
        "total_net_pnl": 500.0,
        "total_fees_paid": 20.0,
        "blocked_shadow_signals": 0,
        "latest_date": "2026-10-10",
        "ending_capital": 500_500.0,  # wrong key (should be final_cash)
        "consecutive_losses": 0,
        "is_locked_out": False,
        "trades_taken_today": 1,
    }
    with pytest.raises(ValidationError):
        PortfolioSummary(**bad_payload)


def test_simulation_diff_requires_all_delta_fields() -> None:
    with pytest.raises(ValidationError):
        SimulationDiff(
            closed_trades_delta=2,
            net_pnl_delta=100.0,
        )


def test_audit_run_response_requires_compliance_fields() -> None:
    with pytest.raises(ValidationError):
        AuditRunResponse(
            report={
                "status": "PASS",
                "executive_summary": "Summary",
                "key_findings": [],
                "violations_detected": [],
                "recommended_next_action": "Monitor",
            },
            grounding_passed=True,
            flagged_numbers=[],
        )
