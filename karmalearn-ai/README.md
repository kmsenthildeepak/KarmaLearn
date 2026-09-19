# KarmaLearn AI Microservice (SIH26101 - MoSPI)

> **Autonomous AI/ML/NLP Intelligence Layer for India's Official Statistical System Capacity Building**  
> *Smart India Hackathon 2026 | Ministry of Statistics and Programme Implementation (MoSPI) | DIID*

---

## 1. Executive Summary

KarmaLearn AI is an independent, modular Python microservice engineered to power the intelligence layer of the **KarmaLearn** platform. It identifies competency gaps across the official statistical workforce, recommends personalized learning paths synthesized from the **iGOT Karmayogi** and **TPAC / NSSTA** catalogs, extracts domain knowledge from official documentation (PDF, PPTX, DOCX), performs Retrieval-Augmented Generation (RAG) using FAISS, generates grounded multiple-choice quizzes, evaluates assessments deterministically, delivers qualitative AI feedback, and maintains an evidence-based continuous competency development loop.

The service is strictly decoupled from the presentation and transactional layers:
- **React Frontend**: Maintained separately by frontend teammates.
- **Spring Boot Backend**: Maintained separately by backend teammates; calls KarmaLearn AI via standard RESTful APIs.
- **KarmaLearn AI**: Python 3.11+ FastAPI service exposing pure REST endpoints.

---

## 2. Architectural Principles & Boundaries

| Component Type | Subsystems | Operational Logic |
| :--- | :--- | :--- |
| **Deterministic Business Logic** | Assessment scoring, quiz scoring, gap calculation, priority classification, recommendation ranking formula, evidence-based competency updates. | **100% Deterministic Python algorithms.** LLMs are strictly forbidden from performing arithmetic, score percentages, or thresholding. |
| **Real AI / NLP / RAG** | Role question generation, semantic topic extraction, FAISS vector retrieval, grounded MCQ generation, pedagogical feedback synthesis. | **Configurable LLM & Vector Pipeline.** Supports real Gemini / OpenAI REST APIs or local deterministic fallback. |
| **Prototype & Demo Data** | Statistical Officer benchmarks (roles.json), Arun Kumar baseline profile, curated iGOT & TPAC learning catalog. | Explicitly labelled with disclaimers as **prototype/demo data** for SIH26101 validation. Not officially gazetted MoSPI thresholds. |
| **Future Integrations** | Live iGOT Karmayogi API, TPAC/NSSTA portal sync, Parichay / MeriPehchaan SSO, Spring Boot transactional database. | Clean RESTful DTO contracts ready for teammate integration. |

---

## 3. Project Directory Structure

```
karmalearn-ai/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI application, CORS, routers, health
│   ├── demo.py                     # End-to-end CLI demonstration script
│   │
│   ├── api/                        # REST API routers
│   │   ├── __init__.py
│   │   ├── assessment.py           # POST /ai/assessment/generate & /evaluate
│   │   ├── competency.py           # POST /ai/competency/analyze & /update
│   │   ├── learning.py             # POST /ai/learning/recommend
│   │   ├── document.py             # POST /ai/document/analyze
│   │   └── quiz.py                 # POST /ai/quiz/generate & /evaluate
│   │
│   ├── core/                       # Core system utilities
│   │   ├── __init__.py
│   │   ├── config.py               # Pydantic Settings & environment variables
│   │   └── logging.py              # Structured, secret-redacting logging
│   │
│   ├── data/                       # Controlled framework ontology & demo catalogs
│   │   ├── competency_framework.json # Official statistical domain ontology
│   │   ├── roles.json              # Statistical Officer demo role specifications
│   │   └── learning_resources.json # Curated iGOT & TPAC learning courses
│   │
│   ├── models/                     # Strict Pydantic v2 data schemas
│   │   ├── __init__.py
│   │   ├── assessment.py           # Blueprint, Question, Answer models
│   │   ├── competency.py           # Gap, Priority, Update models
│   │   ├── document.py             # Chunk, Analysis models
│   │   ├── learning.py             # LearningResource, Recommendation models
│   │   └── quiz.py                 # Grounded MCQ, Evaluation, Feedback models
│   │
│   ├── services/                   # Business and AI intelligence services
│   │   ├── __init__.py
│   │   ├── assessment_service.py   # Question blueprinting and generation
│   │   ├── competency_service.py   # Deterministic gaps and evidence update
│   │   ├── document_service.py     # Multi-format extractors (PDF, PPTX, DOCX)
│   │   ├── feedback_service.py     # AI pedagogical feedback synthesis
│   │   ├── llm_service.py          # LLMProvider abstraction (Real + Mock)
│   │   ├── orchestrator.py         # AIOrchestrator continuous learning loop
│   │   ├── quiz_service.py         # Grounded MCQ generator with citations
│   │   ├── rag_service.py          # Embedding abstraction & FAISS vector store
│   │   ├── recommendation_service.py # Hybrid multi-factor course ranker
│   │   └── scoring_service.py      # Pure deterministic assessment/quiz scoring
│   │
│   └── utils/                      # Processing helpers & validators
│       ├── __init__.py
│       ├── chunker.py              # Boundary-aware text chunker
│       ├── text_cleaner.py         # Normalization & artifact stripper
│       └── validators.py           # Strict question & MCQ validation rules
│
├── sample_docs/
│   └── Introduction_to_Data_Visualization.pdf # Generated sample training PDF
├── tests/                          # Automated Pytest suite (20 tests)
│   ├── __init__.py
│   ├── test_api_integration.py     # FastAPI test client endpoint tests
│   ├── test_competency.py          # Gap and evidence-based update tests
│   ├── test_document.py            # Text cleaning and parsing tests
│   ├── test_quiz_rag.py            # FAISS and grounded MCQ validation tests
│   ├── test_recommendation.py      # Hybrid ranker tests
│   └── test_scoring.py             # Deterministic scoring tests
│
├── uploads/                        # Temporary document upload directory
├── vector_store/                   # Persistent vector indexes
├── generate_sample_pdf.py          # PDF generation script
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment template
├── .gitignore
└── README.md
```

