from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Query

from ai.tools import check_rule_violations, get_portfolio_summary
from api.deps import readonly_conn
from api.schemas import (
    DailyStatePoint,
    PortfolioSummary,
    RuleViolations,
    SummaryResponse,
)

router = APIRouter(prefix="/api", tags=["portfolio"])


@router.get("/summary", response_model=SummaryResponse)
def read_summary() -> SummaryResponse:
    return SummaryResponse(
        portfolio=PortfolioSummary(**get_portfolio_summary()),
        violations=RuleViolations(**check_rule_violations()),
    )


@router.get("/trades")
def read_trades(
    status: Literal["ALL", "CLOSED", "OPEN", "BLOCKED_SHADOW"] = Query("ALL"),
    limit: int = Query(100, ge=1, le=500),
) -> list[dict]:
    with readonly_conn() as conn:
        if status == "ALL":
            rows = conn.execute(
                """
                SELECT * FROM trades
                ORDER BY signal_date DESC, id DESC
                LIMIT ?;
                """,
                (limit,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM trades
                WHERE status = ?
                ORDER BY signal_date DESC, id DESC
                LIMIT ?;
                """,
                (status, limit),
            ).fetchall()
    return [dict(row) for row in rows]


@router.get("/daily-state", response_model=list[DailyStatePoint])
def read_daily_state(limit: int = Query(60, ge=1, le=500)) -> list[DailyStatePoint]:
    with readonly_conn() as conn:
        rows = conn.execute(
            """
            SELECT date, capital, consecutive_losses, is_locked_out, trades_taken_today
            FROM daily_state
            ORDER BY date DESC
            LIMIT ?;
            """,
            (limit,),
        ).fetchall()
    return [DailyStatePoint(**dict(row)) for row in rows]
