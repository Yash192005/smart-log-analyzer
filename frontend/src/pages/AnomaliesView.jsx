import React from 'react';
import AnomalyCard from '../components/AnomalyCard';
import { ShieldAlert, Filter } from 'lucide-react';

export default function AnomaliesView({ anomalies = [], onSelectAnomaly, minScore, setMinScore }) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900/90 p-3.5 rounded-xl border border-slate-800">
        <div>
          <h2 className="text-base font-bold text-slate-100 flex items-center space-x-2 font-mono">
            <ShieldAlert className="w-4 h-4 text-rose-500" />
            <span>Flagged Anomalies Workspace ({anomalies.length})</span>
          </h2>
          <p className="text-xs text-slate-400">All behavioral anomaly detections matching score threshold &ge; 0.65</p>
        </div>

        {/* Score Threshold Filter */}
        <div className="flex items-center space-x-2 text-xs font-mono">
          <Filter className="w-3.5 h-3.5 text-slate-500" />
          <span className="text-slate-400">Min Score:</span>
          <select
            value={minScore || ''}
            onChange={(e) => setMinScore(e.target.value ? parseFloat(e.target.value) : null)}
            className="bg-slate-950 border border-slate-700/80 rounded-lg px-2.5 py-1 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
          >
            <option value="">All Anomalies (&ge; 0.65)</option>
            <option value="0.70">Score &ge; 0.70</option>
            <option value="0.80">Score &ge; 0.80</option>
            <option value="0.90">Score &ge; 0.90</option>
          </select>
        </div>
      </div>

      {anomalies.length === 0 ? (
        <div className="p-12 text-center text-slate-500 font-mono text-xs bg-slate-900/40 rounded-xl border border-slate-800">
          No flagged anomalies match the selected score threshold.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {anomalies.map((anom) => (
            <AnomalyCard
              key={anom.id}
              anomaly={anom}
              onClick={() => onSelectAnomaly(anom.id)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
