from __future__ import annotations

import json
import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from ai.auditor import run_post_market_audit
from ai.tools import check_rule_violations, get_portfolio_summary
from engine.database import DB_PATH

app = FastAPI(
    title="Nifty 50 AI Risk Engine API",
    version="1.0.0",
)

# Allow local Next.js dev server to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_readonly_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/summary")
def read_summary() -> dict:
    return {
        "portfolio": get_portfolio_summary(),
        "violations": check_rule_violations(),
    }


@app.get("/api/trades")
def read_trades(
    status: Literal["ALL", "CLOSED", "OPEN", "BLOCKED_SHADOW"] = Query("ALL"),
    limit: int = Query(100, ge=1, le=500),
) -> list[dict]:
    conn = _get_readonly_conn()
    try:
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
    finally:
        conn.close()


@app.get("/api/daily-state")
def read_daily_state(limit: int = Query(60, ge=1, le=500)) -> list[dict]:
    conn = _get_readonly_conn()
    try:
        rows = conn.execute(
            """
            SELECT date, capital, consecutive_losses, is_locked_out, trades_taken_today
            FROM daily_state
            ORDER BY date DESC
            LIMIT ?;
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@app.get("/api/audits")
def read_audits(limit: int = Query(20, ge=1, le=100)) -> list[dict]:
    conn = _get_readonly_conn()
    try:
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
        results = []
        for row in rows:
            item = dict(row)
            try:
                item["report"] = json.loads(item["raw_json"])
            except (TypeError, json.JSONDecodeError):
                item["report"] = None
            results.append(item)
        return results
    finally:
        conn.close()


@app.post("/api/audits/run")
def trigger_audit() -> dict:
    try:
        report, flagged_numbers = run_post_market_audit()
        return {
            "report": report.model_dump(),
            "grounding_passed": len(flagged_numbers) == 0,
            "flagged_numbers": flagged_numbers,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc