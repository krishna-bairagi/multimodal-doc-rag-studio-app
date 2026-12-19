# DocVision AI — Multimodal Document OCR Layout Parser, Table Extractor & Grounded Visual QA Studio

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-14b8a6?style=for-the-badge&logo=vercel)](https://multimodal-doc-rag-studio-app.vercel.app)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-6366f1?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![React + TypeScript](https://img.shields.io/badge/React%2018-TypeScript%20%2B%20Vite-38bdf8?style=for-the-badge&logo=react)](https://vitejs.dev)

**DocVision AI** is a full-stack Multimodal Document Intelligence Studio demonstrating **2D layout-aware OCR parsing**, **table sub-cell extraction**, **HIPAA/PII visual redaction**, **automated cross-field reconciliation auditing**, **spatial citation-grounded Visual QA**, and **Layout-Aware vs. Naive Fixed-Window chunking evaluation**.

---

## Key Capabilities

### 1. Layout-Aware OCR & Spatial Region Engine (`backend/app/doc_parser.py`)
- Interactive `600×760` SVG document canvas across **4 enterprise document archetypes** with exact normalized `[x1, y1, x2, y2]` bounding boxes (`HEADER`, `KEY_VALUE`, `TABLE`, `CLAUSE`, `WARNING`, `SIGNATURE`):
  1. **Commercial Freight & Customs Invoice (`INV-2026-8841`)** — 5-SKU customs schedule with a subtle Line 4 arithmetic discrepancy (`150 × $42.00 = $6,300.00` vs. printed `$6,450.00`, `+$150.00` variance).
  2. **Clinical Lab & Radiology Diagnostic Report (`LAB-2026-0492`)** — HIPAA Safe-Harbor PHI redaction toggle, biomarker reference-range table (`HbA1c`, `LDL`, `TSH`, `eGFR`, `hs-CRP`), abnormal/critical threshold alerts, and coronary CT Agatston finding.
  3. **Enterprise SaaS Master Services Agreement (`MSA-2026-ENT-09`)** — Clause hierarchy extraction (`99.95%` SLA, `12-Month Fees` liability cap, `EU/US` data residency with Zero Data Retention, uncapped IP indemnity, and high-risk `60-Day` auto-renewal notice flag).
  4. **Quarterly ML Infrastructure Cost & GPU Audit (`FINOPS-2026-Q1`)** — Multi-cloud AWS/GCP/Azure GPU spend table reconciliation (`$1,284,500`), H100 utilization KPIs, `31.8%` staging L40S utilization anomaly, and annualized FinOps savings forecast.
- Real-time **OCR confidence threshold filtering**, **table sub-cell grid overlays**, and **visual PII redaction masking**.

### 2. Spatial Citation-Grounded Visual QA (`backend/app/doc_qa.py`)
- Pure-Python **Hybrid BM25 + Spatial Field Reranker** over typed layout regions and extracted table rows.
- Returns grounded answers, exact **cited bounding-box region IDs** (`[R-04]`, `[R-05]`) that illuminate with glowing halos on the SVG canvas, OCR confidence scores, and deterministic verification badges (`PASS` / `WARN` / `FAIL`).

### 3. Structured JSON Extraction, Audit & Chunking Lab (`backend/app/extractor.py`)
- Validated Pydantic JSON payloads + RFC-4180 CSV table exports with row-level anomaly highlighting.
- Deterministic cross-field integrity rules (invoice arithmetic, HIPAA PHI masking, clinical thresholds, legal notice caps, cloud sum reconciliation).
- Side-by-side **Layout-Aware Semantic Block Chunking** vs. **Naive Fixed-Window Chunking** benchmark measuring `Table Integrity %`, `Header Preservation %`, `Cross-Column Corruption %`, and `Visual QA Recall@3`.

---

## API Reference

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service status & loaded corpus metrics |
| `GET` | `/api/documents` | Lists all 4 enterprise documents, layout regions & sample QA prompts |
| `POST` | `/api/document/parse` | Filters regions by OCR confidence, applies PII redaction, extracts JSON/tables & runs audit rules |
| `POST` | `/api/document/qa` | Hybrid BM25 + spatial field QA returning grounded answer + cited region IDs |
| `POST` | `/api/chunking/compare` | Compares Layout-Aware block chunking vs. Naive sliding-window chunking |

---

## Local Development & Testing

```bash
# 1. Run backend test suite (28 tests)
python3 -m pytest -v backend/tests/test_docvision.py

# 2. Start FastAPI backend
uvicorn backend.app.main:app --reload --port 8000

# 3. Start Vite React frontend
cd frontend
npm install
npm run dev
```

## Architecture

```text
api/index.py                 # Vercel FastAPI + built React SPA entrypoint
backend/app/
  ├── models.py              # Pydantic v2 schemas for regions, tables, QA & chunking
  ├── doc_parser.py          # 4 enterprise 600x760 spatial layouts & PII redaction engine
  ├── doc_qa.py              # Hybrid BM25 + semantic field spatial citation QA
  ├── extractor.py           # JSON/CSV extractor, audit engine & chunking comparator
  └── main.py                # FastAPI routes
frontend/src/
  ├── App.tsx                # 3-tab DocVision AI studio shell & document switcher
  └── components/
      ├── DocumentCanvas.tsx     # Interactive 600x760 SVG document & bounding-box renderer
      ├── LayoutQaTab.tsx        # Layer controls, visual QA & region inspector
      ├── ExtractionAuditTab.tsx # Cross-field audit cards, tables & validated JSON
      └── ChunkingLabTab.tsx     # Layout-Aware vs Naive chunking benchmark
```
