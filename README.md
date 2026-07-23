[README (1).md](https://github.com/user-attachments/files/30317284/README.1.md)
<div align="center">

# 🏭 BHEL Vendor Rating & Classification (VR&C) Dashboard

### An AI-Driven Procurement Intelligence Platform with a RAG-Based Compliance Query System

[![React](https://img.shields.io/badge/Frontend-React-61DAFB?logo=react&logoColor=black)](#)
[![Tailwind CSS](https://img.shields.io/badge/Styling-Tailwind_CSS-38B2AC?logo=tailwindcss&logoColor=white)](#)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](#)
[![ChromaDB](https://img.shields.io/badge/Vector_DB-ChromaDB-FF6F00)](#)
[![Sentence Transformers](https://img.shields.io/badge/Embeddings-all--MiniLM--L6--v2-yellow)](#)
[![Gemini](https://img.shields.io/badge/LLM-Gemini_1.5_Flash-4285F4?logo=googlegemini&logoColor=white)](#)
[![License](https://img.shields.io/badge/License-MIT-green)](#license)

An interactive, intelligence-driven procurement application that scores, tiers, and monitors vendor performance across five weighted axes, flags supply-chain risk in real time, and lets procurement managers query compliance documents in plain English — powered by a fully local, privacy-preserving Retrieval-Augmented Generation (RAG) pipeline.

</div>

---

## 📖 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Tech Stack](#-tech-stack)
- [System Architecture](#-system-architecture)
- [Vendor Scoring Model](#-vendor-scoring-model)
- [RAG Document Vault](#-rag-document-vault)
- [Screenshots](#-screenshots)
- [Dataset](#-dataset)
- [Getting Started](#-getting-started)
- [Project Structure](#-project-structure)
- [Roadmap](#-roadmap)
- [License](#-license)

---

## 🔎 Overview

Traditional vendor-tracking spreadsheets treat every supplier the same way, and make it impossible to search years of scattered audit reports, ISO certificates, and penalty clauses in seconds. The **BHEL VR&C Dashboard** solves both problems:

- A **criticality-aware, multi-axis scoring engine** that applies a different weighting profile depending on how mission-critical a vendor is.
- A **local, privacy-first RAG pipeline** that lets managers ask natural-language questions about a vendor's compliance documents — with every answer grounded in cited source text, generated without ever sending raw audit text to a third-party embedding API.

Built on an AI-first, decoupled architecture: a **React + Tailwind CSS** frontend talks to a **FastAPI** backend, which hosts the scoring engine, the vendor database, and the RAG pipeline (**sentence-transformers → ChromaDB → Gemini 1.5 Flash**).

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🎯 **5-Axis Scoring Engine** | Quality, Delivery, Cost Stability, Compliance, Responsiveness — combined into a single composite score. |
| 🏷️ **Criticality-Based Weighting** | Tier 1 (Mission Critical), Tier 2 (Important), Tier 3 (Routine) each use a different axis weighting profile. |
| 🚦 **Auto-Tiering & Risk Flagging** | Vendors are auto-classified as Preferred, Approved, Watchlist, or At Risk, with anomaly-based action recommendations. |
| 🔧 **Admin Criticality Override** | Manually reclassify a vendor's tier — the composite score recalculates instantly across the app. |
| 📄 **Document Vault (RAG)** | Ingest raw compliance text and ask natural-language questions, answered with cited source snippets. |
| 🔒 **Local-First Embeddings** | All text is vectorized locally with `sentence-transformers` — no sensitive audit text ever leaves the environment during embedding. |
| 🌍 **Global Geography View** | Vendors grouped by region/country to surface supply-chain concentration risk. |
| ⚖️ **Multi-Vendor Comparison** | Side-by-side radar-chart comparison of up to 4 vendors. |
| 🧮 **"What-If" Score Simulator** | Preview a tier upgrade/downgrade before committing an axis-score change. |
| 📊 **Procurement Analytics Dashboard** | Department health heatmaps, score-distribution histograms, and quarterly trend lines. |
| 📝 **Auto-Saved Procurement Notes** | Audit observations and special terms saved per vendor. |
| 🧾 **System Audit Log** | Exportable, timestamped log of every configuration change and override. |

---

## 🛠️ Tech Stack

**Frontend**
- React (state management & UI components)
- Tailwind CSS (utility-first styling, glassmorphism aesthetic)
- Recharts (radar charts, histograms, trend lines)

**Backend**
- FastAPI (async Python REST API / orchestration hub)
- ChromaDB (local persistent vector store)
- `sentence-transformers` — `all-MiniLM-L6-v2` (local embedding model)
- Google Gemini 1.5 Flash (LLM generation, strict JSON output)

---

## 🏗️ System Architecture

The Procurement Manager interacts only with the React SPA, which talks to FastAPI over REST/JSON. FastAPI fetches vendor data from local storage, generates embeddings via the local MiniLM model, stores/searches vectors in ChromaDB, and sends context-augmented prompts to Gemini 1.5 Flash for RAG answer generation.

<p align="center">
  <img src="architecture/system-architecture.png" alt="System Architecture Diagram" width="850">
</p>

---

## ⚖️ Vendor Scoring Model

Every vendor is scored across **five axes** — Quality, Delivery, Cost Stability, Compliance, Responsiveness — and the axis weights change automatically based on the vendor's **criticality tier**:

| Tier | Focus | Quality | Delivery | Cost Stability | Compliance | Responsiveness |
|---|---|---|---|---|---|---|
| **T1 · Mission Critical** | Core forgings, castings, turbine/generator parts | 35% | 30% | 10% | 20% | 5% |
| **T2 · Important** | Fabrication, boiler, specialized services | 25% | 25% | 20% | 20% | 10% |
| **T3 · Routine** | Consumables, general services | 20% | 25% | 30% | 10% | 15% |

**Composite Score = Σ (Axis Score × Axis Weight for the vendor's tier)**

Vendors are then auto-tiered: **Preferred (≥85) · Approved (65–84) · Watchlist (45–64) · At Risk (<45)**. A vendor that drops below its threshold for 2+ consecutive quarters is auto-flagged, and the Action Intelligence engine recommends an intervention.

<p align="center">
  <img src="architecture/scoring-flow.png" alt="Scoring & Auto-Tiering Flow" width="900">
</p>

---

## 🤖 RAG Document Vault

The Document Vault lets a procurement manager query unstructured compliance text (audit reports, ISO certs, penalty clauses) in plain English — fully grounded and citation-backed.

**Stage 1 — Ingestion:** raw text is chunked (500 chars), embedded locally with MiniLM, and stored in ChromaDB.

<p align="center">
  <img src="architecture/rag-ingestion-flow.png" alt="Document Ingestion Workflow" width="850">
</p>

**Stage 2 — Retrieval & Generation:** the query is embedded, the top-3 most relevant chunks are retrieved from ChromaDB, and Gemini 1.5 Flash generates a strictly-typed JSON answer with citations — rendered in the UI with clickable source snippets to eliminate hallucination.

<p align="center">
  <img src="architecture/rag-query-flow.png" alt="RAG Query Workflow" width="850">
</p>

---

## 🖼️ Screenshots

### Procurement Dashboard
Live intelligence briefing, Tier-1 risk watchlist, and top-level KPIs across the vendor base.

<p align="center">
  <img src="screenshots/01-dashboard.png" alt="Procurement Dashboard" width="900">
</p>

### Analytics — Department Health, Tier Distribution & Score Histogram

<p align="center">
  <img src="screenshots/10-analytics-charts.png" alt="Analytics Charts" width="900">
</p>

### Vendor Directory
Search, filter, and inspect all vendors with a live score-breakdown tooltip.

<p align="center">
  <img src="screenshots/02-vendor-directory.png" alt="Vendor Directory" width="900">
</p>

### Add New Vendor

<p align="center">
  <img src="screenshots/03-add-vendor.png" alt="Add New Vendor Modal" width="420">
</p>

### Vendor Profile — Radar, Quarterly Trend & Notes

<p align="center">
  <img src="screenshots/04-vendor-profile.png" alt="Vendor Profile" width="900">
</p>

### Document Vault & AI Compliance Query

<p align="center">
  <img src="screenshots/05-document-vault-rag.png" alt="Document Vault RAG Query" width="900">
</p>

### Multi-Vendor Comparison Engine

<p align="center">
  <img src="screenshots/06-comparison-view.png" alt="Comparison View" width="900">
</p>

### Global Geography & Concentration Risk

<p align="center">
  <img src="screenshots/07-geography.png" alt="Geography View" width="900">
</p>

### Scoring Configuration

<p align="center">
  <img src="screenshots/08-scoring-config.png" alt="Scoring Configuration" width="900">
</p>

### System Audit Log

<p align="center">
  <img src="screenshots/09-audit-log.png" alt="System Audit Log" width="900">
</p>

---

## 📊 Dataset

- **188** real vendors
- **19** countries
- **6** departments — `EM · TUR · FAB · SER · CN · BOI`
- **46** Tier-1 (Mission Critical) · **106** Tier-2 (Important) · **36** Tier-3 (Routine)

---

## 🚀 Getting Started

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/bhel-vrc-dashboard.git
cd bhel-vrc-dashboard

# 2. Backend setup
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# 3. Frontend setup (in a new terminal)
cd frontend
npm install
npm run dev
```

### Environment Variables

Create a `.env` file in `backend/`:

```env
GEMINI_API_KEY=your_google_gemini_api_key
CHROMA_PERSIST_DIR=./chroma_store
```

> The embedding model (`all-MiniLM-L6-v2`) downloads and runs locally on first use — no external embedding API key is required.

---

## 📁 Project Structure

```
bhel-vrc-dashboard/
├── backend/
│   ├── main.py                # FastAPI app & routes
│   ├── scoring/                # Weighted scoring engine & tier logic
│   ├── rag/                    # Ingestion, embedding & retrieval pipeline
│   ├── chroma_store/            # Local persistent vector store
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/               # Dashboard, Vendor Directory, Profile, etc.
│   │   ├── components/          # Radar charts, tables, modals
│   │   └── App.jsx
│   └── package.json
├── docs/
│   ├── architecture/            # Architecture & workflow diagrams
│   └── screenshots/             # UI screenshots
└── README.md
```

---

## 🗺️ Roadmap

- [ ] OCR ingestion for scanned audit certificates
- [ ] Cross-vendor, multi-document querying
- [ ] Fully air-gapped local LLM option for the generation stage
- [ ] Time-series anomaly detection for early risk flagging
- [ ] Live ERP integration for automatic Delivery/Cost data
- [ ] Role-based access control & department-level permissions

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<div align="center">

Built during a vocational training project at **Bharat Heavy Electricals Limited (BHEL), Bhopal** — Digital Transformation Group (DTG).

</div>
