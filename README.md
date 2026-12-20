# 🛡️ DeepGuard — AI-Driven Financial Forensics Platform

> Final Year Project | Iqra University, CS Batch 2023
> Supervisor: Dr. Dure e Jabeen

A full-stack Anti-Money-Laundering (AML) detection platform. Uploaded transaction files are scored by a
**supervised + unsupervised ensemble** (XGBoost, Isolation Forest, Autoencoder) and, optionally, a
**Graph Neural Network**, all trained on IBM's synthetic AML dataset. Results are served by a Python AI
microservice, orchestrated by a Node.js API gateway, and shown in a React dashboard with SHAP
explanations, an interactive transaction-network graph and PDF forensic reports.

_Last updated: 28 Oct 2026 — models retrained; `saved_models/` reorganised; this README rewritten to match._

---

## 📁 Project Structure

```
final_deepguard_fyp_project/
├── notebooks/                           # Google Colab training notebooks — run in order
│   ├── 01_EDA_and_Preprocessing.ipynb
│   ├── 02_Model_Training_and_Evaluation.ipynb   # Isolation Forest + Autoencoder + XGBoost + ensemble
│   └── 03_GNN_Model.ipynb                       # Graph Neural Network (GINE, port numbering)
│
├── preprocessed/                        # small artifacts from Notebook 1 (X_train/X_test are git-ignored)
│   ├── scaler.pkl, feature_cols.pkl     # identical copies of the ones inside deepguard_improved_models/
│   └── y_train.npy, y_test.npy
│
├── ai-engine/                           # Python FastAPI — AI microservice (port 8000)
│   ├── main.py                          # model loading, feature engineering, scoring, SHAP, all endpoints
│   ├── verify_models.py                 # ← self-check: "did my models actually load?"
│   ├── requirements.txt
│   ├── start.sh
│   ├── .env.example
│   └── saved_models/
│       ├── deepguard_improved_models/   # ← LOADED by main.py: ensemble models (see table below)
│       ├── deepguard_metrics/           # evaluation reports/plots for the report — not loaded at runtime
│       └── GNN/
│           ├── saved_models/            # ← LOADED by main.py (optional): GNN weights + scalers + metadata
│           └── metrics/                 # GNN evaluation reports/plots — not loaded at runtime
│
├── backend-node/                        # Node.js + Express — API gateway (port 4000)
│   └── src/{config,controllers,middleware,models,queue,routes,services}/ + server.js
│
├── frontend/                            # React + Vite + Tailwind dashboard (port 5173)
│   └── src/{components,pages,store,utils}/
│
├── SETUP_GUIDE.md                       # full step-by-step setup (Supabase, MongoDB, Groq/Ollama, …)
└── start-all.sh                         # launches all three services
```

### Model artifacts — what lives where, and who uses it

| Folder (under `ai-engine/saved_models/`) | Files | Used by |
| --- | --- | --- |
| `deepguard_improved_models/` | `isolation_forest.pkl`, `xgboost_model.json`, `autoencoder.keras` (+ `.h5` fallback), `scaler.pkl`, `feature_cols.pkl`, `model_metadata.json` | **`main.py` at startup** (required) |
| `deepguard_improved_models/` | `meta_ensemble.pkl`, `shap_*.png`, `shap_importance.json`, `xgb_importance.png`, `ae_*.png`, `ensemble_evaluation.png` | Not loaded — a combiner that was explored but not deployed, plus plots for the FYP report |
| `GNN/saved_models/` | `gnn_model.pt`, `gnn_metadata.json`, `gnn_edge_num_{mean,std}.npy`, `gnn_node_feat_{mean,std}.npy` | **`main.py` at startup** (optional — needs PyTorch) |
| `deepguard_metrics/`, `GNN/metrics/` | per-model `*_metrics.json`, classification reports, confusion matrices, CV summary, comparison CSV | Not loaded — evidence for your report/viva |

> The `GNN/` folder is a direct copy of the `GNN` folder Notebook 3 writes to Google Drive, and
> `deepguard_improved_models/` / `deepguard_metrics/` are Notebook 2's `saved_models/` and `metrics/`
> outputs (renamed to match the zips the notebook downloads).

