import React from 'react';
import {
  PieChart, Pie, Cell, ResponsiveContainer, Tooltip,
  BarChart, Bar, XAxis, YAxis, CartesianGrid
} from 'recharts';

const SEVERITY_COLORS = {
  INFO: '#38bdf8',      // Sky Blue
  WARN: '#f59e0b',      // Amber
  ERROR: '#f87171',     // Red
  CRITICAL: '#dc2626',  // Deep Red
  UNKNOWN: '#a855f7'    // Purple
};

export default function DashboardCharts({ stats, logs = [], anomalies = [] }) {
  // 1. Severity Distribution
  let severityData = [];
  let totalLogsCount = stats?.total_logs ?? logs.length;

  if (stats?.severity_counts && Object.keys(stats.severity_counts).length > 0) {
    severityData = Object.entries(stats.severity_counts).map(([name, value]) => ({
      name,
      value
    })).filter(d => d.value > 0);
  } else {
    const severityCounts = { INFO: 0, WARN: 0, ERROR: 0, CRITICAL: 0 };
    logs.forEach(log => {
      const sev = log.severity?.toUpperCase() || 'INFO';
      severityCounts[sev] = (severityCounts[sev] || 0) + 1;
    });
    severityData = Object.keys(severityCounts).map(sev => ({
      name: sev,
      value: severityCounts[sev]
    })).filter(d => d.value > 0);
  }

  // 2. Top Sources
  let topSourcesData = [];
  if (stats?.top_sources && stats.top_sources.length > 0) {
    topSourcesData = stats.top_sources;
  } else {
    const sourceCounts = {};
    logs.forEach(log => {
      const src = log.source || 'unknown';
      sourceCounts[src] = (sourceCounts[src] || 0) + 1;
    });
    topSourcesData = Object.keys(sourceCounts)
      .map(src => ({ source: src, count: sourceCounts[src] }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 5);
  }

  // 3. Anomaly Score Distribution Histogram
  const scoreBuckets = [
    { range: '0.65 - 0.70', count: 0 },
    { range: '0.70 - 0.80', count: 0 },
    { range: '0.80 - 0.90', count: 0 },
    { range: '0.90 - 1.00', count: 0 }
  ];

  anomalies.forEach(a => {
    const score = a.anomaly_score;
    if (score >= 0.90) scoreBuckets[3].count++;
    else if (score >= 0.80) scoreBuckets[2].count++;
    else if (score >= 0.70) scoreBuckets[1].count++;
    else if (score >= 0.65) scoreBuckets[0].count++;
  });

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      {/* 1. Log Severity Breakdown */}
      <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col justify-between">
        <div className="flex items-center justify-between mb-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300">Log Severity Breakdown</h4>
          <span className="text-[11px] font-mono text-slate-400">{totalLogsCount} Total</span>
        </div>
        
        <div className="h-44 w-full">
          {severityData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={severityData}
                  cx="50%"
                  cy="50%"
                  innerRadius={42}
                  outerRadius={65}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {severityData.map((entry) => (
                    <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name] || '#64748b'} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '6px', fontSize: '11px' }}
                  itemStyle={{ color: '#f8fafc' }}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-slate-500 text-xs">No log data ingested</div>
          )}
        </div>

        {/* Legend */}
        <div className="flex flex-wrap justify-center gap-3 pt-2 border-t border-slate-800/80">
          {severityData.map((entry) => (
            <div key={entry.name} className="flex items-center space-x-1.5 text-[11px] font-mono text-slate-300">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: SEVERITY_COLORS[entry.name] || '#64748b' }} />
              <span>{entry.name}: <strong className="text-slate-100">{entry.value}</strong></span>
            </div>
          ))}
        </div>
      </div>

      {/* 2. Top Log Sources */}
      <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col justify-between">
        <div className="flex items-center justify-between mb-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300">Top Log Sources</h4>
          <span className="text-[11px] font-mono text-slate-400">By Log Count</span>
        </div>

        <div className="h-48 w-full">
          {topSourcesData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topSourcesData} layout="vertical" margin={{ left: 5, right: 15, top: 5, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
                <XAxis type="number" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis dataKey="source" type="category" stroke="#64748b" tick={{ fill: '#cbd5e1', fontSize: 10, fontFamily: 'monospace' }} width={90} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '6px', fontSize: '11px' }}
                  itemStyle={{ color: '#f8fafc' }}
                />
                <Bar dataKey="count" fill="#6366f1" radius={[0, 3, 3, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-slate-500 text-xs">No log sources available</div>
          )}
        </div>
      </div>

      {/* 3. Anomaly Score Distribution Histogram */}
      <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col justify-between">
        <div className="flex items-center justify-between mb-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300">Score Spread</h4>
          <span className="text-[11px] font-mono text-rose-400 font-semibold">Threshold &ge; 0.65</span>
        </div>

        <div className="h-48 w-full">
          {anomalies.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={scoreBuckets} margin={{ left: -10, right: 10, top: 5, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="range" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '6px', fontSize: '11px' }}
                  itemStyle={{ color: '#f8fafc' }}
                />
                <Bar dataKey="count" fill="#f43f5e" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-slate-500 text-xs">No anomalies flagged yet</div>
          )}
        </div>
      </div>
    </div>
  );
}
