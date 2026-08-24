import React, { useState, useEffect } from 'react';
import { X, ShieldAlert, Cpu, Sparkles, RefreshCw, FileText, Clock, AlertTriangle, ArrowRight, Activity, Terminal } from 'lucide-react';
import { fetchAnomalyById, analyzeAnomalyAI } from '../api';

export default function AnomalyDetailModal({ anomalyId, onClose }) {
  const [anomaly, setAnomaly] = useState(null);
  const [loading, setLoading] = useState(true);
  const [aiAnalyzing, setAiAnalyzing] = useState(false);
  const [useMock, setUseMock] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (anomalyId) {
      loadAnomalyDetails();
    }
  }, [anomalyId]);

  const loadAnomalyDetails = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAnomalyById(anomalyId);
      setAnomaly(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunAI = async () => {
    setAiAnalyzing(true);
    setError(null);
    try {
      const updated = await analyzeAnomalyAI(anomalyId, useMock);
      setAnomaly(updated);
    } catch (err) {
      setError(err.message);
      await loadAnomalyDetails();
    } finally {
      setAiAnalyzing(false);
    }
  };

  if (!anomalyId) return null;

  const log = anomaly?.log || {};
  const signals = anomaly?.contributing_signals || {};
  const methods = anomaly?.detection_methods || [];
  const contextLogs = anomaly?.context_logs || [];

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
      <div className="bg-slate-900 border border-slate-800 rounded-xl w-full max-w-5xl max-h-[90vh] overflow-y-auto shadow-2xl flex flex-col">
        
        {/* Modal Header & Conceptual Pipeline Flow */}
        <div className="p-4 border-b border-slate-800 bg-slate-950/90 flex items-center justify-between sticky top-0 z-20">
          <div>
            {/* Conceptual Separation Banner */}
            <div className="flex items-center space-x-1.5 text-[10px] font-mono text-slate-400 mb-1">
              <span className="text-slate-300">RAW LOG</span>
              <ArrowRight className="w-3 h-3 text-slate-600" />
              <span className="text-slate-300">ALGORITHMIC DETECTION</span>
              <ArrowRight className="w-3 h-3 text-slate-600" />
              <span className="font-bold text-rose-400">EVIDENCE</span>
              <ArrowRight className="w-3 h-3 text-slate-600" />
              <span className="text-indigo-400 font-bold">GEMINI INVESTIGATION</span>
            </div>

            <h2 className="text-base font-bold text-slate-100 flex items-center space-x-2">
              <ShieldAlert className="w-4 h-4 text-rose-500" />
              <span>Incident Evidence Workspace (Anomaly #{anomalyId})</span>
            </h2>
          </div>

          <button
            onClick={onClose}
            className="p-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-slate-200 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Content */}
        {loading ? (
          <div className="p-12 text-center text-slate-500 font-mono text-xs">
            Loading anomaly evidence context from database...
          </div>
        ) : error && !anomaly ? (
          <div className="p-8 text-center text-rose-400 bg-rose-950/20 border border-rose-900/50 m-6 rounded-xl text-xs">
            {error}
          </div>
        ) : (
          <div className="p-5 space-y-5 flex-1 text-xs">
            
            {/* 1. Score & Algorithmic Detection Reason */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Anomaly Score Display */}
              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 flex flex-col justify-between">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400 font-semibold">
                    Composite Anomaly Score
                  </span>
                  <div className="flex items-baseline space-x-2 mt-2">
                    <span className="text-3xl font-extrabold font-mono text-rose-500">
                      {anomaly.anomaly_score?.toFixed(2)}
                    </span>
                    <span className="text-xs font-mono text-slate-500">/ 1.00</span>
                  </div>
                </div>

                <div className="mt-3 pt-2 border-t border-slate-800/80 flex items-center justify-between text-[11px] font-mono">
                  <span className="text-slate-400">Decision Threshold</span>
                  <span className="text-rose-400 font-semibold">&ge; 0.65</span>
                </div>
              </div>

              {/* Algorithmic Reason */}
              <div className="md:col-span-2 p-4 rounded-xl bg-slate-950 border border-slate-800 flex flex-col justify-between">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400 font-semibold">
                    Algorithmic Detection Reason
                  </span>
                  <p className="text-xs font-mono text-slate-200 mt-2 bg-slate-900/80 p-2.5 rounded-lg border border-slate-800 leading-relaxed">
                    {anomaly.flagged_reason}
                  </p>
                </div>

                <div className="mt-2 flex items-center space-x-2">
                  <span className="text-[11px] text-slate-400 font-mono">Triggered Sub-Detectors:</span>
                  <div className="flex flex-wrap gap-1">
                    {methods.map((method, i) => (
                      <span key={i} className="text-[10px] font-mono px-2 py-0.5 rounded bg-indigo-950 text-indigo-300 border border-indigo-800/50">
                        {method}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            {/* 2. Multi-Signal Formula Evidence Breakdown */}
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300 font-mono">
                  Multi-Signal Evidence Breakdown
                </h3>
                <span className="text-[11px] text-slate-400 font-mono">
                  Score = 0.25S<sub>freq</sub> + 0.25S<sub>zscore</sub> + 0.20S<sub>iforest</sub> + 0.15S<sub>rarity</sub> + 0.15S<sub>sev</sub>
                </span>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                {/* S_freq */}
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800">
                  <div className="flex justify-between items-center text-[11px] font-mono text-slate-400 mb-1">
                    <span>Freq Spike</span>
                    <span className="text-indigo-400 font-bold">25%</span>
                  </div>
                  <div className="text-base font-mono font-bold text-slate-100 mb-1">
                    {(signals.frequency_spike || 0).toFixed(2)}
                  </div>
                  <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-indigo-500 h-full" style={{ width: `${(signals.frequency_spike || 0) * 100}%` }} />
                  </div>
                </div>

                {/* S_zscore */}
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800">
                  <div className="flex justify-between items-center text-[11px] font-mono text-slate-400 mb-1">
                    <span>Z-Score</span>
                    <span className="text-cyan-400 font-bold">25%</span>
                  </div>
                  <div className="text-base font-mono font-bold text-slate-100 mb-1">
                    {(signals.z_score_deviation || 0).toFixed(2)}
                  </div>
                  <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-cyan-500 h-full" style={{ width: `${(signals.z_score_deviation || 0) * 100}%` }} />
                  </div>
                </div>

                {/* S_iforest */}
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800">
                  <div className="flex justify-between items-center text-[11px] font-mono text-slate-400 mb-1">
                    <span>IForest</span>
                    <span className="text-purple-400 font-bold">20%</span>
                  </div>
                  <div className="text-base font-mono font-bold text-slate-100 mb-1">
                    {(signals.isolation_forest || 0).toFixed(2)}
                  </div>
                  <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-purple-500 h-full" style={{ width: `${(signals.isolation_forest || 0) * 100}%` }} />
                  </div>
                </div>

                {/* S_rarity */}
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800">
                  <div className="flex justify-between items-center text-[11px] font-mono text-slate-400 mb-1">
                    <span>Rarity</span>
                    <span className="text-amber-400 font-bold">15%</span>
                  </div>
                  <div className="text-base font-mono font-bold text-slate-100 mb-1">
                    {(signals.source_rarity || 0).toFixed(2)}
                  </div>
                  <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-amber-500 h-full" style={{ width: `${(signals.source_rarity || 0) * 100}%` }} />
                  </div>
                </div>

                {/* S_severity */}
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800 col-span-2 md:col-span-1">
                  <div className="flex justify-between items-center text-[11px] font-mono text-slate-400 mb-1">
                    <span>Severity</span>
                    <span className="text-rose-400 font-bold">15%</span>
                  </div>
                  <div className="text-base font-mono font-bold text-slate-100 mb-1">
                    {(signals.severity_signal || 0).toFixed(2)}
                  </div>
                  <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-rose-500 h-full" style={{ width: `${(signals.severity_signal || 0) * 100}%` }} />
                  </div>
                </div>
              </div>
            </div>

            {/* 3. Original Raw Payload & Provenance */}
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300 font-mono mb-2 flex items-center space-x-2">
                <FileText className="w-3.5 h-3.5 text-sky-400" />
                <span>Original Untouched Payload &amp; Data Provenance</span>
              </h3>

              <div className="space-y-2 font-mono text-xs">
                <div className="flex flex-wrap gap-4 text-slate-400 text-[11px]">
                  <span>Source: <strong className="text-slate-200">{log.source}</strong></span>
                  <span>Event Type: <strong className="text-slate-200">{log.event_type}</strong></span>
                  <span>Severity: <strong className="text-slate-200">{log.severity}</strong></span>
                  <span>Provenance: <strong className="text-sky-400">{log.timestamp_provenance}</strong></span>
                </div>

                <pre className="p-3 rounded-lg bg-slate-900 text-xs font-mono text-sky-300 border border-slate-800 overflow-x-auto whitespace-pre-wrap">
                  {log.raw_data || log.message}
                </pre>
              </div>
            </div>

            {/* 4. Surrounding Context Timeline (±5 Logs) */}
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300 font-mono mb-2 flex items-center space-x-2">
                <Clock className="w-3.5 h-3.5 text-amber-400" />
                <span>Surrounding Context Timeline (&plusmn;5 Logs)</span>
              </h3>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs font-mono">
                  <thead className="bg-slate-900 text-slate-400 uppercase text-[10px] border-b border-slate-800">
                    <tr>
                      <th className="p-2">Time</th>
                      <th className="p-2">Severity</th>
                      <th className="p-2">Source</th>
                      <th className="p-2">Event</th>
                      <th className="p-2">Message</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/40">
                    {contextLogs.map((cl) => {
                      const isTarget = cl.id === log.id;
                      return (
                        <tr key={cl.id} className={isTarget ? 'bg-rose-950/40 text-rose-200 font-bold border-l-2 border-l-rose-500' : 'hover:bg-slate-900/40 text-slate-300'}>
                          <td className="p-2 whitespace-nowrap">{new Date(cl.timestamp).toLocaleTimeString()}</td>
                          <td className="p-2">{cl.severity}</td>
                          <td className="p-2">{cl.source}</td>
                          <td className="p-2">{cl.event_type}</td>
                          <td className="p-2 truncate max-w-sm">{cl.message}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            {/* 5. Post-Detection Gemini AI Investigation Panel */}
            <div className="p-4 rounded-xl bg-slate-950 border border-indigo-500/30 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
                <div className="flex items-center space-x-2">
                  <Sparkles className="w-4 h-4 text-indigo-400" />
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200 font-mono">
                    Post-Detection Gemini AI Root-Cause Report
                  </h3>
                </div>

                {/* AI Controls */}
                <div className="flex items-center space-x-3">
                  <label className="flex items-center space-x-1.5 text-xs text-slate-400 font-mono cursor-pointer">
                    <input
                      type="checkbox"
                      checked={useMock}
                      onChange={(e) => setUseMock(e.target.checked)}
                      className="rounded bg-slate-950 border-slate-700 text-indigo-600 focus:ring-indigo-500"
                    />
                    <span>Force Mock Mode</span>
                  </label>

                  <button
                    onClick={handleRunAI}
                    disabled={aiAnalyzing}
                    className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white shadow transition disabled:opacity-50"
                  >
                    {aiAnalyzing ? (
                      <>
                        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                        <span>Running AI...</span>
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-3.5 h-3.5" />
                        <span>{anomaly.ai_status === 'COMPLETED' || anomaly.ai_status === 'MOCKED' ? 'Re-run AI' : 'Analyze with AI'}</span>
                      </>
                    )}
                  </button>
                </div>
              </div>

              {/* Status Badge */}
              <div className="mb-3">
                <span className={`text-[10px] font-mono font-semibold px-2 py-0.5 rounded border ${
                  anomaly.ai_status === 'COMPLETED' ? 'bg-emerald-950 text-emerald-300 border-emerald-800/60' :
                  anomaly.ai_status === 'MOCKED' ? 'bg-purple-950 text-purple-300 border-purple-800/60' :
                  anomaly.ai_status === 'FAILED' ? 'bg-rose-950 text-rose-300 border-rose-800/60' :
                  'bg-slate-800 text-slate-400 border-slate-700'
                }`}>
                  AI Status: {anomaly.ai_status || 'PENDING'}
                </span>
              </div>

              {/* Error Alert with Retry */}
              {anomaly.ai_status === 'FAILED' && (
                <div className="p-3 rounded-lg bg-rose-950/30 border border-rose-500/40 text-rose-300 text-xs mb-3 flex items-center justify-between font-mono">
                  <div className="flex items-center space-x-2">
                    <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
                    <span>{anomaly.ai_error_message || 'Gemini API call failed.'}</span>
                  </div>
                  <button
                    onClick={handleRunAI}
                    className="px-2.5 py-1 rounded bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold"
                  >
                    Retry
                  </button>
                </div>
              )}

              {/* AI Structured Content */}
              {anomaly.ai_explanation ? (
                <div className="space-y-3 text-xs text-slate-200">
                  <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                    <h4 className="font-semibold text-indigo-300 font-mono mb-1">Plain-English Explanation</h4>
                    <p className="leading-relaxed">{anomaly.ai_explanation}</p>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                    <h4 className="font-semibold text-purple-300 font-mono mb-1">Likely Root Cause</h4>
                    <p className="leading-relaxed">{anomaly.ai_root_cause}</p>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                    <h4 className="font-semibold text-emerald-300 font-mono mb-1">Recommended Action Steps</h4>
                    <div className="whitespace-pre-wrap leading-relaxed font-mono text-[11px] text-slate-300">
                      {anomaly.ai_recommended_steps}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-4 text-center text-slate-500 text-xs bg-slate-900/60 rounded-lg border border-slate-800 font-mono">
                  Click "Analyze with AI" to trigger post-detection Google Gemini AI investigation for this anomaly.
                </div>
              )}
            </div>

          </div>
        )}
      </div>
    </div>
  );
}
