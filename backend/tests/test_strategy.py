from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

import engine.strategy as strategy_mod
from engine.database import init_db


def test_additive_migration_preserves_existing_rows(tmp_path: Path, monkeypatch) -> None:
    import engine.database as db_mod

    db_path = tmp_path / "legacy.db"
    monkeypatch.setattr(db_mod, "DB_PATH", db_path)

    # Create pre-migration schema without setup_score / gates_passed / cash
    conn = sqlite3.connect(db_path)
    with conn:
        conn.execute(
            """
            CREATE TABLE trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                signal_date TEXT NOT NULL,
                entry_price REAL NOT NULL,
                stop_loss REAL NOT NULL,
                target_price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                exit_date TEXT,
                exit_price REAL,
                fees_paid REAL DEFAULT 0.0,
                net_pnl REAL DEFAULT 0.0,
                status TEXT NOT NULL CHECK(status IN ('OPEN', 'CLOSED', 'BLOCKED_SHADOW')),
                block_reason TEXT
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE daily_state (
                date TEXT PRIMARY KEY,
                capital REAL NOT NULL,
                consecutive_losses INTEGER NOT NULL DEFAULT 0,
                is_locked_out INTEGER NOT NULL DEFAULT 0,
                trades_taken_today INTEGER NOT NULL DEFAULT 0
            );
            """
        )
        conn.execute(
            "INSERT INTO daily_state (date, capital) VALUES ('2026-01-01', 500000.0);"
        )
    conn.close()

    init_db()

    conn = sqlite3.connect(db_path)
    trade_cols = {r[1] for r in conn.execute("PRAGMA table_info(trades);").fetchall()}
    state_cols = {r[1] for r in conn.execute("PRAGMA table_info(daily_state);").fetchall()}
    row_count = conn.execute("SELECT COUNT(*) FROM daily_state;").fetchone()[0]
    conn.close()

    assert {"setup_score", "gates_passed", "candle_pattern", "target_2"} <= trade_cols
    assert "cash" in state_cols
    assert row_count == 1


def test_simulation_records_mtm_equity_and_setup_metadata(temp_db: Path, monkeypatch) -> None:
    # Seed 25 synthetic daily bars for a single uptrending symbol with a pullback on bar 24
    rows = []
    for i in range(25):
        dt = f"2026-10-{i + 1:02d}"
        base = 100.0 + i * 1.0
        low = base - 2.0
        high = base + 2.0
        close = base + 0.5
        if i == 24:
            # Pullback touching ema_20 (~base-1) and closing bullish above it
            low = base - 1.5
            close = base + 1.0
            high = base + 1.2
        rows.append(
            (
                "TEST.NS",
                dt,
                base - 0.5,
                high,
                low,
                close,
                150_000,
                base - 0.5,  # ema_20
                base - 8.0,  # ema_50
            )
        )

    conn = sqlite3.connect(temp_db)
    with conn:
        conn.executemany(
            """
            INSERT INTO candles (symbol, date, open, high, low, close, volume, ema_20, ema_50)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            rows,
        )
    conn.close()

    monkeypatch.setattr(strategy_mod, "log_daily_event", lambda *args, **kwargs: None)
    summary = strategy_mod.run_simulation()

    assert summary["initial_capital"] == strategy_mod.INITIAL_CAPITAL

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    open_trades = conn.execute(
        "SELECT * FROM trades WHERE status = 'OPEN';"
    ).fetchall()
    last_state = conn.execute(
        "SELECT capital, cash FROM daily_state ORDER BY date DESC LIMIT 1;"
    ).fetchone()
    conn.close()

    assert len(open_trades) >= 1
    assert open_trades[0]["setup_score"] is not None
    assert open_trades[0]["gates_passed"] is not None
    assert open_trades[0]["candle_pattern"] is not None
    # Mark-to-market equity must exceed cash alone while a CNC position is open
    assert last_state["capital"] > last_state["cash"]


def test_lockout_resets_after_cooldown(temp_db: Path, monkeypatch) -> None:
    """Confirms 3 consecutive losses lock out for LOCKOUT_COOLDOWN_DAYS, not forever."""
    monkeypatch.setattr(strategy_mod, "LOCKOUT_COOLDOWN_DAYS", 2)
    monkeypatch.setattr(strategy_mod, "log_daily_event", lambda *args, **kwargs: None)

    # Create 30 days where a single symbol keeps triggering entries and hitting stop-loss
    rows = []
    for i in range(30):
        dt = f"2026-10-{i + 1:02d}"
        base = 100.0
        # Trigger entry on even days, plunge low to hit stop-loss on odd days
        if i % 2 == 0:
            o, h, l, c = 99.5, 101.0, 98.5, 100.5
        else:
            o, h, l, c = 100.0, 100.5, 80.0, 99.0
        rows.append(("LOSS.NS", dt, o, h, l, c, 100_000, 99.0, 90.0))

    conn = sqlite3.connect(temp_db)
    with conn:
        conn.executemany(
            """
            INSERT INTO candles (symbol, date, open, high, low, close, volume, ema_20, ema_50)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            rows,
        )
    conn.close()

    strategy_mod.run_simulation()

    conn = sqlite3.connect(temp_db)
    states = [
        r[0]
        for r in conn.execute(
            "SELECT is_locked_out FROM daily_state ORDER BY date ASC;"
        ).fetchall()
    ]
    conn.close()

    # Must have entered lockout (1) AND later released back to 0
    assert 1 in states
    first_lock = states.index(1)
    assert 0 in states[first_lock:], "Lockout should reset after cooldown expires"
