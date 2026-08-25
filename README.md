# ECDAT — Enterprise Cryptographic Discovery & Analysis Tool

ECDAT is a security dashboard that discovers cryptographic artefacts (algorithms, keys, certificates, protocols) across an organization's codebases, assesses their risk against future quantum computers, classifies them by criticality, and recommends post-quantum cryptography (PQC) alternatives.

This project was bootstrapped to set up a Python FastAPI backend, a Next.js (TypeScript, App Router) frontend, and a PostgreSQL database wired together via Docker Compose.

---

## Repository Structure

```
ECDAT/
├── docker-compose.yml       # Docker orchestration wiring frontend, backend, and postgres db
├── README.md                # This setup guide
├── backend/                 # Python FastAPI backend
│   ├── Dockerfile
│   ├── requirements.txt     # Python libraries (fastapi, uvicorn, sqlalchemy, psycopg2-binary, etc.)
│   └── app/
│       ├── __init__.py
│       ├── main.py          # FastAPI application entrypoint (CORS & routes inclusion)
│       ├── database.py      # SQLAlchemy connection configuration
│       ├── api/             # Dashboard and CBOM exports (FR-15, FR-16, FR-17, FR-18)
│       ├── ingestion/       # Clones repo / uploads source code (FR-1, FR-2, FR-3, FR-4)
│       ├── detection/       # AST & regex parsers for crypto libraries/algorithms (FR-5, FR-6, FR-7)
│       ├── classification/  # Category tagger & database lookup (FR-8, FR-9)
│       ├── risk/            # Mosca's inequality risk calculation (FR-10, FR-11, FR-12)
│       └── recommendation/  # PQC alternative mappings (FR-13, FR-14)
└── frontend/                # Next.js App Router UI
    ├── Dockerfile
    ├── package.json
    ├── tsconfig.json
    ├── next.config.mjs
    ├── postcss.config.mjs
    ├── tailwind.config.ts
    └── src/
        └── app/
            ├── layout.tsx
            ├── page.tsx     # Homepage that fetches backend diagnostics to confirm end-to-end communication
            └── globals.css
```

---

## Tech Stack & Port Mappings

* **Frontend**: Next.js 14, React 18, Tailwind CSS, TypeScript (Exposed at [http://localhost:3000](http://localhost:3000))
* **Backend**: Python 3.11, FastAPI, SQLAlchemy, Uvicorn (Exposed at [http://localhost:8000](http://localhost:8000))
* **Interactive API Docs**: Swagger UI (Exposed at [http://localhost:8000/docs](http://localhost:8000/docs))
* **Database**: PostgreSQL 15 (Exposed at `localhost:5432` internally/externally)

---

## Quick Start (Local Run)

### Prerequisites
Make sure you have [Docker](https://www.docker.com/products/docker-desktop/) installed and running.

### 1. Build and Run containers
In the root directory where `docker-compose.yml` is located, run:
```bash
docker compose up --build
```

### 2. Verify End-to-End Setup
1. **Frontend**: Open your browser and navigate to [http://localhost:3000](http://localhost:3000). You should see the ECDAT dashboard interface displaying **"Successfully connected to backend API!"** and showing diagnostics for Postgres and the backend.
2. **Backend API**: Open [http://localhost:8000](http://localhost:8000) or check the API health directly at [http://localhost:8000/api/health](http://localhost:8000/api/health).
3. **Swagger API Docs**: Open [http://localhost:8000/docs](http://localhost:8000/docs) to test and run endpoints interactively.

---

## PRD Functional Requirements (FR) Mappings

The backend folder structure corresponds exactly to the modules outlined in the PRD:
1. **Ingestion Module** (`app/ingestion`): Implements `FR-1` to `FR-4` (Git cloning, zip upload, container pulling, progress updates).
2. **Detection Module** (`app/detection`): Implements `FR-5` to `FR-7` (Source code parsers, binary matching, and finding recorder).
3. **Classification Module** (`app/classification`): Implements `FR-8` & `FR-9` (Metadata tagger and algorithm lookup table).
4. **Risk Scoring Module** (`app/risk`): Implements `FR-10` to `FR-12` (Mosca risk calculator & algorithm severity checks).
5. **Recommendation Module** (`app/recommendation`): Implements `FR-13` & `FR-14` (PQC alternatives mapper and developer explanations).
6. **Reporting & Dashboard Module** (`app/api`): Implements `FR-15` to `FR-18` (Scan visualizer, CBOM generator, and plain-English summary export).