### How the AI Engine finds the models

Paths are resolved **relative to `ai-engine/main.py`**, not to the folder you launch `uvicorn` from, and
`ai-engine/.env` is now actually read (previously it was ignored).

| Setting | Default | Notes |
| --- | --- | --- |
| `MODEL_PATH` | `./saved_models/deepguard_improved_models` | An old value of `./saved_models` still works — the engine also checks its `deepguard_improved_models/` subfolder and the legacy flat layout |
| `GNN_MODEL_PATH` | `./saved_models/GNN/saved_models` | Also accepts the `GNN/` folder itself |

If you set a path that doesn't contain the models, the engine logs a warning saying so and falls back to
the defaults. `GET /models/info` reports the folders actually in use (`model_dir`, `gnn_dir`).

---

## 🚀 Quick Start

Full instructions (Supabase, MongoDB, free LLM options for report generation) are in
**[SETUP_GUIDE.md](./SETUP_GUIDE.md)**. Short version — the trained models are already in the repo, so no
retraining is needed to run the app.

### 1. AI Engine (Python FastAPI)

```bash
cd ai-engine
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python verify_models.py                              # confirms the real models loaded (not demo mode)
uvicorn main:app --reload --port 8000
```

Open `http://localhost:8000/health` — you want `"demo_mode": false`, and `isolation_forest`, `autoencoder`
and `xgboost` all `true`. Interactive API docs: `http://localhost:8000/docs`.

> **TensorFlow/Keras versions matter.** The retrained `autoencoder.keras` was saved with **Keras 3.13.2** and
> will not load on the older Keras bundled with `tensorflow==2.16.1`. `requirements.txt` therefore pins
> `tensorflow==2.20.0` + `keras==3.13.2`. If the autoencoder still can't load, the engine keeps running
> without it (it has 0 % weight in the ensemble) and tells you why in the startup log.

**Optional — enable the GNN** (CPU is fine):

```bash
pip install torch==2.2.2 torch_geometric==2.5.3
python verify_models.py        # GNN line should turn ✅
```

### 2. Node.js Backend

```bash
cd backend-node
cp .env.example .env           # fill in MongoDB URI + Supabase keys — see SETUP_GUIDE.md
npm install
npm run dev
```

Requires MongoDB to be running first — the server fails fast with a clear error until it can connect.

### 3. React Frontend

```bash
cd frontend
cp .env.example .env           # fill in Supabase keys
npm install
npm run dev
```

Or start everything with `bash start-all.sh`. App: `http://localhost:5173` · API: `http://localhost:4000/api`.

---

## 🔌 AI Engine API

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Which models are loaded, demo-mode flag, headline metrics |
| `GET /models/info` | Full `model_metadata.json`, feature list, model folders in use, GNN metadata |
| `POST /analyze/batch` | Score up to 100 000 transactions (IF + AE + XGBoost + SHAP); `"use_gnn": true` adds the GNN |
| `POST /analyze/single` | Score one transaction with full SHAP explanation |
| `POST /analyze/gnn` | GNN-only scoring of a batch (≤ 20 000 transactions) |
| `GET /models/gnn/status` | Is the GNN loaded, its architecture, threshold and test performance |
| `GET` / `PATCH /models/config` | Read / change ensemble threshold and weights at runtime (weights must sum to 1.0; persisted to `model_metadata.json`) |

Ensemble score = weighted average of the model scores, renormalised over whichever models actually ran.
Current weights (tuned on a validation split): **XGBoost 0.85 · Isolation Forest 0.15 · Autoencoder 0.00**,
decision threshold **0.2954**.

---

## 📊 Model Performance

All figures come from the files committed in `ai-engine/saved_models/` (`model_metadata.json`,
`deepguard_metrics/`, `GNN/metrics/`). Dataset: IBM AML **HI-Small** (~5.08 M transactions, ~0.10 % laundering).

### Core ensemble — held-out test split (1,015,669 transactions, 1,035 fraud)

