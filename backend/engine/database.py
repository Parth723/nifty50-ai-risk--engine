import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "trading_engine.db"


def get_connection() -> sqlite3.Connection:
    """Returns a SQLite connection configured with WAL mode and foreign keys."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    """Creates all deterministic engine and AI observability tables."""
    conn = get_connection()
    with conn:
        # 1. Historical & daily OHLCV candles
        conn.execute("""
            CREATE TABLE IF NOT EXISTS candles (
                symbol TEXT NOT NULL,
                date TEXT NOT NULL,
                open REAL NOT NULL,
                high REAL NOT NULL,
                low REAL NOT NULL,
                close REAL NOT NULL,
                volume INTEGER NOT NULL,
                ema_20 REAL,
                ema_50 REAL,
                PRIMARY KEY (symbol, date)
            );
        """)

        # 2. Paper & shadow trade ledger
        conn.execute("""
            CREATE TABLE IF NOT EXISTS trades (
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
        """)

        # 3. Daily account state & 3-day losing streak circuit breaker
        conn.execute("""
            CREATE TABLE IF NOT EXISTS daily_state (
                date TEXT PRIMARY KEY,
                capital REAL NOT NULL,
                consecutive_losses INTEGER NOT NULL DEFAULT 0,
                is_locked_out INTEGER NOT NULL DEFAULT 0,
                trades_taken_today INTEGER NOT NULL DEFAULT 0
            );
        """)

        # 4. Applied AI observability & telemetry table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS llm_traces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                audit_type TEXT NOT NULL,
                model_name TEXT NOT NULL,
                latency_ms REAL NOT NULL,
                prompt_tokens INTEGER,
                completion_tokens INTEGER,
                violations_found INTEGER NOT NULL DEFAULT 0,
                raw_json TEXT NOT NULL
            );
        """)
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialized successfully at: {DB_PATH}")