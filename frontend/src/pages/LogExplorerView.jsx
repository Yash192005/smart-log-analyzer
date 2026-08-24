import React from 'react';
import LogTable from '../components/LogTable';

export default function LogExplorerView({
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
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-100 font-mono">Log Explorer</h2>
          <p className="text-xs text-slate-400">Search, filter, and inspect raw ingested log records and validation provenance.</p>
        </div>
      </div>

      <LogTable
        logs={logs}
        total={total}
        page={page}
        pageSize={pageSize}
        pages={pages}
        filters={filters}
        setFilters={setFilters}
        onSelectAnomaly={onSelectAnomaly}
        loading={loading}
      />
    </div>
  );
}
