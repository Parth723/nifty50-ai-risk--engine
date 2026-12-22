"use client";

import { useCallback, useEffect, useState } from "react";
import {
  fetchAudits,
  fetchConfig,
  fetchDailyState,
  fetchSummary,
  fetchTrades,
  refreshMarketData,
  runNewAudit,
  runNewSimulation,
} from "@/lib/api";
import type {
  AuditRecord,
  DailyStatePoint,
  EngineConfig,
  ReceiptBanner,
  SummaryResponse,
  TradeRow,
  TradeStatusFilter,
} from "@/lib/types";

export function useDashboard() {
  const [config, setConfig] = useState<EngineConfig | null>(null);
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [dailyState, setDailyState] = useState<DailyStatePoint[]>([]);
  const [trades, setTrades] = useState<TradeRow[]>([]);
  const [audits, setAudits] = useState<AuditRecord[]>([]);
  const [tab, setTab] = useState<TradeStatusFilter>("CLOSED");

  const [loading, setLoading] = useState(true);
  const [refreshingData, setRefreshingData] = useState(false);
  const [runningSim, setRunningSim] = useState(false);
  const [runningAudit, setRunningAudit] = useState(false);
  const [receipt, setReceipt] = useState<ReceiptBanner | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSnapshot = useCallback(async (selectedTab: TradeStatusFilter) => {
    try {
      setError(null);
      const [cfgData, sumData, stateData, tradeData, auditData] =
        await Promise.all([
          fetchConfig(),
          fetchSummary(),
          fetchDailyState(500),
          fetchTrades(selectedTab, 100),
          fetchAudits(5),
        ]);
      setConfig(cfgData);
      setSummary(sumData);
      setDailyState(stateData);
      setTrades(tradeData);
      setAudits(auditData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load data");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      fetchConfig(),
      fetchSummary(),
      fetchDailyState(500),
      fetchTrades("CLOSED", 100),
      fetchAudits(5),
    ])
      .then(([cfgData, sumData, stateData, tradeData, auditData]) => {
        if (!active) return;
        setConfig(cfgData);
        setSummary(sumData);
        setDailyState(stateData);
        setTrades(tradeData);
        setAudits(auditData);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load data");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const handleTabChange = useCallback(async (nextTab: TradeStatusFilter) => {
    setTab(nextTab);
    try {
      setError(null);
      const tradeData = await fetchTrades(nextTab, 100);
      setTrades(tradeData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load trades");
    }
  }, []);

  const handleRefreshData = useCallback(async () => {
    setRefreshingData(true);
    setError(null);
    try {
      const result = await refreshMarketData("1mo");
      setReceipt({
        kind: "refresh",
        data: result,
        timestamp: new Date().toLocaleTimeString("en-IN"),
      });
      await loadSnapshot(tab);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Data refresh failed");
    } finally {
      setRefreshingData(false);
    }
  }, [loadSnapshot, tab]);

  const handleRunSimulation = useCallback(async () => {
    setRunningSim(true);
    setError(null);
    try {
      const res = await runNewSimulation();
      setReceipt({
        kind: "simulation",
        diff: res.diff,
        timestamp: new Date().toLocaleTimeString("en-IN"),
      });
      await loadSnapshot(tab);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed");
    } finally {
      setRunningSim(false);
    }
  }, [loadSnapshot, tab]);

  const handleRunAudit = useCallback(async () => {
    setRunningAudit(true);
    setError(null);
    try {
      const res = await runNewAudit();
      setReceipt({
        kind: "audit",
        data: res,
        timestamp: new Date().toLocaleTimeString("en-IN"),
      });
      const auditData = await fetchAudits(5);
      setAudits(auditData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Audit failed");
    } finally {
      setRunningAudit(false);
    }
  }, []);

  return {
    config,
    summary,
    dailyState,
    trades,
    audits,
    tab,
    loading,
    refreshingData,
    runningSim,
    runningAudit,
    isBusy: refreshingData || runningSim || runningAudit,
    receipt,
    error,
    dismissReceipt: () => setReceipt(null),
    retry: () => loadSnapshot(tab),
    handleTabChange,
    handleRefreshData,
    handleRunSimulation,
    handleRunAudit,
  };
}
