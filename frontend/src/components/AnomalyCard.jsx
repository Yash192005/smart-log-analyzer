import React from 'react';
import { ArrowRight, Sparkles, CheckCircle2, AlertTriangle, ShieldAlert } from 'lucide-react';

const SEVERITY_BADGES = {
  CRITICAL: 'bg-rose-950/80 text-rose-300 border-rose-800/80',
  ERROR: 'bg-amber-950/80 text-amber-300 border-amber-800/80',
  WARN: 'bg-yellow-950/80 text-yellow-300 border-yellow-800/80',
  INFO: 'bg-slate-800 text-slate-300 border-slate-700'
};

export default function AnomalyCard({ anomaly, onClick }) {
  const log = anomaly.log || {};
  const signals = anomaly.contributing_signals || {};
  const methods = anomaly.detection_methods || [];
  const score = anomaly.anomaly_score || 0;
  const severity = log.severity || 'ERROR';

  const formatPercent = (val) => `${Math.round((val || 0) * 100)}%`;

  return (
    <div
      onClick={onClick}
      className="group p-4 rounded-xl bg-slate-900/90 border border-slate-800 hover:border-slate-700 transition cursor-pointer flex flex-col justify-between shadow-sm hover:shadow-md"
    >
      <div>
        {/* Header Row: Score Badge, Severity, Source */}
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center space-x-2">
            <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded border uppercase ${SEVERITY_BADGES[severity] || SEVERITY_BADGES.INFO}`}>
              {severity}
            </span>
            <span className="text-xs font-mono font-semibold text-slate-200">
              {log.source || 'unknown-source'}
            </span>
          </div>

          {/* Anomaly Score Badge */}
          <div className="flex items-center space-x-1 font-mono">
            <span className="text-xs text-slate-400">Score:</span>
            <span className="text-sm font-extrabold text-rose-400 bg-rose-950/40 px-2 py-0.5 rounded border border-rose-900/50">
              {score.toFixed(2)}
            </span>
          </div>
        </div>

        {/* Event Type & Timestamp */}
        <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 mb-3">
          <span className="text-slate-300 font-semibold">{log.event_type}</span>
          <span>{log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : ''}</span>
        </div>

        {/* Flagged Reason Snippet */}
        <p className="text-xs font-mono text-slate-300 bg-slate-950/80 p-2.5 rounded-lg border border-slate-800/80 leading-relaxed mb-3 line-clamp-2">
          {anomaly.flagged_reason}
        </p>

        {/* 5 Sub-Signals Technical Indicators */}
        <div className="grid grid-cols-5 gap-1 text-[10px] font-mono mb-3">
          <div className="p-1 rounded bg-slate-950 text-center border border-slate-800">
            <div className="text-slate-400">Freq</div>
            <div className="font-bold text-indigo-400">{formatPercent(signals.frequency_spike)}</div>
          </div>
          <div className="p-1 rounded bg-slate-950 text-center border border-slate-800">
            <div className="text-slate-400">Z-Score</div>
            <div className="font-bold text-cyan-400">{formatPercent(signals.z_score_deviation)}</div>
          </div>
          <div className="p-1 rounded bg-slate-950 text-center border border-slate-800">
            <div className="text-slate-400">IForest</div>
            <div className="font-bold text-purple-400">{formatPercent(signals.isolation_forest)}</div>
          </div>
          <div className="p-1 rounded bg-slate-950 text-center border border-slate-800">
            <div className="text-slate-400">Rarity</div>
            <div className="font-bold text-amber-400">{formatPercent(signals.source_rarity)}</div>
          </div>
          <div className="p-1 rounded bg-slate-950 text-center border border-slate-800">
            <div className="text-slate-400">Sev</div>
            <div className="font-bold text-rose-400">{formatPercent(signals.severity_signal)}</div>
          </div>
        </div>
      </div>

      {/* Footer Action & AI Status Pill */}
      <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-xs">
        <span className={`text-[10px] font-mono font-semibold px-2 py-0.5 rounded border ${
          anomaly.ai_status === 'COMPLETED' ? 'bg-emerald-950 text-emerald-300 border-emerald-800/60' :
          anomaly.ai_status === 'MOCKED' ? 'bg-purple-950 text-purple-300 border-purple-800/60' :
          anomaly.ai_status === 'FAILED' ? 'bg-rose-950 text-rose-300 border-rose-800/60' :
          'bg-slate-800 text-slate-400 border-slate-700'
        }`}>
          AI: {anomaly.ai_status || 'PENDING'}
        </span>

        <span className="text-indigo-400 font-semibold group-hover:text-indigo-300 flex items-center space-x-1 transition text-xs">
          <span>Investigate</span>
          <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition" />
        </span>
      </div>
    </div>
  );
}