---

## 4. Installation & Quick Start

### Prerequisites
- Python 3.11 or higher
- Windows, Linux, or macOS

### 1. Setup Virtual Environment
```bash
# Navigate to project directory
cd karmalearn-ai

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Windows Command Prompt:
.venv\Scripts\activate.bat
# Linux / macOS:
source .venv/bin/activate
```

### 2. Install Dependencies
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Environment
Create `.env` from `.env.example`:
```bash
# For deterministic offline testing (default):
LLM_PROVIDER=mock
EMBEDDING_PROVIDER=local
PORT=8000
HOST=0.0.0.0

# Optional: To enable Real AI with Gemini or OpenAI:
# LLM_PROVIDER=real
# GEMINI_API_KEY=your_gemini_key_here
# GEMINI_MODEL=gemini-1.5-flash
# or
# OPENAI_API_KEY=your_openai_key_here
# OPENAI_MODEL=gpt-4o-mini
```

---

## 5. Running the Service & Demo

### A. Run the Complete CLI Demonstration
Executes Arun Kumar's entire continuous learning cycle end-to-end:
```bash
python -m app.demo
```

### B. Run the Automated Test Suite
Runs all 20 unit and integration tests:
```bash
pytest -v
```

### C. Start the FastAPI Production Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### D. Interactive Swagger Documentation
Open your browser to:
- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc UI**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- **Health Check**: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

---

## 6. REST API Endpoint Documentation & Examples

### 1. Health Check
`GET /health`

**Response:**
```json
{
  "status": "healthy",
  "service": "KarmaLearn AI",
  "version": "1.0.0",
  "llm_provider": "mock"
}
```

---

### 2. Generate Assessment
`POST /ai/assessment/generate`

**Request:**
```json
{
  "role": "Statistical Officer",
  "department": "Official Statistics",
  "experience_years": 4,
  "current_competencies": {
    "Statistical Analysis": 72.0,
    "Data Visualization": 45.0,
    "Python": 38.0,
    "Data Management": 65.0,
    "Communication": 78.0
  },
  "question_count": 10
}
```

**Response (Summary):**
```json
{
  "assessment_id": "ASSESS-B91F842A",
  "role": "Statistical Officer",
  "department": "Official Statistics",
  "blueprint": {
    "Data Visualization": {"easy": 2, "medium": 1, "hard": 1},
    "Python": {"easy": 2, "medium": 1, "hard": 1},
    "Data Management": {"easy": 0, "medium": 0, "hard": 1},
    "Statistical Analysis": {"easy": 0, "medium": 0, "hard": 1},
    "Communication": {"easy": 0, "medium": 0, "hard": 0}
  },
  "total_questions": 10,
  "questions": [
    {
      "question_id": "Q-DV-001",
      "question": "Which type of chart is most appropriate for displaying the percentage distribution of a categorical variable that sums to 100%?",
      "options": ["Scatter plot", "Pie chart or Donut chart", "Line graph", "Box plot"],
      "correct_option": 1,
      "competency": "Data Visualization",
      "subcompetency": "Chart Selection",
      "difficulty": "easy",
      "weight": 1.0,
      "explanation": "A pie chart or donut chart represents parts of a whole where categories sum to 100%."
    }
  ]
}
```

