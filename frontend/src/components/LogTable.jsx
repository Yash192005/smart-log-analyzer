import React from 'react';
import { Search, Filter, AlertTriangle, ShieldAlert, FileText, ChevronLeft, ChevronRight } from 'lucide-react';

const SEVERITY_TEXT_COLORS = {
  CRITICAL: 'text-rose-400 font-bold',
  ERROR: 'text-amber-400 font-bold',
  WARN: 'text-yellow-400 font-semibold',
  INFO: 'text-slate-300',
  UNKNOWN: 'text-purple-400'
};

export default function LogTable({
  logs = [],
  total = 0,
  page = 1,
  pageSize = 50,
  pages = 1,
  filters,
  setFilters,
  onSelectAnomaly,
  loading
}) {
  const handleFilterChange = (key, value) => {
    setFilters({ ...filters, page: 1, [key]: value });
  };

  return (
    <div className="space-y-3">
      {/* Search & Filter Toolbar */}
      <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-wrap items-center justify-between gap-3 text-xs">
        
        {/* Search Input */}
        <div className="relative flex-1 min-w-[240px]">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
          <input
            type="text"
            placeholder="Search log messages, sources, raw payload..."
            value={filters.search || ''}
            onChange={(e) => handleFilterChange('search', e.target.value)}
            className="w-full bg-slate-950 border border-slate-700/80 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
          />
        </div>

        {/* Filter Dropdowns */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Severity */}
          <select
            value={filters.severity || ''}
            onChange={(e) => handleFilterChange('severity', e.target.value)}
            className="bg-slate-950 border border-slate-700/80 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 font-mono"
          >
            <option value="">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="ERROR">ERROR</option>
            <option value="WARN">WARN</option>
            <option value="INFO">INFO</option>
          </select>

          {/* Anomaly Filter */}
          <select
            value={filters.is_anomalous || ''}
            onChange={(e) => handleFilterChange('is_anomalous', e.target.value)}
            className="bg-slate-950 border border-slate-700/80 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 font-mono"
          >
            <option value="">All Statuses</option>
            <option value="true">Anomalous Only (&ge; 0.65)</option>
            <option value="false">Normal Only</option>
          </select>

          {/* Data Quality Filter */}
          <select
            value={filters.is_malformed || ''}
            onChange={(e) => handleFilterChange('is_malformed', e.target.value)}
            className="bg-slate-950 border border-slate-700/80 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 font-mono"
          >
            <option value="">All Quality</option>
            <option value="true">Malformed / Inferred Only</option>
          </select>
        </div>
      </div>

      {/* High-Density Data Grid Table */}
      <div className="rounded-xl bg-slate-900/90 border border-slate-800 overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300 font-mono border-collapse">
            <thead className="bg-slate-950 text-slate-400 uppercase font-semibold text-[10px] tracking-wider border-b border-slate-800">
              <tr>
                <th className="p-2.5 pl-4">Timestamp</th>
                <th className="p-2.5">Severity</th>
                <th className="p-2.5">Source</th>
                <th className="p-2.5">Event Type</th>
                <th className="p-2.5">Message / Raw Data</th>
                <th className="p-2.5 text-right pr-4">Score / Evidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {loading ? (
                <tr>
                  <td colSpan="6" className="p-8 text-center text-slate-500 font-sans text-xs">
                    Loading log entries...
                  </td>
                </tr>
              ) : logs.length === 0 ? (
                <tr>
                  <td colSpan="6" className="p-8 text-center text-slate-500 font-sans text-xs">
                    No log records match the selected filter criteria.
                  </td>
                </tr>
              ) : (
                logs.map((log) => {
                  const anomaly = log.anomaly;
                  const isAnom = Boolean(anomaly);

                  return (
                    <tr
                      key={log.id}
                      className={`hover:bg-slate-800/40 transition ${
                        isAnom ? 'bg-rose-950/20 border-l-2 border-l-rose-500' : ''
                      }`}
                    >
                      {/* Timestamp & Provenance */}
                      <td className="p-2.5 pl-4 whitespace-nowrap">
                        <div className="flex items-center space-x-1.5">
                          <span>{new Date(log.timestamp).toLocaleString()}</span>
                          {log.is_malformed && (
                            <span className="px-1 py-0.2 text-[9px] rounded bg-purple-950 text-purple-300 border border-purple-800/60 font-semibold" title="Missing timestamp inferred by validation parser">
                              INFERRED TS
                            </span>
                          )}
                        </div>
                      </td>

                      {/* Severity */}
                      <td className="p-2.5 whitespace-nowrap">
                        <span className={SEVERITY_TEXT_COLORS[log.severity] || 'text-slate-300'}>
                          {log.severity}
                        </span>
                      </td>

                      {/* Source */}
                      <td className="p-2.5 whitespace-nowrap text-slate-200 font-semibold">
                        {log.source}
                      </td>

                      {/* Event Type */}
                      <td className="p-2.5 whitespace-nowrap text-slate-300">
                        {log.event_type}
                      </td>

                      {/* Message */}
                      <td className="p-2.5 truncate max-w-md text-slate-300" title={log.message}>
                        {log.message}
                      </td>

                      {/* Score / Anomaly Badge */}
                      <td className="p-2.5 text-right pr-4 whitespace-nowrap">
                        {isAnom ? (
                          <button
                            onClick={() => onSelectAnomaly(anomaly.id)}
                            className="inline-flex items-center space-x-1.5 px-2 py-0.5 rounded bg-rose-950/80 hover:bg-rose-900/80 text-rose-300 border border-rose-800/80 text-[11px] font-bold transition"
                          >
                            <ShieldAlert className="w-3 h-3 text-rose-400" />
                            <span>Score {anomaly.anomaly_score?.toFixed(2)}</span>
                          </button>
                        ) : (
                          <span className="text-[11px] text-slate-500 font-sans">Normal</span>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Bar */}
        <div className="p-3 border-t border-slate-800 bg-slate-950/60 flex items-center justify-between text-xs font-mono">
          <span className="text-slate-400">
            Showing Page <strong className="text-slate-200">{page}</strong> of <strong className="text-slate-200">{pages}</strong> ({total} total logs)
          </span>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => setFilters({ ...filters, page: Math.max(1, page - 1) })}
              disabled={page <= 1}
              className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-300 transition flex items-center space-x-1"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              <span>Prev</span>
            </button>

            <button
              onClick={() => setFilters({ ...filters, page: Math.min(pages, page + 1) })}
              disabled={page >= pages}
              className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-300 transition flex items-center space-x-1"
            >
              <span>Next</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
