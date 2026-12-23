from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Query

from ai.auditor import run_post_market_audit
from api.deps import readonly_conn
from api.schemas import AuditRecord, AuditRunResponse

router = APIRouter(prefix="/api/audits", tags=["audits"])


@router.get("", response_model=list[AuditRecord])
def read_audits(limit: int = Query(20, ge=1, le=100)) -> list[AuditRecord]:
    with readonly_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, timestamp, audit_type, model_name, latency_ms,
                   prompt_tokens, completion_tokens, violations_found, raw_json
            FROM llm_traces
            ORDER BY id DESC
            LIMIT ?;
            """,
            (limit,),
        ).fetchall()

    results: list[AuditRecord] = []
    for row in rows:
        item = dict(row)
        try:
            item["report"] = json.loads(item["raw_json"])
        except (TypeError, json.JSONDecodeError):
            item["report"] = None
        results.append(AuditRecord(**item))
    return results


@router.post("/run", response_model=AuditRunResponse)
def trigger_audit() -> AuditRunResponse:
    try:
        report, flagged_numbers, flagged_phrases = run_post_market_audit()
        return AuditRunResponse(
            report=report,
            grounding_passed=len(flagged_numbers) == 0,
            flagged_numbers=flagged_numbers,
            compliance_passed=len(flagged_phrases) == 0,
            flagged_phrases=flagged_phrases,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