| Model | ROC-AUC | Avg. Precision | Precision | Recall | F1 |
| --- | --- | --- | --- | --- | --- |
| Isolation Forest | 0.712 | 0.002 | 0.002 | 0.431 | 0.004 |
| Autoencoder | **0.451** | 0.001 | 0.002 | 0.029 | 0.003 |
| **XGBoost** | **0.984** | **0.440** | 0.700 | 0.341 | 0.459 |
| Ensemble (85 % XGB + 15 % IF) | 0.930 | 0.401 | 0.707 | 0.336 | 0.456 |

XGBoost 5-fold cross-validation: ROC-AUC **0.9815 ± 0.0016**, Avg. Precision **0.429 ± 0.025**, best F1 **0.464 ± 0.023**.

Top SHAP features (mean |SHAP|): `Payment Format_enc` 2.75 · `Amount Received` 1.46 · `Sender_Unique_Receivers` 1.37 ·
`Amount Paid` 1.36 · `Log_Amount_Recv` 1.23 · `Log_Amount_Paid` 1.08 · `Sender_TX_Count` 1.03.

**Reading these numbers honestly** (worth saying before a supervisor asks):

- With ~1 fraud in 1,000, accuracy is meaningless and F1 ≈ 0.46 / Avg. Precision ≈ 0.44 is real signal. Judge
  the models on Avg. Precision and recall-at-precision, not accuracy.
- **XGBoost — trained on the fraud labels — does nearly all the work.** The unsupervised models add little:
  the Autoencoder's ROC-AUC (0.451) is *below chance* on this split, which is why the validation-tuned
  ensemble gives it zero weight.
- The ensemble's ROC-AUC (0.930) is *lower* than XGBoost alone (0.984); its F1 is essentially the same. It is
  kept for explainability and as an unsupervised signal for patterns absent from the labels.

### Graph Neural Network (GINE, reverse message passing + port numbering) — optional

Test split of **761,752 transactions, 776 fraud** (a different split from the table above):

| ROC-AUC | Avg. Precision | Precision | Recall | F1 | Threshold |
| --- | --- | --- | --- | --- | --- |
| 0.989 | 0.581 | 0.729 | 0.504 | 0.596 | 0.962 |

On its own split, `gnn_metadata.json` records XGBoost at Avg. Precision 0.577 / F1 0.621 — so the GNN is
roughly **on par with XGBoost, not clearly better**, and below the published Multi-GNN reference
(Avg. Precision 0.672, F1 0.709) listed in the same file. Don't compare the GNN table to the ensemble table
directly — the test splits differ.

> ⚠️ `model_metadata.json` still contains a `baseline_performance_for_comparison` block (IF AUC 0.836,
> ensemble 0.909, …) from an older, smaller test sample. It is **not** a valid before/after comparison for the
> numbers above — don't quote it in your report.

---

## ✅ Verification Status (28 Oct 2026)

`python ai-engine/verify_models.py` re-runs the load checks below on your machine.

| Checked | Result |
| --- | --- |
| Booted the real FastAPI app from a different working directory with: no `.env`, an old `MODEL_PATH=./saved_models`, an explicit new path, and a wrong path | ✅ Real models loaded every time (wrong path warns and falls back); the previous code ran in **DEMO mode** against this folder layout |
| Isolation Forest, scaler, feature list, XGBoost loaded with the pinned `scikit-learn 1.6.1` / `xgboost 2.1.4` | ✅ 21 features, all consistent with `model_metadata.json` |
| `/health`, `/models/info`, `/analyze/batch`, `/analyze/single` (with SHAP), `/models/config` over HTTP | ✅ |
| GNN checkpoint vs. the `MultiGNN` class in `main.py` (read from the `.pt` file directly) | ✅ all 32 tensors present, 0 shape mismatches, input sizes (6 node / 31 edge features) match |
| `requirements.txt` resolves with pip (`tensorflow 2.20.0` + `keras 3.13.2` + `numpy 1.26.4` + `shap 0.45.1`) | ✅ |
| Loading `autoencoder.keras` in TensorFlow; a GNN forward pass in PyTorch | ⏳ **Not run here** (environment too small to install TensorFlow/PyTorch) — run `verify_models.py` after `pip install -r requirements.txt` to confirm |
| MongoDB-backed flow, Supabase auth, Puppeteer PDFs, Groq/Ollama summaries, email, backups | ⏳ Need live credentials; implemented, not exercised in this update |

