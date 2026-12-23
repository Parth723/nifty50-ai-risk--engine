from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field

from ai.tools import check_rule_violations, get_portfolio_summary
from engine.database import DB_PATH

load_dotenv()

CANDIDATE_MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]

BANNED_ADVISORY_TERMS: tuple[str, ...] = (
    "buy",
    "sell",
    "hold",
    "guaranteed",
    "sure shot",
    "100% reversal",
)


class TradeAuditReport(BaseModel):
    status: Literal["PASS", "VIOLATION"]
    executive_summary: str = Field(
        description="Concise 2-3 sentence audit using ONLY exact figures from tool data."
    )
    key_findings: list[str] = Field(
        description="Bullet points covering win rate, net P&L, fees, and circuit-breaker behavior."
    )
    violations_detected: list[str] = Field(
        description="Explicit list of rule violations, or empty list if none."
    )
    recommended_next_action: str


def _ensure_traces_table() -> None:
    conn = sqlite3.connect(DB_PATH)
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS llm_traces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                audit_type TEXT NOT NULL,
                model_name TEXT NOT NULL,
                latency_ms INTEGER NOT NULL,
                prompt_tokens INTEGER,
                completion_tokens INTEGER,
                violations_found INTEGER NOT NULL,
                raw_json TEXT NOT NULL
            );
            """
        )
    conn.close()


def _extract_ground_truth_numbers(payload: dict) -> set[float]:
    """Recursively extracts all numeric values from the verified SQL tool payloads."""
    numbers: set[float] = set()

    def _walk(obj):
        if isinstance(obj, bool):
            return
        if isinstance(obj, (int, float)):
            numbers.add(round(abs(float(obj)), 2))
        elif isinstance(obj, dict):
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, list):
            for item in obj:
                _walk(item)

    _walk(payload)
    return numbers


def verify_numeric_grounding(text: str, ground_truth: dict) -> list[str]:
    """Flags any decimal or large number in LLM prose not present in SQL tool payloads."""
    allowed = _extract_ground_truth_numbers(ground_truth)
    cleaned_text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "", text)
    cited = re.findall(r"\b\d[\d,]*\.?\d*\b", cleaned_text)
    ungrounded: list[str] = []

    for token in cited:
        val = round(abs(float(token.replace(",", ""))), 2)
        if val in {0.0, 1.0, 2.0, 3.0}:
            continue
        if val not in allowed and token not in ungrounded:
            ungrounded.append(token)

    return ungrounded


def verify_compliance_language(text: str) -> list[str]:
    """Flags prohibited advisory/promissory phrases in LLM-generated audit text."""
    flagged: list[str] = []
    for term in BANNED_ADVISORY_TERMS:
        pattern = r"\b" + re.escape(term) + r"\b"
        if re.search(pattern, text, flags=re.IGNORECASE):
            flagged.append(term)
    return flagged


def run_post_market_audit() -> tuple[TradeAuditReport, list[str], list[str]]:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Set GEMINI_API_KEY in backend/.env or your environment before running auditor.py."
        )

    _ensure_traces_table()

    portfolio_data = get_portfolio_summary()
    violations_data = check_rule_violations()
    ground_truth = {
        "portfolio_summary": portfolio_data,
        "rule_violations": violations_data,
    }

    prompt = (
        "You are a deterministic financial risk auditor for a Nifty 50 CNC paper-trading engine. "
        "Generate a structured post-market audit using ONLY the verified SQL tool payloads below. "
        "Do not invent metrics or round numbers differently than provided. "
        "COMPLIANCE RULES: Never use the words 'buy', 'sell', 'hold', 'guaranteed', 'sure shot', "
        "or '100% reversal'. Use neutral, conditional phrasing (e.g., 'long entry', 'exit', "
        "'setup becomes active if', 'not financial advice').\n\n"
        f"{json.dumps(ground_truth, indent=2)}"
    )

    client = genai.Client(api_key=api_key)
    start = time.perf_counter()

    used_model = CANDIDATE_MODELS[0]
    response = None
    for candidate in CANDIDATE_MODELS:
        try:
            response = client.models.generate_content(
                model=candidate,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=TradeAuditReport,
                    temperature=0.0,
                ),
            )
            used_model = candidate
            break
        except errors.ServerError as exc:
            if getattr(exc, "code", None) == 503:
                continue
            raise

    if response is None:
        raise RuntimeError("All candidate Gemini models returned 503 UNAVAILABLE.")

    latency_ms = int((time.perf_counter() - start) * 1000)

    report = TradeAuditReport.model_validate_json(response.text)

    text_to_check = " ".join(
        [
            report.executive_summary,
            *report.key_findings,
            *report.violations_detected,
            report.recommended_next_action,
        ]
    )
    ungrounded = verify_numeric_grounding(text_to_check, ground_truth)
    flagged_phrases = verify_compliance_language(text_to_check)

    usage = getattr(response, "usage_metadata", None)
    prompt_tokens = getattr(usage, "prompt_token_count", None)
    completion_tokens = getattr(usage, "candidates_token_count", None)

    conn = sqlite3.connect(DB_PATH)
    with conn:
        conn.execute(
            """
            INSERT INTO llm_traces (
                timestamp, audit_type, model_name, latency_ms, prompt_tokens,
                completion_tokens, violations_found, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                "POST_MARKET_RISK_AUDIT",
                used_model,
                latency_ms,
                prompt_tokens,
                completion_tokens,
                len(report.violations_detected),
                report.model_dump_json(),
            ),
        )
    conn.close()
    return report, ungrounded, flagged_phrases


if __name__ == "__main__":
    audit_report, flagged_numbers, flagged_terms = run_post_market_audit()
    print("\n=== Post-Market AI Risk Audit Report ===")
    print(audit_report.model_dump_json(indent=2))
    print(f"\nGrounding passed: {len(flagged_numbers) == 0}")
    if flagged_numbers:
        print(f"Flagged ungrounded numbers: {flagged_numbers}")
    print(f"Compliance passed: {len(flagged_terms) == 0}")
    if flagged_terms:
        print(f"Flagged advisory phrases: {flagged_terms}")
