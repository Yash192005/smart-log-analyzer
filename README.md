# Smart Log Analyzer & Anomaly Detector
> **Explainable AI Log Investigation Engine**
> Full-Stack Hackathon Project: Algorithmic Detection + Evidence Persistence + Post-Detection Gemini AI Investigation.

---

## 🌟 Key Differentiators & Product Vision

1. **Algorithms Detect, Evidence Explains, AI Investigates**:
   - **Custom Non-AI Engine**: LLMs do **NOT** decide whether a log is anomalous. Detection is 100% deterministic using a 5-signal statistical and ML engine ($S_{\text{freq}}$, $S_{\text{zscore}}$, $S_{\text{iforest}}$, $S_{\text{rarity}}$, $S_{\text{severity}}$).
   - **Post-Detection AI**: Google Gemini AI (`google-genai` SDK) is invoked strictly **after** an anomaly has been flagged and persisted. Gemini receives the pre-calculated numeric signals, flagged reason, and $\pm 5$ surrounding context timeline logs to provide root cause analysis and actionable next steps.
   - **Resilience**: The system remains 100% functional even if the Gemini API is down, rate-limited, or unconfigured (`ai_status = FAILED` or `MOCKED`).

2. **Data Provenance & Quality Preservation**:
   - Original log payloads are preserved untouched in `raw_data`.
   - Missing timestamps are imputed but explicitly tagged with `timestamp_provenance = "INFERRED"` and `is_malformed = TRUE`. Data quality defects are strictly decoupled from behavioral anomalies.

---

## 📐 System Architecture & Data Flow

```
[Raw Log Ingestion] 
       ↓ (POST /api/logs/ingest or /api/logs/generate-sample)
[Validation & Provenance Parser] → Sets timestamp_provenance & is_malformed
       ↓
[(SQLite DB: logs)]
       ↓ (POST /api/anomalies/detect)
[Custom 5-Signal Anomaly Engine] 
   ├─ S_freq     (25%): 30s Window Burst Magnitude
   ├─ S_zscore   (25%): 1-min Bucket Z-Score Rate Deviation
   ├─ S_iforest  (20%): Scikit-Learn Isolation Forest Behavioral Model
   ├─ S_rarity   (15%): Event Type & Source Occurrence Rarity
   └─ S_severity (15%): Severity Weight (INFO=0.0 -> CRITICAL=1.0)
       ↓
[Composite Score >= 0.65?]
       ├─ No  → Standard Log Record
       └─ Yes → [(SQLite DB: anomalies)] (Persists score, reason, signals JSON)
                   ↓ (POST /api/anomalies/{id}/analyze-ai)
               [Post-Detection Gemini AI Service]
                   ↓ (google-genai SDK)
               [Structured Analysis: Explanation, Root Cause, Action Steps]
                   ↓
               [React + Vite + Tailwind Dashboard UI]
```

---

## 🧮 Explicit Mathematical Scoring Formula

$$\text{Final Score} = 0.25 S_{\text{freq}} + 0.25 S_{\text{zscore}} + 0.20 S_{\text{iforest}} + 0.15 S_{\text{rarity}} + 0.15 S_{\text{severity}}$$

- **Threshold**: Logs with $\text{Final Score} \ge 0.65$ are classified as anomalies.
- **Sub-Signal Mechanics**:
  - **$S_{\text{freq}}$**: Short-window count magnitude in $[t - 30s, t + 30s]$ ($\ge 10 \implies 1.0$).
  - **$S_{\text{zscore}}$**: Deviation from historical baseline rate ($Z = \frac{x - \mu}{\sigma}$, mapped via $Z / 2.5$).
  - **$S_{\text{iforest}}$**: `scikit-learn` Isolation Forest fitted on `[severity_weight, message_length, source_freq_ratio, time_delta]`.
  - **$S_{\text{rarity}}$**: Frequency ratio inverse $\max(0.0, 1.0 - 3.0 \cdot ratio)$ + error-type boost ($0.75$).
  - **$S_{\text{severity}}$**: Direct mapping (`INFO`=0.0, `WARN`=0.3, `ERROR`=0.7, `CRITICAL`=1.0).

---

## 🚀 Quickstart & Setup Guide

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ & npm

### 2. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # On Windows PowerShell / CMD

# Install dependencies
pip install -r requirements.txt

# Start FastAPI server (runs on http://localhost:8000)
python -m uvicorn app.main:app --reload --port 8000
```

### 3. AI Configuration (Gemini API)
Set your Google Gemini API key as an environment variable before running the backend:
```bash
# Windows PowerShell
$env:GEMINI_API_KEY="your_actual_gemini_api_key_here"

# Windows CMD
set GEMINI_API_KEY=your_actual_gemini_api_key_here
```
*(If no API key is set, the system seamlessly uses Mock Mode for testing, tagging outputs as `[MOCKED DEMO ANALYSIS]`.)*

### 4. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start Vite dev server (runs on http://localhost:3000)
npm run dev
```

---

## 🧪 Running Automated Test Suites

### Backend Unit & Integration Tests (24 Tests)
```bash
cd backend
.\venv\Scripts\pytest -v tests/
```

### End-to-End Workflow Verification Script
```bash
cd backend
.\venv\Scripts\python tests/verify_end_to_end.py
```

### Frontend Production Build Test
```bash
cd frontend
npm run build
```

---

## 🎯 Evaluator Walkthrough & Demo Guide

1. Open Dashboard at `http://localhost:3000`.
2. Click **"Load Demo Dataset"** in the top navigation bar. This ingests 55 realistic logs covering 6 scenarios (Request Burst, Auth Failure Wave, DB Pool Exhaustion, Unseen Kernel Event, Baseline Traffic, and Malformed Logs).
3. Click **"Run Detection"**. The engine scans the logs, applies the 5-signal weighted formula, and flags expected behavioral anomalies.
4. Click any **Anomaly Card** to open the **Anomaly Evidence Workspace**:
   - Inspect the **Composite Anomaly Score** (e.g. `0.84`) and threshold indicator.
   - Inspect the **5 Visual Sub-Signal Gauges** ($S_{\text{freq}}$, $S_{\text{zscore}}$, $S_{\text{iforest}}$, $S_{\text{rarity}}$, $S_{\text{severity}}$).
   - Inspect the **Original Payload** & timestamp provenance.
   - Inspect the **Surrounding Context Timeline** ($\pm 5$ logs).
5. Click **"Analyze with AI"** to trigger post-detection Gemini AI root cause analysis.

---

## ❓ Evaluator FAQ & Architectural Choices

| Question | Architectural Answer |
| :--- | :--- |
| **"Why FastAPI + SQLite?"** | Lightweight, zero-configuration local persistence perfect for fast hackathon evaluation, reproducible runs, and fast relational SQL queries. |
| **"Why not use LLM for anomaly detection?"** | LLMs are non-deterministic, expensive, slow, and opaque for primary detection. Detection is kept 100% deterministic; AI is reserved for post-detection root cause explanation. |
| **"How does Isolation Forest contribute?"** | Identifies multi-variate non-linear outliers across 4 normalized features while remaining an interpretable 20% weight signal. |
| **"What happens if Gemini is unavailable?"** | Detection and evidence persist completely intact (`ai_status = FAILED`). Users still see full anomaly scores, signal breakdowns, and context timelines, with a Retry button. |