---

## 📋 FYP Functional Requirements — Coverage

Where each of the 20 requirements from the SRS lives in the code (useful for your viva).

| # | Requirement | Where |
| --- | --- | --- |
| FR-1 | User Login | `backend-node/src/routes/auth.routes.js`, Supabase Auth |
| FR-2 | Admin Login | Same route; role comes from Supabase `user_metadata.role` |
| FR-3 | Session Management | Supabase session + JWT, handled client-side in `App.jsx` |
| FR-4 | Logout | `auth.routes.js` `/logout`, `Layout.jsx` |
| FR-5 | Display Dashboard | `dashboard.routes.js`, `DashboardPage.jsx` |
| FR-6 | Upload Transaction File | `upload.controller.js` (CSV/XLSX, 100 MB limit) |
| FR-7 | Run Anomaly Detection | `ai-engine/main.py` — XGBoost + Isolation Forest + Autoencoder (+ optional GNN) |
| FR-8 | View Anomaly Results | `analysis.routes.js`, `AnalysisPage.jsx` (filter / search / sort / paginate) |
| FR-9 | Network Graph Visualization | `graph.controller.js` (`$graphLookup`), `GraphPage.jsx` (Cytoscape.js) |
| FR-10 | SHAP Explainability | `compute_shap_for_transaction()` in `main.py`, SHAP bars in `AnalysisPage.jsx` |
| FR-11 | Generate Forensic Report | `report.controller.js` (Puppeteer PDF + AI summary) |
| FR-12 | View Performance Analytics | `dashboard.routes.js` `/performance`, `PerformancePage.jsx` |
| FR-13 | Manage Users | `admin.routes.js` `/users*`, Users tab in `AdminPage.jsx` |
| FR-14 | Manage AI Models | `/models/config` in `main.py`, AI Models tab in `AdminPage.jsx` |
| FR-15 | View System Logs | `/admin/logs`, System Logs tab (reuses the `Job` collection as the audit trail) |
| FR-16 | Export Data | `/analysis/job/:jobId/export?format=csv\|json`, buttons in `AnalysisPage.jsx` |
| FR-17 | Role-Based Access Control | `requireAdmin` / `requireAuditor` middleware, `ProtectedRoute` in `App.jsx` |
| FR-18 | Bulk Processing Queue | `src/queue/uploadQueue.js` — Redis/Bull when `REDIS_URL` is reachable, in-process queue otherwise |
| FR-19 | Alert Notifications | Socket.IO in-dashboard + email via `src/services/email.service.js` (SMTP, no-op if unconfigured) |
| FR-20 | Data Backup and Recovery | `src/services/backup.service.js` — daily 2 AM backup, 30-day retention, integrity-checked restore |

Bonus beyond the 20: the GNN is wired in as an **optional fourth model** — an Upload-page checkbox
(`use_gnn`), `POST /analyze/gnn`, `GET /models/gnn/status`, and a GNN card with a one-click "add to ensemble"
weight in Admin → AI Models. It can never break the core ensemble: if PyTorch is missing or the checkpoint
fails to load, the GNN is simply reported unavailable.

---

## 🔁 Retraining

1. Download **`HI-Small_Trans.csv`** from
   [Kaggle](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml)
   (476 MB — note the hyphen). The CSV and `X_train.npy` / `X_test.npy` are git-ignored.
2. In Google Colab run `notebooks/01` → `02` → (optionally) `03`. Outputs go to
   `MyDrive/DeepGuard5MRows/{saved_models, metrics, GNN}` and are also offered as zip downloads.
