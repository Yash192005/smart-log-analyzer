const API_BASE = '/api';

export async function fetchStats() {
  const res = await fetch(`${API_BASE}/anomalies/stats`);
  if (!res.ok) throw new Error(`Stats fetch failed: ${res.statusText}`);
  return res.json();
}

export async function fetchLogs(params = {}) {
  const query = new URLSearchParams();
  if (params.page) query.append('page', params.page);
  if (params.page_size) query.append('page_size', params.page_size);
  if (params.severity) query.append('severity', params.severity);
  if (params.source) query.append('source', params.source);
  if (params.event_type) query.append('event_type', params.event_type);
  if (params.is_malformed !== undefined && params.is_malformed !== '') {
    query.append('is_malformed', params.is_malformed);
  }
  if (params.is_anomalous !== undefined && params.is_anomalous !== '') {
    query.append('is_anomalous', params.is_anomalous);
  }
  if (params.search) query.append('search', params.search);

  const res = await fetch(`${API_BASE}/logs?${query.toString()}`);
  if (!res.ok) throw new Error(`Logs fetch failed: ${res.statusText}`);
  return res.json();
}

export async function fetchAnomalies(params = {}) {
  const query = new URLSearchParams();
  if (params.page) query.append('page', params.page);
  if (params.page_size) query.append('page_size', params.page_size);
  if (params.min_score) query.append('min_score', params.min_score);
  if (params.search) query.append('search', params.search);

  const res = await fetch(`${API_BASE}/anomalies?${query.toString()}`);
  if (!res.ok) throw new Error(`Anomalies fetch failed: ${res.statusText}`);
  return res.json();
}

export async function fetchAnomalyById(id) {
  const res = await fetch(`${API_BASE}/anomalies/${id}`);
  if (!res.ok) throw new Error(`Anomaly lookup failed: ${res.statusText}`);
  return res.json();
}

export async function triggerDetection(forceRescan = false) {
  const res = await fetch(`${API_BASE}/anomalies/detect?force_rescan=${forceRescan}`, {
    method: 'POST'
  });
  if (!res.ok) throw new Error(`Detection execution failed: ${res.statusText}`);
  return res.json();
}

export async function generateSampleLogs() {
  const res = await fetch(`${API_BASE}/logs/generate-sample`, {
    method: 'POST'
  });
  if (!res.ok) throw new Error(`Sample dataset generation failed: ${res.statusText}`);
  return res.json();
}

export async function uploadCSVLogs(file) {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${API_BASE}/logs/upload-csv`, {
    method: 'POST',
    body: formData
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || `CSV Upload failed: ${res.statusText}`);
  }

  return res.json();
}

export async function ingestRawLogs(payload) {
  const res = await fetch(`${API_BASE}/logs/ingest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: typeof payload === 'string' ? payload : JSON.stringify(payload)
  });
  if (!res.ok) throw new Error(`Log ingestion failed: ${res.statusText}`);
  return res.json();
}

export async function analyzeAnomalyAI(id, useMock = false) {
  const res = await fetch(`${API_BASE}/anomalies/${id}/analyze-ai?use_mock=${useMock}`, {
    method: 'POST'
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `AI Analysis failed: ${res.statusText}`);
  }
  return res.json();
}
