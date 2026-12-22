from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ai.tools import check_rule_violations, get_portfolio_summary
from api.deps import readonly_conn
from api.schemas import (
    DataRefreshResponse,
    PortfolioSummary,
    RuleViolations,
    SimulationDiff,
    SimulationRunResponse,
)
from engine.strategy import run_simulation
from providers.yfinance_loader import NIFTY_WATCHLIST, fetch_and_store_candles

router = APIRouter(prefix="/api", tags=["operations"])


@router.post("/simulation/run", response_model=SimulationRunResponse)
def trigger_simulation() -> SimulationRunResponse:
    """Runs the simulation and returns a typed before/after diff."""
    try:
        before = PortfolioSummary(**get_portfolio_summary())
        result = run_simulation()
        after = PortfolioSummary(**get_portfolio_summary())

        return SimulationRunResponse(
            status="completed",
            result=result,
            portfolio=after,
            violations=RuleViolations(**check_rule_violations()),
            diff=SimulationDiff(
                closed_trades_delta=after.closed_trades - before.closed_trades,
                blocked_shadow_delta=after.blocked_shadow_signals
                - before.blocked_shadow_signals,
                net_pnl_delta=round(after.total_net_pnl - before.total_net_pnl, 2),
                ending_capital_delta=round(after.final_cash - before.final_cash, 2),
            ),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/data/refresh", response_model=DataRefreshResponse)
def refresh_market_data(
    period: str = Query("1mo", description="yfinance lookback period, e.g. 5d, 1mo, 2y"),
) -> DataRefreshResponse:
    """Fetches fresh Nifty 50 OHLCV candles via yfinance and reports exact freshness delta."""
    try:
        with readonly_conn() as conn:
            before = conn.execute(
                "SELECT COUNT(*) AS cnt, MAX(date) AS latest_date FROM candles;"
            ).fetchone()
            before_count = before["cnt"] if before else 0
            before_latest = before["latest_date"] if before else None

        rows_processed = fetch_and_store_candles(symbols=NIFTY_WATCHLIST, period=period)

        with readonly_conn() as conn:
            after = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_candles,
                    COUNT(DISTINCT symbol) AS symbol_count,
                    MAX(date) AS latest_date
                FROM candles;
                """
            ).fetchone()
            after_count = after["total_candles"] if after else 0
            after_latest = after["latest_date"] if after else None
            symbol_count = after["symbol_count"] if after else 0

        return DataRefreshResponse(
            status="completed",
            period=period,
            rows_processed=rows_processed,
            new_rows_added=max(0, after_count - before_count),
            previous_latest_date=before_latest,
            latest_date=after_latest,
            total_candles=after_count,
            symbol_count=symbol_count,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
