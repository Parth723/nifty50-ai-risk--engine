from __future__ import annotations

from fastapi import APIRouter

from api.deps import readonly_conn
from api.schemas import ConfigResponse, DailyStatePoint, DataFreshness, EngineRules
from engine.strategy import (
    ATR_STOP_MULTIPLIER,
    INITIAL_CAPITAL,
    MAX_CONSECUTIVE_LOSSES,
    MAX_RISK_PCT,
    MAX_TRADES_PER_DAY,
    RISK_REWARD_RATIO,
)

router = APIRouter(prefix="/api", tags=["config"])


@router.get("/config", response_model=ConfigResponse)
def read_config() -> ConfigResponse:
    """Returns active risk guardrails and live SQLite candle/state freshness."""
    with readonly_conn() as conn:
        candle_stats = conn.execute(
            """
            SELECT
                COUNT(*) AS total_candles,
                COUNT(DISTINCT symbol) AS symbol_count,
                MIN(date) AS earliest_date,
                MAX(date) AS latest_date
            FROM candles;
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

    return ConfigResponse(
        rules=EngineRules(
            execution_mode="CNC_ZERO_LEVERAGE",
            initial_capital=INITIAL_CAPITAL,
            max_risk_pct=MAX_RISK_PCT,
            max_trades_per_day=MAX_TRADES_PER_DAY,
            max_consecutive_losses=MAX_CONSECUTIVE_LOSSES,
            atr_stop_multiplier=ATR_STOP_MULTIPLIER,
            risk_reward_ratio=RISK_REWARD_RATIO,
            entry_logic="Bullish pullback: close > ema_50, low <= ema_20, close >= ema_20",
        ),
        data_freshness=DataFreshness(**dict(candle_stats)) if candle_stats else DataFreshness(),
        latest_state=DailyStatePoint(**dict(latest_state)) if latest_state else None,
    )
