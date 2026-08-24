import React, { useState } from 'react';
import { X, UploadCloud, FileText, CheckCircle2, AlertTriangle, RefreshCw, ArrowRight, RotateCcw } from 'lucide-react';
import { uploadCSVLogs } from '../api';

export default function CSVUploadModal({ isOpen, onClose, onSuccess }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [summary, setSummary] = useState(null);
  const [dragActive, setDragActive] = useState(false);

  if (!isOpen) return null;

  const handleFileSelect = (file) => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.csv')) {
      setError('Please select a valid CSV dataset file (.csv)');
      setSelectedFile(null);
      return;
    }
    setError(null);
    setSummary(null);
    setSelectedFile(file);
  };

  const handleReset = () => {
    setSelectedFile(null);
    setSummary(null);
    setError(null);
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setError(null);
    try {
      const res = await uploadCSVLogs(selectedFile);
      setSummary(res);
      if (onSuccess) onSuccess(res);
    } catch (err) {
      setError(err.message || 'Failed to upload CSV file.');
    } finally {
      setUploading(false);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return `${bytes} bytes`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-xl w-full max-w-lg shadow-2xl overflow-hidden flex flex-col font-sans">
        
        {/* Header */}
        <div className="p-4 border-b border-slate-800 bg-slate-950/90 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-100 flex items-center space-x-2 font-mono">
              <UploadCloud className="w-4 h-4 text-indigo-400" />
              <span>Import CSV Log Dataset</span>
            </h3>
            <p className="text-[11px] text-slate-400">Upload external CSV logs for validation and persistence.</p>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-slate-200 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Content Body */}
        <div className="p-5 space-y-4 text-xs">
          
          {/* Drag & Drop Area */}
          {!summary && (
            <div
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              className={`p-6 rounded-xl border-2 border-dashed text-center transition cursor-pointer ${
                dragActive ? 'border-indigo-500 bg-indigo-950/20' : 'border-slate-800 bg-slate-950/60 hover:border-slate-700'
              }`}
            >
              <input
                type="file"
                accept=".csv"
                id="csvFileInput"
                className="hidden"
                onChange={(e) => handleFileSelect(e.target.files[0])}
              />
              <label htmlFor="csvFileInput" className="cursor-pointer block space-y-2">
                <UploadCloud className="w-8 h-8 text-indigo-400 mx-auto" />
                <div className="font-semibold text-slate-200">
                  {selectedFile ? selectedFile.name : 'Click to select or drag & drop a CSV file'}
                </div>
                <div className="text-[11px] text-slate-400 font-mono">
                  {selectedFile ? formatFileSize(selectedFile.size) : 'Supports timestamp, source, event_type, severity, message columns'}
                </div>
              </label>
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div className="p-3 rounded-lg bg-rose-950/30 border border-rose-500/40 text-rose-300 flex items-center space-x-2 font-mono">
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Success Ingestion Summary Card */}
          {summary && (
            <div className="p-4 rounded-xl bg-slate-950 border border-emerald-500/40 space-y-3">
              <div className="flex items-center space-x-2 text-emerald-400 font-bold font-mono text-sm">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                <span>CSV Dataset Ingested Successfully!</span>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                <div className="p-2 rounded bg-slate-900 border border-slate-800">
                  <span className="text-slate-400">Total Received:</span>
                  <div className="text-sm font-bold text-slate-100">{summary.total_received} rows</div>
                </div>

                <div className="p-2 rounded bg-slate-900 border border-slate-800">
                  <span className="text-slate-400">Valid Ingested:</span>
                  <div className="text-sm font-bold text-emerald-400">{summary.ingested_count} logs</div>
                </div>

                <div className="p-2 rounded bg-slate-900 border border-slate-800">
                  <span className="text-slate-400">Malformed / Inferred:</span>
                  <div className="text-sm font-bold text-purple-400">{summary.malformed_count} logs</div>
                </div>

                <div className="p-2 rounded bg-slate-900 border border-slate-800">
                  <span className="text-slate-400">Unique Sources:</span>
                  <div className="text-sm font-bold text-sky-400">{summary.sources_count} sources</div>
                </div>
              </div>

              {summary.time_range && (
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800 font-mono text-[11px] text-slate-300">
                  <span>Time Range: </span>
                  <strong className="text-slate-100">{new Date(summary.time_range.start).toLocaleString()}</strong> &rarr; <strong className="text-slate-100">{new Date(summary.time_range.end).toLocaleString()}</strong>
                </div>
              )}

              <div className="p-2.5 rounded bg-indigo-950/40 border border-indigo-500/30 text-indigo-300 font-mono text-[11px] flex items-center justify-between">
                <span>Ingestion complete. View in Log Explorer or:</span>
                <span className="font-bold text-white flex items-center space-x-1">
                  <span>Click "Run Detection"</span>
                  <ArrowRight className="w-3.5 h-3.5 text-indigo-400" />
                </span>
              </div>
            </div>
          )}

        </div>

        {/* Footer Actions */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/60 flex items-center justify-between font-sans">
          {summary ? (
            <>
              <button
                onClick={handleReset}
                className="px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-indigo-300 hover:text-indigo-200 font-semibold transition flex items-center space-x-1.5"
              >
                <RotateCcw className="w-3.5 h-3.5 text-indigo-400" />
                <span>Upload Another CSV</span>
              </button>

              <button
                onClick={onClose}
                className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-bold transition"
              >
                Done
              </button>
            </>
          ) : (
            <>
              <button
                onClick={onClose}
                className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold transition"
              >
                Cancel
              </button>

              <button
                onClick={handleUpload}
                disabled={!selectedFile || uploading}
                className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white font-bold transition flex items-center space-x-1.5"
              >
                {uploading ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                    <span>Uploading &amp; Validating...</span>
                  </>
                ) : (
                  <>
                    <UploadCloud className="w-3.5 h-3.5" />
                    <span>Upload &amp; Ingest CSV</span>
                  </>
                )}
              </button>
            </>
          )}
        </div>

      </div>
    </div>
  );
}
