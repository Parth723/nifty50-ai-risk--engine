from __future__ import annotations

from ai.auditor import verify_compliance_language, verify_numeric_grounding

GROUND_TRUTH = {
    "portfolio_summary": {
        "closed_trades": 22,
        "winning_trades": 9,
        "win_rate_pct": 40.9,
        "total_net_pnl": -8420.5,
        "total_fees_paid": 1432.25,
        "blocked_shadow_signals": 14,
        "latest_date": "2026-12-18",
        "final_cash": 491_579.5,
    },
    "rule_violations": {"violation_count": 0},
}


def test_numeric_grounding_accepts_exact_and_formatted_numbers() -> None:
    prose = (
        "As of 2026-12-18, across 22 closed trades (9 winners, 40.9% win rate), "
        "net P&L was -8,420.5 with 1,432.25 in statutory fees and 14 blocked shadow signals. "
        "Final equity stands at 491,579.5 with 0 violations and 1 trade/day cap."
    )
    assert verify_numeric_grounding(prose, GROUND_TRUTH) == []


def test_numeric_grounding_ignores_dates_and_rule_constants() -> None:
    prose = "Between 2025-01-01 and 2026-12-18, the 1 trade/day cap and 3 loss lockout held with 0 issues."
    assert verify_numeric_grounding(prose, GROUND_TRUTH) == []


def test_numeric_grounding_flags_hallucinated_numbers() -> None:
    prose = "Win rate improved to 67.5% generating 12,500 in profit across 22 closed trades."
    flagged = verify_numeric_grounding(prose, GROUND_TRUTH)
    assert "67.5" in flagged
    assert "12,500" in flagged
    assert "22" not in flagged


def test_compliance_language_passes_neutral_conditional_prose() -> None:
    prose = (
        "Uptrend structure remains visible and support appears to be holding. "
        "A long setup becomes active if price closes above the trigger level. "
        "Based on visible historical data; this is not financial advice."
    )
    assert verify_compliance_language(prose) == []


def test_compliance_language_catches_banned_terms() -> None:
    prose = "This is a sure shot! Buy immediately, hold through pullbacks, guaranteed 100% reversal."
    flagged = verify_compliance_language(prose)
    for term in ("buy", "hold", "guaranteed", "sure shot", "100% reversal"):
        assert term in flagged


def test_compliance_language_respects_word_boundaries() -> None:
    # 'holding' and 'selling pressure' should not trip exact word checks unexpectedly
    prose = "Support appears to be holding despite prior session weakness."
    assert "hold" not in verify_compliance_language(prose)
