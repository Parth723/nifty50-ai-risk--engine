from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import pandas as pd

ConditionStatus = Literal["MET", "PARTIAL", "NOT_MET"]
GateStatus = Literal["YES", "PARTIAL", "NO"]
Verdict = Literal[
    "STRONG_BULLISH_SETUP",
    "WATCH_FOR_BREAKOUT",
    "RETEST_OPPORTUNITY",
    "PULLBACK_TO_SUPPORT",
    "NEUTRAL_SIDEWAYS",
    "WEAK_STRUCTURE",
    "BREAKDOWN_RISK",
    "NEEDS_MORE_CONFIRMATION",
]

BULLISH_PATTERNS = {
    "Bullish Marubozu",
    "Bullish Engulfing",
    "Hammer",
    "Bullish Pin Bar",
    "Large Bullish Candle",
}


@dataclass(frozen=True)
class CandleSignal:
    pattern: str
    is_bullish: bool
    summary: str


@dataclass(frozen=True)
class SetupEvaluation:
    score: float
    gates_passed: int
    verdict: Verdict
    candle_signal: CandleSignal
    trend: str
    volume_ratio: float | None
    support_level: float | None
    support_reactions: int
    resistance_level: float | None
    target_2: float | None
    rr_to_resistance: float | None
    conditions: dict[str, ConditionStatus] = field(default_factory=dict)
    gates: dict[str, GateStatus] = field(default_factory=dict)


def classify_last_candle(
    current: pd.Series, previous: pd.Series | None = None
) -> CandleSignal:
    """Deterministically classifies the rightmost daily candle from exact OHLC values."""
    o = float(current["open"])
    h = float(current["high"])
    l = float(current["low"])
    c = float(current["close"])

    total_range = max(h - l, 0.0)
    body = abs(c - o)
    upper_wick = h - max(o, c)
    lower_wick = min(o, c) - l
    bullish = c > o
    bearish = c < o

    if total_range <= 1e-9:
        return CandleSignal("Flat Bar", False, "No intraday range — neutral flat session.")

    body_ratio = body / total_range
    upper_ratio = upper_wick / total_range
    lower_ratio = lower_wick / total_range

    # 1. Two-candle patterns (checked first when previous candle is available)
    if previous is not None:
        po = float(previous["open"])
        ph = float(previous["high"])
        pl = float(previous["low"])
        pc = float(previous["close"])

        if h <= ph and l >= pl:
            return CandleSignal(
                "Inside Bar",
                False,
                "Inside Bar — compression within prior session range before potential expansion.",
            )
        if bullish and pc < po and o <= pc and c >= po:
            return CandleSignal(
                "Bullish Engulfing",
                True,
                "Bullish Engulfing — buyers engulfed the prior bearish body near support.",
            )
        if bearish and pc > po and o >= pc and c <= po:
            return CandleSignal(
                "Bearish Engulfing",
                False,
                "Bearish Engulfing — sellers engulfed the prior bullish body near resistance.",
            )

    # 2. Single-candle patterns (check directional rejection wicks BEFORE Doji)
    if body_ratio >= 0.8 and upper_ratio <= 0.12 and lower_ratio <= 0.12:
        if bullish:
            return CandleSignal(
                "Bullish Marubozu",
                True,
                "Bullish Marubozu — strong buying conviction across the entire session.",
            )
        return CandleSignal(
            "Bearish Marubozu",
            False,
            "Bearish Marubozu — strong selling conviction across the entire session.",
        )

    effective_body = max(body, total_range * 0.02)
    if lower_wick >= 2.0 * effective_body and upper_wick <= 0.15 * total_range and body_ratio <= 0.35:
        pattern = "Hammer" if bullish or c >= (l + 0.65 * total_range) else "Bullish Pin Bar"
        return CandleSignal(
            pattern,
            True,
            f"{pattern} — buyers rejected lower prices aggressively; support appears to be holding.",
        )

    if upper_wick >= 2.0 * effective_body and lower_wick <= 0.15 * total_range and body_ratio <= 0.35:
        return CandleSignal(
            "Shooting Star",
            False,
            "Shooting Star — sellers rejected higher prices; caution near overhead resistance.",
        )

    if body_ratio <= 0.1 and upper_ratio >= 0.2 and lower_ratio >= 0.2:
        return CandleSignal(
            "Doji",
            False,
            "Doji — open and close nearly equal; market indecision, wait for next close.",
        )

    if body_ratio <= 0.3 and upper_ratio >= 0.25 and lower_ratio >= 0.25:
        return CandleSignal(
            "Spinning Top",
            False,
            "Spinning Top — mild indecision with balanced wicks on both sides.",
        )

    if body_ratio >= 0.6:
        if bullish:
            return CandleSignal(
                "Large Bullish Candle",
                True,
                "Large bullish candle with short wicks — buyers dominated into the close.",
            )
        return CandleSignal(
            "Large Bearish Candle",
            False,
            "Large bearish candle with short wicks — sellers dominated into the close.",
        )

    direction = "bullish" if bullish else "bearish" if bearish else "neutral"
    return CandleSignal(
        f"Standard {direction.title()} Candle",
        bullish,
        f"Standard {direction} session without a textbook reversal or expansion signature.",
    )