---

### 3. Evaluate Assessment
`POST /ai/assessment/evaluate`

**Request:**
```json
{
  "assessment_id": "ASSESS-B91F842A",
  "answers": {
    "Q-DV-001": 1,
    "Q-DV-002": 0,
    "Q-PY-001": 2,
    "Q-PY-002": 0,
    "Q-DM-001": 1
  }
}
```

**Response:**
```json
{
  "assessment_id": "ASSESS-B91F842A",
  "total_questions": 5,
  "answered_count": 5,
  "unanswered_count": 0,
  "correct_count": 3,
  "incorrect_count": 2,
  "total_score": 3.0,
  "max_score": 5.0,
  "accuracy_percent": 60.0,
  "competency_scores": {
    "Data Visualization": 50.0,
    "Python": 50.0,
    "Data Management": 100.0
  },
  "difficulty_scores": {
    "easy": 100.0,
    "medium": 33.3
  },
  "question_results": [
    {
      "question_id": "Q-DV-001",
      "competency": "Data Visualization",
      "subcompetency": "Chart Selection",
      "difficulty": "easy",
      "weight": 1.0,
      "user_answer": 1,
      "correct_option": 1,
      "is_correct": true,
      "explanation": "A pie chart or donut chart represents parts of a whole..."
    }
  ]
}
```

---

### 4. Competency Gap Analysis
`POST /ai/competency/analyze`

**Request:**
```json
{
  "role": "Statistical Officer",
  "current_scores": {
    "Statistical Analysis": 72.0,
    "Data Visualization": 45.0,
    "Python": 38.0,
    "Data Management": 65.0,
    "Communication": 78.0
  }
}
```

**Response:**
```json
{
  "role": "Statistical Officer",
  "is_demo_threshold": true,
  "disclaimer": "PROTOTYPE / DEMO THRESHOLDS: Demonstration benchmarks for SIH26101 prototype validation.",
  "gaps": [
    {
      "competency": "Data Visualization",
      "current_score": 45.0,
      "required_score": 80.0,
      "gap": 35.0,
      "priority": "HIGH",
      "role_importance": 1.0
    },
    {
      "competency": "Python",
      "current_score": 38.0,
      "required_score": 70.0,
      "gap": 32.0,
      "priority": "HIGH",
      "role_importance": 1.0
    },
    {
      "competency": "Data Management",
      "current_score": 65.0,
      "required_score": 75.0,
      "gap": 10.0,
      "priority": "MEDIUM",
      "role_importance": 1.0
    },
    {
      "competency": "Statistical Analysis",
      "current_score": 72.0,
      "required_score": 80.0,
      "gap": 8.0,
      "priority": "LOW",
      "role_importance": 1.0
    },
    {
      "competency": "Communication",
      "current_score": 78.0,
      "required_score": 70.0,
      "gap": -8.0,
      "priority": "LOW",
      "role_importance": 1.0
    }
  ],
  "priority_summary": {
    "HIGH": ["Data Visualization", "Python"],
    "MEDIUM": ["Data Management"],
    "LOW": ["Statistical Analysis", "Communication"]
  },
  "ai_summary": "The learner exhibits solid performance in Communication and Statistical Analysis. Immediate capacity building is required in Data Visualization and Python (both HIGH priority)."
}
```

---

### 5. Personalized Learning Recommendations
`POST /ai/learning/recommend`

**Request:**
```json
{
  "role": "Statistical Officer",
  "department": "Official Statistics",
  "gaps": {
    "Data Visualization": 35.0,
    "Python": 32.0,
    "Data Management": 10.0
  }
}
```

**Response (Summary):**
```json
{
  "role": "Statistical Officer",
  "department": "Official Statistics",
  "disclaimer": "PROTOTYPE CATALOG: Curation contains demonstration iGOT and TPAC records for SIH26101 validation.",
  "total_recommended_hours": 29.0,
  "learning_paths": [
    {
      "competency": "Python",
      "priority": "HIGH",
      "estimated_learning_time_hours": 6.0,
      "modules_summary": ["Variables, Collections and Loops", "Pandas Series and DataFrames", "Data Analysis with Python"],
      "resources": [
        {
          "id": "IGOT-PY-001",
          "source": "IGOT",
          "title": "Python Basics for Official Statisticians",
          "duration_hours": 2.0,
          "level": "Beginner",
          "recommendation_score": 93.5,
          "matched_competency": "Python",
          "priority": "HIGH",
          "reason": "Addresses Python (HIGH priority, gap 32.0). Tailored for Statistical Officer via IGOT."
        }
      ]
    }
  ]
}
```

