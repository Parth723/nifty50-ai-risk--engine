from __future__ import annotations

from pathlib import Path

from ai.tools import check_rule_violations, get_portfolio_summary
from tests.conftest import insert_daily_state, insert_trade


def test_portfolio_summary_empty_db(temp_db: Path) -> None:
    summary = get_portfolio_summary()
    assert summary["closed_trades"] == 0
    assert summary["winning_trades"] == 0
    assert summary["win_rate_pct"] == 0.0
    assert summary["total_net_pnl"] == 0.0
    assert summary["blocked_shadow_signals"] == 0
    assert summary["latest_date"] is None
    assert summary["is_locked_out"] is False


def test_portfolio_summary_aggregates_accurately(temp_db: Path) -> None:
    insert_trade(
        temp_db,
        symbol="TCS.NS",
        signal_date="2026-10-01",
        net_pnl=4000.0,
        fees_paid=120.5,
        status="CLOSED",
    )
    insert_trade(
        temp_db,
        symbol="INFY.NS",
        signal_date="2026-10-02",
        net_pnl=-1500.0,
        fees_paid=99.5,
        status="CLOSED",
    )
    insert_trade(
        temp_db,
        symbol="HDFCBANK.NS",
        signal_date="2026-10-03",
        quantity=0,
        exit_date=None,
        exit_price=None,
        fees_paid=0.0,
        net_pnl=0.0,
        status="BLOCKED_SHADOW",
        block_reason="3_LOSS_LOCKOUT",
    )
    insert_daily_state(
        temp_db,
        date="2026-10-03",
        capital=502_500.0,
        consecutive_losses=1,
        is_locked_out=0,
        trades_taken_today=0,
    )

    summary = get_portfolio_summary()
    assert summary["closed_trades"] == 2
    assert summary["winning_trades"] == 1
    assert summary["win_rate_pct"] == 50.0
    assert summary["total_net_pnl"] == 2500.0
    assert summary["total_fees_paid"] == 220.0
    assert summary["blocked_shadow_signals"] == 1
    assert summary["latest_date"] == "2026-10-03"
    assert summary["final_cash"] == 502_500.0


def test_rule_violations_clean_ledger(temp_db: Path) -> None:
    insert_trade(temp_db, signal_date="2026-10-01", entry_price=1000.0, stop_loss=960.0)
    insert_trade(temp_db, signal_date="2026-10-02", entry_price=500.0, stop_loss=480.0)
    insert_trade(
        temp_db,
        signal_date="2026-10-02",
        entry_price=500.0,
        stop_loss=510.0,  # ignored for BLOCKED_SHADOW
        status="BLOCKED_SHADOW",
    )

    violations = check_rule_violations()
    assert violations["violation_count"] == 0
    assert violations["daily_cap_violations"] == []
    assert violations["invalid_stop_violations"] == []


def test_rule_violations_detects_daily_cap_and_bad_stop(temp_db: Path) -> None:
    insert_trade(
        temp_db,
        symbol="A.NS",
        signal_date="2026-10-05",
        entry_price=100.0,
        stop_loss=95.0,
        status="CLOSED",
    )
    insert_trade(
        temp_db,
        symbol="B.NS",
        signal_date="2026-10-05",
        entry_price=200.0,
        stop_loss=205.0,  # invalid long-only CNC stop
        status="OPEN",
    )

    violations = check_rule_violations()
    assert violations["violation_count"] == 2
    assert len(violations["daily_cap_violations"]) == 1
    assert violations["daily_cap_violations"][0]["signal_date"] == "2026-10-05"
    assert len(violations["invalid_stop_violations"]) == 1
    assert violations["invalid_stop_violations"][0]["symbol"] == "B.NS"
