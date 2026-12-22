import type {
  AuditRecord,
  AuditRunResponse,
  DailyStatePoint,
  DataRefreshResult,
  EngineConfig,
  SimulationRunResponse,
  SummaryResponse,
  TradeRow,
  TradeStatusFilter,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

async function apiFetch<T>(
  path: string,
  init?: RequestInit,
  label = "Request"
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    cache: "no-store",
    ...init,
  });
  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      if (body && typeof body.detail === "string") {
        detail = `: ${body.detail}`;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(`${label} failed (${res.status})${detail}`);
  }
  return res.json();
}

export function fetchConfig(): Promise<EngineConfig> {
  return apiFetch<EngineConfig>("/api/config", undefined, "Config fetch");
}

export function fetchSummary(): Promise<SummaryResponse> {
  return apiFetch<SummaryResponse>("/api/summary", undefined, "Summary fetch");
}

export function fetchTrades(
  status: TradeStatusFilter = "CLOSED",
  limit = 100
): Promise<TradeRow[]> {
  return apiFetch<TradeRow[]>(
    `/api/trades?status=${status}&limit=${limit}`,
    undefined,
    "Trades fetch"
  );
}

export async function fetchDailyState(limit = 500): Promise<DailyStatePoint[]> {
  const rows = await apiFetch<DailyStatePoint[]>(
    `/api/daily-state?limit=${limit}`,
    undefined,
    "Daily state fetch"
  );
  // API returns DESC order; sort chronologically ASC for equity curve plotting.
  return [...rows].sort((a, b) => a.date.localeCompare(b.date));
}

export function fetchAudits(limit = 5): Promise<AuditRecord[]> {
  return apiFetch<AuditRecord[]>(
    `/api/audits?limit=${limit}`,
    undefined,
    "Audits fetch"
  );
}

export function runNewAudit(): Promise<AuditRunResponse> {
  return apiFetch<AuditRunResponse>(
    "/api/audits/run",
    { method: "POST" },
    "Audit run"
  );
}

export function runNewSimulation(): Promise<SimulationRunResponse> {
  return apiFetch<SimulationRunResponse>(
    "/api/simulation/run",
    { method: "POST" },
    "Simulation run"
  );
}

export function refreshMarketData(period = "1mo"): Promise<DataRefreshResult> {
  const params = new URLSearchParams({ period });
  return apiFetch<DataRefreshResult>(
    `/api/data/refresh?${params.toString()}`,
    { method: "POST" },
    "Market data refresh"
  );
}