---

### 6. Document Upload & Intelligence Analysis
`POST /ai/document/analyze` (Content-Type: `multipart/form-data`)

**Form Data:**
- `file`: Select PDF, PPTX, or DOCX file.

**Response:**
```json
{
  "document_id": "DOC-7B9D694F",
  "filename": "DOC-7B9D694F_Introduction_to_Data_Visual.pdf",
  "file_type": "PDF",
  "page_or_slide_count": 5,
  "total_chunks": 7,
  "topics_detected": [
    "Bar Charts",
    "Pie Charts",
    "Histograms",
    "Scatter Plots",
    "Data Interpretation"
  ],
  "extracted_competencies": ["Data Visualization"],
  "sample_chunks": [
    {
      "chunk_id": "DOC-7B9D694F-CH01",
      "document_id": "DOC-7B9D694F",
      "document_name": "DOC-7B9D694F_Introduction_to_Data_Visual.pdf",
      "page_or_slide": 1,
      "text": "Bar charts use categorical lengths along a common axis, providing superior visual comparison...",
      "topics": ["Bar Charts"],
      "char_count": 310
    }
  ],
  "message": "Document analyzed successfully. 7 semantic chunks and 5 topics detected."
}
```

---

### 7. Grounded Quiz Generation
`POST /ai/quiz/generate`

**Request:**
```json
{
  "document_id": "DOC-7B9D694F",
  "topic": "Data Visualization",
  "competency": "Data Visualization",
  "difficulty": "medium",
  "question_count": 5
}
```

**Response:**
```json
{
  "quiz_id": "QUIZ-8E92B104",
  "document_id": "DOC-7B9D694F",
  "competency": "Data Visualization",
  "topic": "Data Visualization",
  "total_questions": 5,
  "questions": [
    {
      "question_id": "QUIZ-8E92B104-Q01",
      "question": "A histogram is best used to show which of the following statistical characteristics?",
      "options": [
        "Category rankings among discrete nominal classes",
        "The distribution and frequency spread of a continuous numeric variable",
        "Geographic boundaries of administrative districts",
        "Exact financial ledger balances over time"
      ],
      "correct_option": 1,
      "difficulty": "easy",
      "competency": "Data Visualization",
      "topic": "Histograms",
      "explanation": "Histograms divide continuous numeric data into adjacent bins to visualize frequency distribution.",
      "source_chunk_ids": ["DOC-7B9D694F-CH02"],
      "page_or_slide": 2,
      "source_quote": "Histograms display the underlying frequency distribution of a continuous variable by grouping values into adjacent bins."
    }
  ]
}
```

---

### 8. Evaluate Quiz and Receive AI Feedback
`POST /ai/quiz/evaluate`

**Request:**
```json
{
  "quiz_id": "QUIZ-8E92B104",
  "answers": {
    "QUIZ-8E92B104-Q01": 1,
    "QUIZ-8E92B104-Q02": 0,
    "QUIZ-8E92B104-Q03": 1,
    "QUIZ-8E92B104-Q04": 1,
    "QUIZ-8E92B104-Q05": 1
  }
}
```

**Response:**
```json
{
  "quiz_id": "QUIZ-8E92B104",
  "total_questions": 5,
  "correct_count": 5,
  "incorrect_count": 0,
  "score": 5.0,
  "accuracy_percent": 100.0,
  "competency_scores": {
    "Data Visualization": 100.0
  },
  "topic_scores": {
    "Histograms": 100.0,
    "Bar Charts": 100.0,
    "Scatter Plots": 100.0,
    "Data Interpretation": 100.0
  },
  "difficulty_scores": {
    "easy": 100.0,
    "medium": 100.0,
    "hard": 100.0
  },
  "feedback": {
    "strengths": [
      "Strong mastery of basic chart selection and categorical comparison fundamentals.",
      "Accurate comprehension of histogram distributions and continuous variable binning.",
      "Solid understanding of bivariate relationships using scatter plots."
    ],
    "weaknesses": [
      "Nuanced edge cases in multi-dimensional dashboard design require reinforcement."
    ],
    "topics_needing_practice": ["Advanced Visual Interpretation"],
    "suggested_next_step": "Proceed to the intermediate course 'Statistical Charts and Graphs for MoSPI Publications' (TPAC-DV-002).",
    "summary": "You demonstrated strong understanding of basic chart selection and distributional plotting."
  },
  "question_breakdown": []
}
```

