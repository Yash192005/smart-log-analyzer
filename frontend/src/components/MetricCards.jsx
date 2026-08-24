import React from 'react';
import { Database, AlertTriangle, ShieldAlert, FileX2, Gauge } from 'lucide-react';

export default function MetricCards({ stats }) {
  const totalLogs = stats?.total_logs ?? 0;
  const flaggedAnomalies = stats?.total_anomalies ?? 0;
  const criticalAnomalies = stats?.critical_anomalies ?? 0;
  const malformedLogs = stats?.malformed_logs ?? 0;
  const avgScore = stats?.avg_anomaly_score ?? 0;

  return (
    <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
      {/* 1. Total Logs Ingested */}
      <div className="p-3.5 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col justify-between shadow-sm">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Total Logs</span>
          <Database className="w-4 h-4 text-sky-400" />
        </div>
        <div className="mt-2 flex items-baseline justify-between">
          <span className="text-2xl font-extrabold font-mono text-slate-100">{totalLogs}</span>
          <span className="text-[11px] font-mono text-slate-400">ingested</span>
        </div>
      </div>

      {/* 2. Flagged Anomalies */}
      <div className="p-3.5 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col justify-between shadow-sm">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Flagged Anomalies</span>
          <ShieldAlert className="w-4 h-4 text-rose-400" />
        </div>
        <div className="mt-2 flex items-baseline justify-between">
          <span className="text-2xl font-extrabold font-mono text-rose-400">{flaggedAnomalies}</span>
          <span className="text-[11px] font-mono text-slate-400">score &ge; 0.65</span>
        </div>
      </div>

      {/* 3. Critical Severity */}
      <div className="p-3.5 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col justify-between shadow-sm">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Critical Severity</span>
          <AlertTriangle className="w-4 h-4 text-amber-400" />
        </div>
        <div className="mt-2 flex items-baseline justify-between">
          <span className="text-2xl font-extrabold font-mono text-amber-400">{criticalAnomalies}</span>
          <span className="text-[11px] font-mono text-slate-400">CRITICAL</span>
        </div>
      </div>

      {/* 4. Malformed Logs */}
      <div className="p-3.5 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col justify-between shadow-sm">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Malformed Logs</span>
          <FileX2 className="w-4 h-4 text-purple-400" />
        </div>
        <div className="mt-2 flex items-baseline justify-between">
          <span className="text-2xl font-extrabold font-mono text-purple-400">{malformedLogs}</span>
          <span className="text-[11px] font-mono text-slate-400">provenance</span>
        </div>
      </div>

      {/* 5. Avg Anomaly Score */}
      <div className="p-3.5 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col justify-between shadow-sm col-span-2 md:col-span-1">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Avg Anomaly Score</span>
          <Gauge className="w-4 h-4 text-indigo-400" />
        </div>
        <div className="mt-2 flex items-baseline justify-between">
          <span className="text-2xl font-extrabold font-mono text-indigo-400">{avgScore.toFixed(3)}</span>
          <span className="text-[11px] font-mono text-slate-400">composite</span>
        </div>
      </div>
    </div>
  );
}
