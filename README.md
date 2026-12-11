# KarmaLearn (SIH26101 Prototype)

**Continuous Competency Gap Analysis, Hybrid Learning Path Recommendation, and Grounded RAG Quiz Engine**

> **Important Scope Notice:** This repository implements a working Smart India Hackathon 2026 (`SIH26101`) prototype. Role competency thresholds (`roles.json`), sample official profiles, and course catalog entries modeled after iGOT Karmayogi and TPAC/NSSTA (`learning_resources.json`) are curated demonstration datasets rather than live government portal integrations.

---

## 1. System Architecture

KarmaLearn uses a strict three-tier architecture where each layer owns its responsibilities:

1. **React + Vite Frontend (`karmalearn/`)**
   - Communicates exclusively with the Spring Boot backend over REST (`VITE_API_BASE_URL`, defaulting to `http://localhost:8081/api` for local dev).
   - Never connects directly to the Python AI service.
   - Displays learner authentication, onboarding, diagnostic assessments, competency gaps, hybrid learning recommendations, document upload & RAG-cited MCQs, updated competency progression charts (Recharts), and the 12-stage Continuous Learning Cycle telemetry view.

2. **Spring Boot Backend (`karmalearn-backend/`, Java 21)**
   - Owns authentication/session tokens, learner profiles, persisted competency histories, uploaded document metadata (`DocumentRecord`), quiz sessions (`QuizSession`), and cycle history (`LearningCycle`) in relational storage (MySQL in production, H2 in tests).
   - Enforces request validation, learner authorization checks (`Authorization: Bearer <token>`), and topic/competency consistency against stored document analysis metadata before delegating intelligence operations to FastAPI (`KarmaLearnAiClient`).
   - Instruments wall-clock database read/write and AI HTTP call timings (`spring_boot_db_read_ms`, `ai_service_http_ms`, `spring_boot_db_write_ms`, `spring_boot_total_ms`).

3. **Python FastAPI AI Microservice (`karmalearn-ai/`, Python 3.11)**
   - **Deterministic Business Logic:** Assessment/quiz scoring, gap math (`gap = required - current`, clamped 0–100 scores, negative gap indicating above-target mastery), priority classification (`HIGH >= 25`, `MEDIUM >= 10`, `LOW < 10`), hybrid course ranking, and evidence-based score updates.
   - **Document & RAG Pipeline:** Multi-format extraction (PDF/PPTX/DOCX), boundary-aware chunking, hybrid topic/competency mapping, FAISS / NumPy cosine vector indexing with persisted chunk & document metadata (`_docinfo.json`), and positive-similarity retrieval.
   - **Strict Quiz Grounding:** Every generated MCQ requires verbatim `source_quote` support, exact `source_chunk_ids`, validated `page_or_slide`, structural concept filtering (rejecting heading fragments and arbitrary character slices), cross-concept distractor rejection, semantic deduplication, and server-side regeneration history tracking. Insufficient grounded material returns HTTP `422` rather than fabricating ungrounded questions.
   - **Truthful Execution Telemetry:** Each cycle stage reports `execution_type` accurately (e.g., `DETERMINISTIC`, `HYBRID`, `AI_SEMANTIC (LOCAL_EMBEDDING)`, and `DETERMINISTIC_MOCK` vs `AI_SERVICE (<PROVIDER>)` depending on configured LLM provider) plus `perf_counter` stage timings.

---

## 2. Running Locally

### Python AI Service (`http://127.0.0.1:8000`)
```powershell
cd karmalearn-ai
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Spring Boot Backend (`http://127.0.0.1:8081`)
Requires JDK 21 and either configured MySQL credentials (via environment variables) or test H2 configuration:
```powershell
cd karmalearn-backend
mvn clean test
```

### React Frontend (`http://localhost:5173`)
```powershell
cd karmalearn
npm install
npm run build
npm run dev
```

---

## 3. Automated Test Verification

- **Python AI Suite:** `pytest -v` (115 tests covering API integration, blueprint enforcement, diversity, assessment persistence, competency math, hybrid/enrichment recommendations, document analysis, RAG provenance, strict grounding, and 12-stage continuous learning orchestration).
- **Spring Boot Backend Suite:** `mvn clean test` (46 tests covering auth, learner onboarding, assessments, competencies, learning paths, document analysis, quiz validation/consistency/ownership, and cycle telemetry/failure safety).
- **Frontend Build & Lint:** `npm run build` and `npm run lint` (`oxlint`).