---

### 9. Evidence-Based Competency Update
`POST /ai/competency/update`

**Request:**
```json
{
  "learner_id": "LEARNER-ARUN-001",
  "competency": "Data Visualization",
  "previous_score": 45.0,
  "quiz_accuracy": 100.0,
  "question_difficulty": "medium",
  "topic_coverage": 1.0,
  "question_count": 5,
  "learning_activity": "Completed Grounded RAG Quiz on Data Visualization"
}
```

**Response:**
```json
{
  "competency": "Data Visualization",
  "previous_score": 45.0,
  "learning_gain": 22.0,
  "new_score": 67.0,
  "model_name": "MVP evidence-based competency update model",
  "gain_breakdown": {
    "accuracy_factor": 1.0,
    "difficulty_factor": 1.0,
    "coverage_factor": 1.0,
    "count_factor": 1.0,
    "headroom": 55.0,
    "calculated_gain": 22.0
  },
  "explanation": "Competency 'Data Visualization' increased by +22.0 points (from 45.0 to 67.0) based on 100% accuracy across 5 medium-level questions with 100% topic coverage."
}
```

---

## 7. Integration Guide for Spring Boot Teammates

Your Spring Boot teammates can call this microservice using Spring's `RestClient` or `WebClient`.

### Spring Boot RestClient Example
```java
@Service
public class KarmaLearnAiClient {

    private final RestClient restClient;

    public KarmaLearnAiClient(@Value("${karmalearn.ai.url:http://localhost:8000}") String baseUrl) {
        this.restClient = RestClient.builder()
                .baseUrl(baseUrl)
                .defaultHeader(HttpHeaders.CONTENT_TYPE, MediaType.APPLICATION_JSON_VALUE)
                .build();
    }

    // 1. Analyze Competency Gaps
    public CompetencyAnalyzeResponse analyzeGaps(CompetencyAnalyzeRequest request) {
        return restClient.post()
                .uri("/ai/competency/analyze")
                .body(request)
                .retrieve()
                .body(CompetencyAnalyzeResponse.class);
    }

    // 2. Recommend Learning Paths
    public LearningRecommendResponse getRecommendations(LearningRecommendRequest request) {
        return restClient.post()
                .uri("/ai/learning/recommend")
                .body(request)
                .retrieve()
                .body(LearningRecommendResponse.class);
    }

    // 3. Generate Grounded Quiz
    public QuizGenerateResponse generateQuiz(QuizGenerateRequest request) {
        return restClient.post()
                .uri("/ai/quiz/generate")
                .body(request)
                .retrieve()
                .body(QuizGenerateResponse.class);
    }

    // 4. Update Competency Post-Quiz
    public CompetencyUpdateResponse updateCompetency(CompetencyUpdateRequest request) {
        return restClient.post()
                .uri("/ai/competency/update")
                .body(request)
                .retrieve()
                .body(CompetencyUpdateResponse.class);
    }
}
```

---

## 8. Alignment with SIH26101 MoSPI Requirements

| SIH26101 Problem Statement Clause | KarmaLearn AI Microservice Implementation |
| :--- | :--- |
| **"Identifies competency gaps"** | Deterministic gap calculation against controlled MoSPI ontology (`competency_framework.json` and `roles.json`). Categorical priority classification (HIGH: $\ge 25$, MEDIUM: $\ge 10$, LOW: $< 10$). |
| **"Recommends personalized training through integration with iGOT Karmayogi"** | Multi-factor hybrid ranking algorithm (40% gap match, 20% role relevance, 15% skill level, 10% prerequisite, 10% history penalty, 5% duration preference) over unified iGOT and TPAC/NSSTA catalog records. |
| **"Generating Quizzes and MCQs from uploaded learning materials"** | Multi-format document parser (PyMuPDF for PDF, python-pptx for PPTX, python-docx for DOCX), semantic chunking, hybrid topic extraction, FAISS vector search, and grounded MCQ generator with source citations and page numbers. |
| **"Strengthen capacity building in India's Official Statistical System"** | Tailored domain competencies (National Accounts, Price Statistics, Labour Statistics, Sampling, Python for Statistics, Data Visualization, GSBPM quality gates). Bounded, evidence-based competency update model closing the continuous learning cycle. |

---

## 9. License & Attribution

Developed for **Smart India Hackathon 2026 (SIH26101)**.  
Domain: Ministry of Statistics and Programme Implementation (MoSPI) — Data Informatics & Innovation Division (DIID).
