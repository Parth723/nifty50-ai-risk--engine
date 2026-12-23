from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

import ai.auditor as auditor_mod
import ai.tools as tools_mod
import api.deps as deps_mod
import engine.database as db_mod


@pytest.fixture()
def temp_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Provides a fresh, isolated SQLite database for every test."""
    db_path = tmp_path / "test_engine.db"
    monkeypatch.setattr(db_mod, "DB_PATH", db_path)
    monkeypatch.setattr(tools_mod, "DB_PATH", db_path)
    monkeypatch.setattr(auditor_mod, "DB_PATH", db_path)
    monkeypatch.setattr(deps_mod, "DB_PATH", db_path)
    db_mod.init_db()
    return db_path


def insert_trade(db_path: Path, **overrides) -> None:
    row = {
        "symbol": "RELIANCE.NS",
        "signal_date": "2026-10-01",
        "entry_price": 1000.0,
        "stop_loss": 950.0,
        "target_price": 1100.0,
        "quantity": 10,
        "exit_date": "2026-10-05",
        "exit_price": 1100.0,
        "fees_paid": 25.0,
        "net_pnl": 975.0,
        "status": "CLOSED",
        "block_reason": None,
    }
    row.update(overrides)
    conn = sqlite3.connect(db_path)
    with conn:
        conn.execute(
            """
            INSERT INTO trades (
                symbol, signal_date, entry_price, stop_loss, target_price,
                quantity, exit_date, exit_price, fees_paid, net_pnl, status, block_reason
            ) VALUES (
                :symbol, :signal_date, :entry_price, :stop_loss, :target_price,
                :quantity, :exit_date, :exit_price, :fees_paid, :net_pnl, :status, :block_reason
            );
            """,
            row,
        )
    conn.close()


def insert_daily_state(
    db_path: Path,
    date: str,
    capital: float,
    consecutive_losses: int = 0,
    is_locked_out: int = 0,
    trades_taken_today: int = 0,
    cash: float | None = None,
) -> None:
    conn = sqlite3.connect(db_path)
    with conn:
        conn.execute(
            """
            INSERT INTO daily_state (
                date, capital, cash, consecutive_losses, is_locked_out, trades_taken_today
            ) VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                date,
                capital,
                capital if cash is None else cash,
                consecutive_losses,
                is_locked_out,
                trades_taken_today,
            ),
        )
    conn.close()
