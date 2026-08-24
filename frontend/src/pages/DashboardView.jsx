import React from 'react';
import MetricCards from '../components/MetricCards';
import DashboardCharts from '../components/DashboardCharts';
import AnomalyCard from '../components/AnomalyCard';
import { ShieldAlert, ArrowRight } from 'lucide-react';

export default function DashboardView({
  stats,
  logs = [],
  anomalies = [],
  onSelectAnomaly,
  onViewAllLogs,
  onViewAllAnomalies
}) {
  const recentAnomalies = anomalies.slice(0, 6);

  return (
    <div className="space-y-4">
      {/* KPI Metric Counters */}
      <MetricCards stats={stats} />

      {/* Recharts Visualizations */}
      <DashboardCharts stats={stats} logs={logs} anomalies={anomalies} />

      {/* Recent Flagged Anomalies Alert Feed */}
      <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200 font-mono flex items-center space-x-2">
              <ShieldAlert className="w-4 h-4 text-rose-500" />
              <span>Recent Flagged Anomalies</span>
            </h3>
            <p className="text-[11px] text-slate-400">Algorithmic detection results matching score threshold &ge; 0.65</p>
          </div>

          <button
            onClick={onViewAllAnomalies}
            className="text-xs font-semibold text-indigo-400 hover:text-indigo-300 transition flex items-center space-x-1 font-mono"
          >
            <span>View All ({anomalies.length})</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {recentAnomalies.length === 0 ? (
          <div className="p-8 text-center text-slate-500 font-mono text-xs bg-slate-950/40 rounded-lg border border-slate-800/60">
            No anomalies flagged yet. Click "Load Demo Dataset" and then "Run Detection" to simulate live evaluation.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {recentAnomalies.map((anom) => (
              <AnomalyCard
                key={anom.id}
                anomaly={anom}
                onClick={() => onSelectAnomaly(anom.id)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