3. Copy them into the repo:

   | From Colab / Drive | To |
   | --- | --- |
   | `deepguard_improved_models.zip` (Notebook 2 `saved_models/`) | `ai-engine/saved_models/deepguard_improved_models/` |
   | `deepguard_metrics.zip` (Notebook 2 `metrics/`) | `ai-engine/saved_models/deepguard_metrics/` |
   | `deepguard_gnn_model.zip` (Notebook 3 `GNN/saved_models/`) | `ai-engine/saved_models/GNN/saved_models/` |
   | `deepguard_gnn_metrics.zip` (Notebook 3 `GNN/metrics/`) | `ai-engine/saved_models/GNN/metrics/` |

4. `cd ai-engine && python verify_models.py`, then restart the engine.
5. **Check the library versions.** If you retrain in Colab, note the Keras / XGBoost versions it used
   (`autoencoder.keras` → `metadata.json` inside the zip; `xgboost_model.json` → `"version"`), and keep
   `requirements.txt` in step — a model saved by a newer library than the one pinned here is the most likely
   reason a model fails to load after retraining.

---

## 🧠 Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS, Redux, Cytoscape.js, Recharts |
| Backend | Node.js, Express, Socket.IO, Puppeteer, Bull/Redis (optional) |
| AI Engine | Python, FastAPI, scikit-learn, XGBoost, TensorFlow/Keras, SHAP, PyTorch + PyTorch Geometric (optional GNN) |
| Database | MongoDB (`$graphLookup`), Supabase (PostgreSQL) |
| Auth | Supabase Auth + JWT |
| Report AI | Groq (free) / Ollama (local) / OpenAI (optional) |

---

## ⚠️ Known Limitations

Worth stating plainly in your report / defense rather than leaving for a supervisor to find.

1. **Live categorical encoding does not match training — affects accuracy of the running app.** The notebooks
   encode `Payment Format`, `Payment Currency` and `Receiving Currency` with scikit-learn's `LabelEncoder`
   (alphabetical: ACH = 0, Bitcoin = 1, Cash = 2, Cheque = 3, Credit Card = 4, Reinvestment = 5, Wire = 6).
   `ai-engine/main.py` uses hand-written lookup tables (`PAYMENT_FORMAT_MAP`, `CURRENCY_MAP`) with a
   *different* order — only Credit Card agrees — and `CURRENCY_MAP` is keyed by ISO codes (`"USD"`) whereas
   the IBM CSV contains names (`"US Dollar"`), so every currency falls back to 0. `Payment Format_enc` is the
   single most important feature, so the metrics in this README (computed offline with the correct encoding)
   are not what the live API will reproduce on uploaded files. Related minor mismatch: `Is_Round_Amount` is
   `% 1000 == 0` in the notebooks but `% 100 == 0` in `main.py` (SHAP importance 0, so low impact). **Fix:**
   replace the two maps with the alphabetical `LabelEncoder` mapping of the values in the dataset and use
   `% 1000`.
2. **GNN scores a per-upload graph.** The GNN was trained on the full-dataset account graph; at inference the
   graph is built only from the uploaded batch (accounts = nodes, transactions = edges), so live GNN scores are
   not equivalent to its reported test metrics.
3. **`Sender_*` / `Receiver_*` aggregates are per-upload, not per-account-lifetime** (computed from the uploaded
   file by `attachBehavioralAggregates()`); activity from earlier jobs isn't reflected. A persistent per-account
   running aggregate is the natural next step for live monitoring.
4. **Tuned for `HI-Small_Trans.csv` only.** `LI-Small`, `HI-Medium`, etc. are different synthetic "worlds".
5. **Autoencoder adds nothing on this data** (ROC-AUC 0.451, weight 0). It is retained for completeness; either
   drop it from the story or revisit its training.
6. **`/models/config` has no auth inside the AI Engine.** It is protected only by the Node gateway's
   `requireAdmin` in front of it — never expose port 8000 publicly.
7. **In-process queue (no `REDIS_URL`) loses not-yet-started jobs on restart.** Set `REDIS_URL` (e.g. a free
   Upstash instance) for persistence.
8. **XGBoost version drift:** the model was saved with XGBoost 3.4.1; `requirements.txt` pins 2.1.4. It loads and
   predicts correctly (tested) — if a future retrain breaks loading, bump the pin.

---

_DeepGuard — Iqra University CS Batch 2023 | Supervised by Dr. Dure e Jabeen_
