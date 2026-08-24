import React from 'react';
import { Shield, Database, Play, Activity, Layers, AlertCircle, UploadCloud } from 'lucide-react';

export default function Navbar({
  activeTab,
  setActiveTab,
  onLoadDemo,
  onOpenCSVModal,
  onRunDetection,
  isOperating,
  stats
}) {
  return (
    <header className="bg-slate-900/95 border-b border-slate-800/80 sticky top-0 z-30 backdrop-blur-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-14">
          
          {/* Product Brand & SRE Badge */}
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 rounded-lg bg-indigo-950 border border-indigo-500/40 flex items-center justify-center text-indigo-400 shadow-sm">
              <Activity className="w-4 h-4" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-sm tracking-tight text-slate-100 font-mono">
                  Smart Log Analyzer
                </span>
                <span className="px-1.5 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-wider bg-slate-800 text-indigo-300 border border-slate-700 rounded">
                  SRE Engine
                </span>
              </div>
              <p className="text-[11px] text-slate-400 hidden sm:block">
                Algorithmic Anomaly Detection &amp; Post-Detection AI Root Cause Analysis
              </p>
            </div>
          </div>

          {/* Navigation Tabs */}
          <nav className="flex items-center space-x-1 bg-slate-950/60 p-1 rounded-lg border border-slate-800">
            <button
              onClick={() => setActiveTab('dashboard')}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition flex items-center space-x-1.5 ${
                activeTab === 'dashboard'
                  ? 'bg-slate-800 text-slate-100 border border-slate-700/80 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/40'
              }`}
            >
              <Layers className="w-3.5 h-3.5 text-indigo-400" />
              <span>Dashboard</span>
            </button>

            <button
              onClick={() => setActiveTab('logs')}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition flex items-center space-x-1.5 ${
                activeTab === 'logs'
                  ? 'bg-slate-800 text-slate-100 border border-slate-700/80 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/40'
              }`}
            >
              <Database className="w-3.5 h-3.5 text-sky-400" />
              <span>Log Explorer</span>
              {stats?.total_logs > 0 && (
                <span className="ml-1 px-1.5 py-0.2 text-[10px] font-mono rounded-full bg-slate-900 text-slate-300 border border-slate-700">
                  {stats.total_logs}
                </span>
              )}
            </button>

            <button
              onClick={() => setActiveTab('anomalies')}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition flex items-center space-x-1.5 ${
                activeTab === 'anomalies'
                  ? 'bg-slate-800 text-slate-100 border border-slate-700/80 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/40'
              }`}
            >
              <AlertCircle className="w-3.5 h-3.5 text-rose-400" />
              <span>Flagged Anomalies</span>
              {stats?.total_anomalies > 0 && (
                <span className="ml-1 px-1.5 py-0.2 text-[10px] font-mono rounded-full bg-rose-950 text-rose-300 border border-rose-800/60">
                  {stats.total_anomalies}
                </span>
              )}
            </button>
          </nav>

          {/* Action Workflow Buttons */}
          <div className="flex items-center space-x-2">
            <button
              onClick={onOpenCSVModal}
              disabled={isOperating}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 border border-slate-700 text-indigo-300 hover:text-indigo-200 transition disabled:opacity-50 flex items-center space-x-1.5 shadow-sm"
            >
              <UploadCloud className="w-3.5 h-3.5 text-indigo-400" />
              <span className="hidden sm:inline">Import CSV Dataset</span>
              <span className="sm:hidden">CSV</span>
            </button>

            <button
              onClick={onLoadDemo}
              disabled={isOperating}
              className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-400 hover:text-slate-200 transition disabled:opacity-50 flex items-center space-x-1"
              title="Load predefined synthetic demo dataset"
            >
              <Database className="w-3.5 h-3.5 text-slate-500" />
              <span className="hidden md:inline">Demo</span>
            </button>

            <button
              onClick={onRunDetection}
              disabled={isOperating}
              className="px-3 py-1.5 rounded-lg text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition disabled:opacity-50 flex items-center space-x-1.5 shadow-sm shadow-indigo-950"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>Run Detection</span>
            </button>
          </div>

        </div>
      </div>
    </header>
  );
}
