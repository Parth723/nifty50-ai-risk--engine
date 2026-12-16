# Nifty 50 Deterministic Execution & Applied AI Risk Engine

An algorithmic paper-trading sandbox and post-market AI risk auditing system for Indian cash-delivery (CNC) equities.

## Architecture
- **Deterministic Core (`backend/engine/`):** Chronological Daily 20-EMA / 50-EMA pullback engine with `1.5x ATR(14)` stop-losses, 1% fixed-fractional position sizing, Indian statutory tax/slippage modeling (STT, stamp duty, exchange/SEBI fees, GST), and a 3-loss circuit breaker with shadow signal logging (`BLOCKED_SHADOW`).
- **Market Data Adapters (`backend/providers/`):** Decoupled NSE OHLCV ingestion (`yfinance` historical loader + planned Motilal Oswal `moAPI` adapter) backed by SQLite in `WAL` mode.
- **Applied AI Risk Auditor (`backend/ai/` — *In Progress*):** Read-only SQLite tool-calling agent with Pydantic structured outputs, deterministic numeric grounding checks, hybrid RAG over NSE filings, and `pytest` regression evals.
- **Streaming Terminal (`frontend/` — *Planned*):** Next.js 16 (React 19) dashboard consuming FastAPI Server-Sent Events (SSE) for live audit telemetry.

## Local Setup
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# 1. Initialize SQLite WAL database & fetch Nifty 50 daily candles
python -m providers.yfinance_loader

# 2. Run 2-year chronological CNC paper simulation
python -m engine.strategy