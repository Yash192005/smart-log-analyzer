import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import DashboardView from './pages/DashboardView';
import LogExplorerView from './pages/LogExplorerView';
import AnomaliesView from './pages/AnomaliesView';
import AnomalyDetailModal from './components/AnomalyDetailModal';
import CSVUploadModal from './components/CSVUploadModal';

import {
  fetchStats,
  fetchLogs,
  fetchAnomalies,
  triggerDetection,
  generateSampleLogs
} from './api';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [stats, setStats] = useState(null);
  const [logsData, setLogsData] = useState({ logs: [], total: 0, page: 1, pageSize: 50, pages: 1 });
  const [anomalies, setAnomalies] = useState([]);
  const [selectedAnomalyId, setSelectedAnomalyId] = useState(null);
  const [isCSVModalOpen, setIsCSVModalOpen] = useState(false);
  const [isOperating, setIsOperating] = useState(false);
  const [loadingLogs, setLoadingLogs] = useState(false);
  const [notification, setNotification] = useState(null);

  // Filters state for Log Explorer
  const [logFilters, setLogFilters] = useState({
    page: 1,
    page_size: 50,
    severity: '',
    source: '',
    event_type: '',
    is_malformed: '',
    is_anomalous: '',
    search: ''
  });

  const [minScore, setMinScore] = useState(null);

  useEffect(() => {
    loadDashboardData();
  }, []);

  useEffect(() => {
    loadLogExplorerData();
  }, [logFilters]);

  useEffect(() => {
    loadAnomaliesData();
  }, [minScore]);

  const loadDashboardData = async () => {
    try {
      const statsRes = await fetchStats();
      setStats(statsRes);

      const logsRes = await fetchLogs({ page: 1, page_size: 500 });
      setLogsData(logsRes);

      const anomaliesRes = await fetchAnomalies({ page_size: 100 });
      setAnomalies(anomaliesRes.anomalies || []);
    } catch (err) {
      console.error('Failed to load dashboard data:', err);
    }
  };

  const loadLogExplorerData = async () => {
    setLoadingLogs(true);
    try {
      const res = await fetchLogs(logFilters);
      setLogsData(res);
    } catch (err) {
      console.error('Failed to load logs:', err);
    } finally {
      setLoadingLogs(false);
    }
  };

  const loadAnomaliesData = async () => {
    try {
      const res = await fetchAnomalies({ min_score: minScore, page_size: 100 });
      setAnomalies(res.anomalies || []);
    } catch (err) {
      console.error('Failed to load anomalies:', err);
    }
  };

  const showNotification = (msg, type = 'info') => {
    setNotification({ msg, type });
    setTimeout(() => setNotification(null), 4000);
  };

  const handleLoadDemoDataset = async () => {
    setIsOperating(true);
    try {
      const res = await generateSampleLogs();
      showNotification(`Successfully ingested ${res.ingested_count} demo logs (${res.malformed_count} malformed).`, 'success');
      await loadDashboardData();
    } catch (err) {
      showNotification(`Failed to load demo dataset: ${err.message}`, 'error');
    } finally {
      setIsOperating(false);
    }
  };

  const handleCSVUploadSuccess = async (res) => {
    showNotification(`CSV dataset ingested: ${res.ingested_count} logs from ${res.filename}. Switched to Log Explorer.`, 'success');
    await loadDashboardData();
    // Automatically switch to Log Explorer view to show newly uploaded dataset
    setActiveTab('logs');
  };

  const handleRunDetection = async () => {
    setIsOperating(true);
    try {
      const res = await triggerDetection(true);
      showNotification(`Detection scan completed! Flagged ${res.anomalies_detected} anomalies.`, 'success');
      await loadDashboardData();
    } catch (err) {
      showNotification(`Detection execution failed: ${err.message}`, 'error');
    } finally {
      setIsOperating(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#090d16] text-slate-100 font-sans">
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onLoadDemo={handleLoadDemoDataset}
        onOpenCSVModal={() => setIsCSVModalOpen(true)}
        onRunDetection={handleRunDetection}
        isOperating={isOperating}
        stats={stats}
      />

      {notification && (
        <div className={`fixed top-16 right-6 z-40 px-4 py-3 rounded-xl shadow-2xl border text-xs font-semibold flex items-center space-x-2 transition ${
          notification.type === 'success' ? 'bg-emerald-950 text-emerald-300 border-emerald-500/40' :
          notification.type === 'error' ? 'bg-rose-950 text-rose-300 border-rose-500/40' :
          'bg-indigo-950 text-indigo-300 border-indigo-500/40'
        }`}>
          <span>{notification.msg}</span>
        </div>
      )}

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-4">
        {activeTab === 'dashboard' && (
          <DashboardView
            stats={stats}
            logs={logsData.logs}
            anomalies={anomalies}
            onSelectAnomaly={(id) => setSelectedAnomalyId(id)}
            onViewAllLogs={() => setActiveTab('logs')}
            onViewAllAnomalies={() => setActiveTab('anomalies')}
          />
        )}

        {activeTab === 'logs' && (
          <LogExplorerView
            logs={logsData.logs}
            total={logsData.total}
            page={logsData.page}
            pageSize={logsData.pageSize}
            pages={logsData.pages}
            filters={logFilters}
            setFilters={setLogFilters}
            onSelectAnomaly={(id) => setSelectedAnomalyId(id)}
            loading={loadingLogs}
          />
        )}

        {activeTab === 'anomalies' && (
          <AnomaliesView
            anomalies={anomalies}
            onSelectAnomaly={(id) => setSelectedAnomalyId(id)}
            minScore={minScore}
            setMinScore={setMinScore}
          />
        )}
      </main>

      {/* Anomaly Detail Workspace Modal */}
      {selectedAnomalyId && (
        <AnomalyDetailModal
          anomalyId={selectedAnomalyId}
          onClose={() => {
            setSelectedAnomalyId(null);
            loadDashboardData();
          }}
        />
      )}

      {/* CSV Upload Dataset Modal */}
      <CSVUploadModal
        isOpen={isCSVModalOpen}
        onClose={() => setIsCSVModalOpen(false)}
        onSuccess={handleCSVUploadSuccess}
      />
    </div>
  );
}
