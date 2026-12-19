from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from engine.database import DB_PATH

def _get_readonly_conn() -> sqlite3.Connection:
    """Opens SQLite in strict read-only URI mode so the AI layer cannot mutate state."""
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def get_portfolio_summary() -> dict[str, Any]:
    """Returns verified aggregate metrics for closed trades and blocked shadow signals."""
    conn = _get_readonly_conn()
    try:
        closed = conn.execute(
            """
            SELECT
                COUNT(*) AS closed_trades,
                SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END) AS winning_trades,
                ROUND(COALESCE(SUM(net_pnl), 0), 2) AS total_net_pnl,
                ROUND(COALESCE(SUM(fees_paid), 0), 2) AS total_fees_paid
            FROM trades
            WHERE status = 'CLOSED';
            """
        ).fetchone()

        blocked = conn.execute(
            """
            SELECT COUNT(*) AS blocked_shadow_signals
            FROM trades
            WHERE status = 'BLOCKED_SHADOW';
            """
        ).fetchone()

        latest_state = conn.execute(
            """
            SELECT date, capital, consecutive_losses, is_locked_out, trades_taken_today
            FROM daily_state
            ORDER BY date DESC
            LIMIT 1;
            """
        ).fetchone()

        total_closed = int(closed["closed_trades"] or 0)
        wins = int(closed["winning_trades"] or 0)
        win_rate_pct = round((wins / total_closed) * 100, 1) if total_closed > 0 else 0.0

        return {
            "closed_trades": total_closed,
            "winning_trades": wins,
            "win_rate_pct": win_rate_pct,
            "total_net_pnl": float(closed["total_net_pnl"] or 0.0),
            "total_fees_paid": float(closed["total_fees_paid"] or 0.0),
            "blocked_shadow_signals": int(blocked["blocked_shadow_signals"] or 0),
            "latest_date": str(latest_state["date"]) if latest_state else None,
            "final_cash": float(latest_state["capital"]) if latest_state else 0.0,
            "consecutive_losses": int(latest_state["consecutive_losses"]) if latest_state else 0,
            "is_locked_out": bool(latest_state["is_locked_out"]) if latest_state else False,
            "trades_taken_today": int(latest_state["trades_taken_today"]) if latest_state else 0,
        }
    finally:
        conn.close()


def check_rule_violations() -> dict[str, Any]:
    """Programmatically checks deterministic CNC risk guardrails across the ledger."""
    conn = _get_readonly_conn()
    try:
        # Rule 1: Max 1 executed trade per day
        daily_cap_violations = [
            dict(row)
            for row in conn.execute(
                """
                SELECT signal_date, COUNT(*) AS trade_count
                FROM trades
                WHERE status IN ('OPEN', 'CLOSED')
                GROUP BY signal_date
                HAVING COUNT(*) > 1;
                """
            ).fetchall()
        ]

        # Rule 2: Stop-loss must always be strictly below entry price (long-only CNC)
        invalid_stops = [
            dict(row)
            for row in conn.execute(
                """
                SELECT id, symbol, signal_date, entry_price, stop_loss
                FROM trades
                WHERE status IN ('OPEN', 'CLOSED')
                  AND stop_loss >= entry_price;
                """
            ).fetchall()
        ]

        return {
            "daily_cap_violations": daily_cap_violations,
            "invalid_stop_violations": invalid_stops,
            "violation_count": len(daily_cap_violations) + len(invalid_stops),
        }
    finally:
        conn.close()