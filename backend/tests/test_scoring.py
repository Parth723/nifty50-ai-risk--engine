from __future__ import annotations

import pandas as pd

from engine.scoring import classify_last_candle, evaluate_setup


def _bar(o: float, h: float, l: float, c: float, v: int = 100_000) -> pd.Series:
    return pd.Series({"open": o, "high": h, "low": l, "close": c, "volume": v})


def test_classify_bullish_marubozu() -> None:
    sig = classify_last_candle(_bar(100, 110, 100, 110))
    assert sig.pattern == "Bullish Marubozu"
    assert sig.is_bullish is True


def test_classify_hammer() -> None:
    sig = classify_last_candle(_bar(108, 110, 90, 109))
    assert sig.pattern == "Hammer"
    assert sig.is_bullish is True


def test_classify_shooting_star() -> None:
    sig = classify_last_candle(_bar(91, 110, 90, 92))
    assert sig.pattern == "Shooting Star"
    assert sig.is_bullish is False


def test_classify_doji() -> None:
    sig = classify_last_candle(_bar(100, 105, 95, 100.2))
    assert sig.pattern == "Doji"
    assert sig.is_bullish is False


def test_classify_inside_bar() -> None:
    prev = _bar(100, 120, 90, 115)
    curr = _bar(105, 112, 98, 108)
    sig = classify_last_candle(curr, prev)
    assert sig.pattern == "Inside Bar"


def test_classify_bullish_engulfing() -> None:
    prev = _bar(110, 112, 100, 102)
    curr = _bar(101, 115, 100, 113)
    sig = classify_last_candle(curr, prev)
    assert sig.pattern == "Bullish Engulfing"
    assert sig.is_bullish is True


def test_evaluate_setup_returns_bounded_score_and_gates() -> None:
    rows = []
    price = 100.0
    for i in range(40):
        # Gentle oscillating uptrend with rising lows/highs
        wave = (i % 6) - 2
        o = price + wave * 0.4
        c = o + (1.8 if i == 39 else (1.0 if wave >= 0 else -0.6))
        h = max(o, c) + 0.8
        l = min(o, c) - 0.8
        vol = 200_000 if i == 39 else 100_000
        rows.append(
            {
                "symbol": "TEST.NS",
                "date": f"2026-09-{(i % 28) + 1:02d}",
                "open": round(o, 2),
                "high": round(h, 2),
                "low": round(l, 2),
                "close": round(c, 2),
                "volume": vol,
                "ema_20": round(c - 0.5, 2),
                "ema_50": round(c - 4.0, 2),
            }
        )
        price += 0.35

    df = pd.DataFrame(rows)
    entry = float(df.iloc[-1]["close"])
    stop = entry - 3.0
    evaluation = evaluate_setup(df, entry_price=entry, stop_loss=stop, min_rr=2.0)

    assert 0.0 <= evaluation.score <= 8.0
    assert 0 <= evaluation.gates_passed <= 4
    assert len(evaluation.conditions) == 8
    assert len(evaluation.gates) == 4
    assert evaluation.volume_ratio == 2.0
