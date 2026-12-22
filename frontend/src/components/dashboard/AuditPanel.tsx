import { StatusBadge } from "@/components/ui/StatusBadge";
import type { AuditRecord } from "@/lib/types";

interface AuditPanelProps {
  audit?: AuditRecord;
}

export function AuditPanel({ audit }: AuditPanelProps) {
  const report = audit?.report;

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 md:p-6 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-lg font-medium">Latest AI Risk Audit</h2>
          {audit && (
            <p className="text-xs text-slate-500 mt-0.5">
              Trace #{audit.id} · {audit.timestamp}
            </p>
          )}
        </div>
        {report && audit && (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <StatusBadge
              label={report.status}
              tone={report.status === "PASS" ? "emerald" : "red"}
            />
            <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
              {audit.model_name}
            </span>
            <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-400 font-mono">
              {Math.round(audit.latency_ms)}ms
            </span>
          </div>
        )}
      </div>

      {report ? (
        <div className="space-y-3">
          <p className="text-sm text-slate-200 leading-relaxed">
            {report.executive_summary}
          </p>
          <ul className="list-disc list-inside text-sm text-slate-400 space-y-1">
            {report.key_findings.map((finding, idx) => (
              <li key={idx}>{finding}</li>
            ))}
          </ul>
          {report.violations_detected.length > 0 && (
            <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-200 space-y-1">
              <p className="font-semibold">Violations Detected</p>
              <ul className="list-disc list-inside">
                {report.violations_detected.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          <p className="text-xs text-slate-400 pt-1 border-t border-slate-800/80">
            <span className="text-slate-500 font-medium">Next action:</span>{" "}
            {report.recommended_next_action}
          </p>
        </div>
      ) : (
        <p className="text-sm text-slate-400">
          No audit report yet. Click “Run AI Audit” above to generate a grounded
          post-market report.
        </p>
      )}
    </section>
  );
}
