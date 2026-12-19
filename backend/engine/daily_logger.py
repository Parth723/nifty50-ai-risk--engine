import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LOGS_DIR = Path(__file__).resolve().parent.parent / "logs" / "daily"


def log_daily_event(trading_date: str, event_type: str, payload: dict[str, Any]) -> Path:
    """Appends a structured JSONL event to backend/logs/daily/<YYYY-MM-DD>.jsonl."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"{trading_date}.jsonl"

    record = {
        "logged_at_utc": datetime.now(timezone.utc).isoformat(),
        "trading_date": trading_date,
        "event_type": event_type,
        **payload,
    }

    with log_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, default=str) + "\n")

    return log_file