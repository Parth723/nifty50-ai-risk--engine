# Nifty 50 AI Risk Engine

A local-first, zero-leverage CNC swing-trading sandbox and grounded AI risk-auditing control plane for Nifty 50 equities.

Built to separate **deterministic execution** (position sizing, Indian statutory fees, circuit-breaker lockouts) from **AI analysis** (structured Gemini post-market audits verified against SQL ground truth).

## Architecture Overview

```text
nifty50-ai-risk--engine/
├── backend/
│   ├── engine/          # Deterministic simulation, SQLite WAL schema, broker & daily JSONL logs
│   ├── providers/       # Market data ingestion (yfinance OHLCV + EMA-20/50)
│   ├── ai/              # Read-only SQL tools, Gemini structured auditor, numeric grounding & llm_traces
│   └── api/
│       ├── main.py      # Thin FastAPI app factory & CORS
│       ├── deps.py      # Shared read-only SQLite URI (?mode=ro) context manager
│       ├── schemas.py   # Pydantic response contracts (prevents silent schema drift)
│       └── routers/     # config, portfolio, audits, operations
└── frontend/
    └── src/
        ├── app/                  # Thin Next.js App Router composition shell (page.tsx)
        ├── hooks/                # useDashboard (data loading, tab filtering, action handlers)
        ├── lib/                  # types.ts, format.ts, api.ts
        └── components/
            ├── ui/               # Reusable primitives (StatusBadge, KpiCard, StatChip)
            └── dashboard/        # ControlHeader, LivePulseBar, GuardrailsStrip, ReceiptBanner,
                                  # EquityCurveChart (Chart.js), AuditPanel, TradeLedger
```

## Key Engineering & AI Design Decisions

| Decision | Choice | Why |
| --- | --- | --- |
| **Database** | SQLite (WAL mode, `?mode=ro` for reads) | Local-first dataset is ~12.6k daily candle rows/year. Zero external infra, instant setup, and strict read-only URI isolation for the AI & GET API layers. |
| **AI Retrieval** | Deterministic SQL tools over RAG | Financial KPIs (P&L, win rate, fees, rule violations) must be exact. Vector similarity search adds variance and hallucination risk to numeric reporting. |
| **LLM Safety** | Structured output + numeric grounding check | Calls Gemini with `temperature=0.0` and a Pydantic `response_schema`, then extracts all numbers from generated prose and flags any figure absent from SQL tool payloads. |
| **Observability** | Custom `llm_traces` SQLite table | Logs `model_name`, `latency_ms`, token counts, violations found, and raw JSON right alongside the trade ledger—no Langfuse/Postgres stack required. |
| **API Contracts** | Pydantic response models + thin routers | Enforces exact payload keys at runtime (catching mismatches like missing diff fields loudly instead of defaulting to `0`). |
| **UI State** | Control-plane pattern | Surfaces data freshness, live backend guardrails, before/after run diffs, drawdown/lockout equity curve markers, and AI grounding status in one glance. |

## Enforced Risk Guardrails (`backend/engine/strategy.py`)

- **Execution Mode:** Zero-leverage CNC delivery only
- **Initial Capital:** ₹500,000
- **Risk per Trade:** 1% fixed-fractional (`MAX_RISK_PCT = 0.01`)
- **Stop-Loss:** `1.5 × ATR(14)` (`ATR_STOP_MULTIPLIER = 1.5`)
- **Reward / Risk Floor:** `2.0R` (`RISK_REWARD_RATIO = 2.0`)
- **Daily Cap:** 1 trade/day (`MAX_TRADES_PER_DAY = 1`)
- **Circuit Breaker:** 3 consecutive losses → automatic lockout with `BLOCKED_SHADOW` logging (`MAX_CONSECUTIVE_LOSSES = 3`)

## API Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service liveness check |
| `GET` | `/api/config` | Active guardrail constants, SQLite candle freshness, and latest `daily_state` |
| `GET` | `/api/summary` | Portfolio aggregate KPIs and deterministic rule violations |
| `GET` | `/api/trades` | Trade ledger filtered by `ALL`, `CLOSED`, `OPEN`, or `BLOCKED_SHADOW` |
| `GET` | `/api/daily-state` | Daily equity, loss streak, lockout status, and trade count |
| `GET` | `/api/audits` | Historical audit traces from `llm_traces` |
| `POST` | `/api/audits/run` | Runs post-market Gemini audit and returns numeric grounding verification |
| `POST` | `/api/simulation/run` | Re-runs simulation and returns typed before/after deltas |
| `POST` | `/api/data/refresh` | Fetches Nifty 50 candles via `yfinance` and returns freshness delta |

## Local Setup

### 1. Backend (FastAPI + SQLite)

```bash
cd backend
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Copy .env.sample -> backend/.env and set GEMINI_API_KEY

# Seed historical Nifty 50 candles & run initial simulation
python -m providers.yfinance_loader
python -m engine.strategy

# Start API server (http://127.0.0.1:8000)
uvicorn api.main:app --reload
```

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. Configure `NEXT_PUBLIC_API_URL` if running the backend on a different host/port.

## Roadmap

- Add `pytest` unit tests for `ai/tools.py` and `verify_numeric_grounding()`.
- Optional "What-If" guardrail overrides on `POST /api/simulation/run`.
- Live broker adapter behind a clean interface once offline evaluation is complete.