def _find_swing_points(
    df: pd.DataFrame, window: int = 2
) -> tuple[list[float], list[float]]:
    highs = df["high"].tolist()
    lows = df["low"].tolist()
    swing_highs: list[float] = []
    swing_lows: list[float] = []

    for i in range(window, len(df) - window):
        local_high = highs[i]
        local_low = lows[i]
        if local_high == max(highs[i - window : i + window + 1]):
            swing_highs.append(float(local_high))
        if local_low == min(lows[i - window : i + window + 1]):
            swing_lows.append(float(local_low))

    return swing_highs, swing_lows


def _count_zone_reactions(values: list[float], level: float, tol_pct: float = 0.015) -> int:
    if level <= 0:
        return 0
    return sum(1 for v in values if abs(v - level) / level <= tol_pct)


def evaluate_setup(
    history_df: pd.DataFrame,
    entry_price: float,
    stop_loss: float,
    min_rr: float = 2.0,
) -> SetupEvaluation:
    """
    Scores a candidate setup deterministically on an 8-point rubric + 4 entry gates
    using only historical OHLCV data up to and including the signal candle.
    """
    window = history_df.tail(60).reset_index(drop=True)
    current = window.iloc[-1]
    previous = window.iloc[-2] if len(window) >= 2 else None

    candle_signal = classify_last_candle(current, previous)
    close = float(current["close"])
    low = float(current["low"])
    ema_20 = float(current["ema_20"]) if pd.notna(current.get("ema_20")) else close
    ema_50 = float(current["ema_50"]) if pd.notna(current.get("ema_50")) else close

    swing_highs, swing_lows = _find_swing_points(window, window=2)
    recent_highs = swing_highs[-3:]
    recent_lows = swing_lows[-3:]

    hh = len(recent_highs) >= 2 and all(
        recent_highs[i] > recent_highs[i - 1] for i in range(1, len(recent_highs))
    )
    hl = len(recent_lows) >= 2 and all(
        recent_lows[i] > recent_lows[i - 1] for i in range(1, len(recent_lows))
    )
    lh = len(recent_highs) >= 2 and all(
        recent_highs[i] < recent_highs[i - 1] for i in range(1, len(recent_highs))
    )
    ll = len(recent_lows) >= 2 and all(
        recent_lows[i] < recent_lows[i - 1] for i in range(1, len(recent_lows))
    )

    if hh and hl:
        trend = "Uptrend"
        cond_trend: ConditionStatus = "MET"
    elif lh and ll:
        trend = "Downtrend"
        cond_trend = "NOT_MET"
    elif close > ema_50 and ema_20 >= ema_50:
        trend = "Developing Uptrend"
        cond_trend = "PARTIAL"
    else:
        trend = "Sideways / Mixed"
        cond_trend = "NOT_MET"

    # Support zone anchored near EMA-20 or nearest swing low below price
    support_candidates = [lvl for lvl in swing_lows if lvl <= close * 1.005]
    support_level = max(support_candidates) if support_candidates else round(ema_20, 2)
    prior_lows = window["low"].iloc[:-1].tolist()
    support_reactions = _count_zone_reactions(prior_lows, support_level, tol_pct=0.015)

    # Distance from support / EMA-20
    dist_to_support_pct = abs(low - support_level) / close if close > 0 else 1.0
    dist_to_ema20_pct = abs(low - ema_20) / close if close > 0 else 1.0
    best_dist = min(dist_to_support_pct, dist_to_ema20_pct)
    if best_dist <= 0.015:
        cond_near_support: ConditionStatus = "MET"
    elif best_dist <= 0.03:
        cond_near_support = "PARTIAL"
    else:
        cond_near_support = "NOT_MET"

    # Support reaction count (>= 2 prior touches)
    if support_reactions >= 2:
        cond_reactions: ConditionStatus = "MET"
    elif support_reactions == 1:
        cond_reactions = "PARTIAL"
    else:
        cond_reactions = "NOT_MET"

    # Bullish candle signal
    if candle_signal.pattern in BULLISH_PATTERNS:
        cond_candle: ConditionStatus = "MET"
    elif candle_signal.is_bullish:
        cond_candle = "PARTIAL"
    else:
        cond_candle = "NOT_MET"

    # Overhead resistance targets (T1, T2)
    above_highs = sorted({round(h, 2) for h in swing_highs if h > entry_price * 1.005})
    risk_per_share = entry_price - stop_loss
    resistance_level = above_highs[0] if above_highs else None
    target_2 = above_highs[1] if len(above_highs) >= 2 else (
        round(entry_price + 3.0 * risk_per_share, 2) if risk_per_share > 0 else None
    )

    rr_to_resistance: float | None = None
    if resistance_level is not None and risk_per_share > 0:
        rr_to_resistance = round((resistance_level - entry_price) / risk_per_share, 2)

    # Condition 5: R:R meets user/engine floor to nearest overhead resistance (or open sky)
    if rr_to_resistance is None:
        # No visible overhead swing high in lookback window — room to run
        cond_rr: ConditionStatus = "MET"
        cond_room: ConditionStatus = "MET"
    else:
        if rr_to_resistance >= min_rr:
            cond_rr = "MET"
            cond_room = "MET"
        elif rr_to_resistance >= 1.5:
            cond_rr = "PARTIAL"
            cond_room = "PARTIAL"
        else:
            cond_rr = "NOT_MET"
            cond_room = "NOT_MET"

    # Condition 7: Consolidation / upside pressure near recent high
    recent_20_high = float(window["high"].tail(20).max())
    if close >= recent_20_high * 0.96 and close > ema_20:
        cond_breakout: ConditionStatus = "MET"
    elif close >= recent_20_high * 0.92 and close >= ema_20:
        cond_breakout = "PARTIAL"
    else:
        cond_breakout = "NOT_MET"

    # Condition 8: Volume expansion vs prior 20-day average
    volume_ratio: float | None = None
    if "volume" in window.columns and len(window) >= 5:
        avg_vol = float(window["volume"].iloc[:-1].tail(20).mean())
        curr_vol = float(current["volume"])
        if avg_vol > 0:
            volume_ratio = round(curr_vol / avg_vol, 2)

    if volume_ratio is None:
        cond_volume: ConditionStatus = "NOT_MET"
    elif volume_ratio >= 1.2:
        cond_volume = "MET"
    elif volume_ratio >= 0.9:
        cond_volume = "PARTIAL"
    else:
        cond_volume = "NOT_MET"

    conditions: dict[str, ConditionStatus] = {
        "uptrend_hh_hl": cond_trend,
        "near_proven_support": cond_near_support,
        "bullish_last_candle": cond_candle,
        "support_reactions_2plus": cond_reactions,
        "rr_meets_floor": cond_rr,
        "room_to_run": cond_room,
        "breakout_structure": cond_breakout,
        "volume_expansion": cond_volume,
    }

    score_map: dict[ConditionStatus, float] = {"MET": 1.0, "PARTIAL": 0.5, "NOT_MET": 0.0}
    score = round(sum(score_map[s] for s in conditions.values()), 1)

    def _to_gate(status: ConditionStatus) -> GateStatus:
        return "YES" if status == "MET" else "PARTIAL" if status == "PARTIAL" else "NO"

    gates: dict[str, GateStatus] = {
        "uptrend_confirmed": _to_gate(cond_trend),
        "bullish_candle_at_support": _to_gate(cond_candle),
        "proven_support_2plus": _to_gate(cond_reactions),
        "rr_meets_floor": _to_gate(cond_rr),
    }
    gates_passed = sum(1 for g in gates.values() if g == "YES")

    if score >= 6.0 and gates_passed >= 3:
        verdict: Verdict = "STRONG_BULLISH_SETUP"
    elif cond_trend == "NOT_MET" and lh and ll:
        verdict = "BREAKDOWN_RISK"
    elif score < 4.0:
        verdict = "WEAK_STRUCTURE"
    elif cond_breakout == "MET" and trend == "Uptrend":
        verdict = "WATCH_FOR_BREAKOUT"
    elif cond_near_support == "MET" and cond_trend in {"MET", "PARTIAL"}:
        verdict = "PULLBACK_TO_SUPPORT"
    elif trend == "Sideways / Mixed":
        verdict = "NEUTRAL_SIDEWAYS"
    else:
        verdict = "NEEDS_MORE_CONFIRMATION"

    return SetupEvaluation(
        score=score,
        gates_passed=gates_passed,
        verdict=verdict,
        candle_signal=candle_signal,
        trend=trend,
        volume_ratio=volume_ratio,
        support_level=round(support_level, 2),
        support_reactions=support_reactions,
        resistance_level=resistance_level,
        target_2=target_2,
        rr_to_resistance=rr_to_resistance,
        conditions=conditions,
        gates=gates,
    )
