from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import audits, config, operations, portfolio
from api.schemas import HealthResponse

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


@app.get("/api/health", response_model=HealthResponse, tags=["health"])
def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


app.include_router(config.router)
app.include_router(portfolio.router)
app.include_router(audits.router)
app.include_router(operations.router)
