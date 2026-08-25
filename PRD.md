# ECDAT — Enterprise Cryptographic Discovery & Analysis Tool
## Product Requirements Document (PRD)

**PS Number:** SIH26164 &nbsp;|&nbsp; **Organization:** National Technical Research Organisation (NTRO) &nbsp;|&nbsp; **Theme:** Blockchain & Cybersecurity &nbsp;|&nbsp; **Deadline:** 20 Sep 2026

---

## 1. Problem Statement (as given)

Build a tool that discovers and inventories cryptographic artefacts (algorithms, keys, certificates, protocols, libraries, hardware modules, cloud services) across an organization's applications and infrastructure, assesses their risk against future quantum computers, classifies them by criticality, and recommends post-quantum alternatives.

## 2. Goal

Give a security team one place to answer three questions about their own systems:
1. **What cryptography do we actually have?** (inventory)
2. **Which of it is dangerous to leave as-is?** (risk)
3. **What should we replace it with, and in what order?** (recommendation)

## 3. Non-Goals (explicitly out of scope for this build)

- Actually performing the cryptographic migration (we recommend, we don't execute)
- Supporting every programming language on day one — pick 2-3 and go deep
- Building a custom PQC algorithm — use established NIST-standardized ones (Kyber, Dilithium, etc.)
- Real-time/continuous monitoring — a single on-demand scan is enough for MVP
- Enterprise auth/SSO, multi-tenant accounts — single-user or single-org for the demo

## 4. Users

| Persona | What they need from ECDAT |
|---|---|
| Security engineer | Run a scan against a repo/codebase and get a full crypto inventory |
| CISO / risk owner | See a prioritized, plain-language risk view — what's urgent, what can wait |
| Dev team lead | Get a specific, actionable recommendation per finding (not just "this is bad") |

## 5. Core User Flow

1. User submits a scan target — a Git repo URL, an uploaded zip of source code, or a container image reference.
2. System scans and extracts every cryptographic artefact it can find.
3. Each artefact is auto-classified (algorithm, key size, protocol, estimated data lifetime, business criticality).
4. System computes a quantum-risk score per artefact using Mosca's inequality.
5. System recommends a PQC/hybrid alternative per flagged artefact.
6. User views results in a dashboard, filters/sorts by risk, and exports a CBOM report (JSON).

## 6. Functional Requirements

### 6.1 Ingestion Module
- FR-1: Accept a public Git repository URL and clone it server-side.
- FR-2: Accept a direct file/zip upload of source code.
- FR-3 (stretch): Accept a container image reference and pull its layers.
- FR-4: Show scan progress (queued → scanning → classifying → done).

### 6.2 Detection Module
- FR-5: Parse source files (start with Python, Java, JavaScript/TypeScript) using AST/regex to detect:
  - Import/use of crypto libraries (`openssl`, `cryptography`, `javax.crypto`, `crypto-js`, `bcrypt`, etc.)
  - Hardcoded algorithm names (MD5, SHA-1, DES, RC4, RSA-1024, etc.)
  - Key generation calls and key sizes where visible
  - TLS/certificate configuration files
- FR-6: For binaries/libraries (stretch): symbol/string matching for known crypto library signatures.
- FR-7: Every detection records: file path, line number, artefact type, raw match, confidence.

### 6.3 Classification Module
- FR-8: Tag every artefact with:
  - **Type** — algorithm / key / certificate / protocol / library
  - **Estimated data lifetime (X)** — user-configurable default per artefact category (e.g. session tokens = short, archival records = long)
  - **Business criticality** — Low / Medium / High, user-settable per artefact or per file path
- FR-9: Maintain a lookup table of known-weak vs. quantum-vulnerable vs. already-PQC algorithms.

### 6.4 Risk Scoring Module
- FR-10: Compute risk using Mosca's inequality: **X (data lifetime) + Y (migration time estimate) vs. Z (estimated time to cryptographically-relevant quantum computer, configurable global constant, default ~10–15 yrs)**.
- FR-11: Output a 3-tier risk label per artefact: **Critical / Elevated / Monitored**.
- FR-12: Risk score also factors in whether the algorithm itself is quantum-vulnerable at all (e.g., symmetric AES-256 is not urgent; RSA/ECC is).

### 6.5 Recommendation Module
- FR-13: For each Critical/Elevated finding, return a rule-based recommendation from a lookup table, e.g.:
  - RSA/ECC key exchange → CRYSTALS-Kyber (ML-KEM) or hybrid classical+PQC
  - RSA/ECDSA signatures → CRYSTALS-Dilithium (ML-DSA) or SPHINCS+
  - MD5/SHA-1 → SHA-256/SHA-3
- FR-14: Recommendation includes a one-line rationale (not just the algorithm name).

### 6.6 Reporting & Dashboard
- FR-15: Dashboard view: total artefacts found, risk breakdown (counts per tier), filterable/sortable table.
- FR-16: Detail view per artefact: location, classification, risk math shown, recommendation.
- FR-17: Export full findings as a CBOM-style JSON report.
- FR-18: Summary view suitable for a non-technical stakeholder (plain-language, no jargon).

## 7. Data Model (high level)

```
Scan
 ├─ id, target, status, created_at
 └─ Artefact[]
     ├─ id, type, algorithm, key_size, file_path, line_number
     ├─ data_lifetime_years (X)
     ├─ migration_time_estimate_years (Y)
     ├─ criticality (Low/Medium/High)
     ├─ risk_tier (Critical/Elevated/Monitored)
     ├─ quantum_vulnerable (bool)
     └─ recommendation { alternative, rationale }
```

## 8. Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Scan engine | Python + `tree-sitter` / `ast` | Best ecosystem for multi-language parsing |
| Base scanner | Extend an existing OSS CBOM scanner rather than write detection from zero | More credible, more accurate in judging time |
| API | FastAPI | Fast to build, async-friendly for long scans |
| Frontend | React + Next.js (or Vite) as a PWA | Reporting/dashboard tool, not a mobile app |
| Database | PostgreSQL | Relational, auditable scan history |
| Deployment | Docker Compose for local demo | Simple, judge-friendly |

## 9. Non-Functional Requirements

- NFR-1: A scan of a mid-size repo (~50k LOC) should complete in under 2 minutes for the demo.
- NFR-2: Dashboard must be understandable by a non-security-expert judge within 30 seconds of looking at it.
- NFR-3: All risk scoring logic must be visible/explainable, not a black box (show the X/Y/Z math).

## 10. Success Metrics (for the hackathon demo)

- Correctly detects known-weak crypto in a seeded test repo (precision check)
- Produces a working CBOM export
- Live demo: scan → dashboard → drill into one Critical finding → see the recommendation, end to end, in under 3 minutes

## 11. Suggested Build Timeline (36-hour hackathon)

| Time | Milestone |
|---|---|
| Hrs 0–4 | Repo scaffold, ingestion module, detection for one language (Python) working end-to-end on a test repo |
| Hrs 4–10 | Classification + risk scoring logic, seed the algorithm lookup tables |
| Hrs 10–16 | Recommendation engine, second language support (Java or JS) |
| Hrs 16–24 | Dashboard UI — list view, detail view, filters |
| Hrs 24–30 | CBOM export, polish risk-math visibility, seed a realistic demo repo with known vulnerabilities |
| Hrs 30–36 | End-to-end testing, demo script rehearsal, buffer for bugs |

## 12. Open Questions / Assumptions to Validate Early

- What counts as "time to Q-day" — is a fixed default acceptable, or does the judge expect it configurable?
- How deep does binary/container scanning need to go for MVP, or is source-code scanning enough to demonstrate the concept?
- Does the recommendation engine need to reference live NIST standard names, or is a static lookup table acceptable?
