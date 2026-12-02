# CogniGraph

**A Socratic AI learning platform for document-grounded, interactive study.**

CogniGraph helps learners study course material through conversational tutoring. It combines PDF ingestion, retrieval-augmented generation (RAG), Socratic dialogue, quizzes, and visual learning features in a full-stack application.

> **Project status:** Final-year project / portfolio demonstration. The evaluation results below are preliminary project-level tests, not an independently validated research benchmark.

## Overview

Learners can upload course documents and use them as the knowledge source for study conversations. CogniGraph processes the documents, indexes their content, retrieves relevant passages, and uses an LLM to generate course-aware responses. The Socratic tutoring flow is designed to encourage reasoning through guided questions rather than simply returning answers.

## Core features

- **PDF ingestion:** Extracts and processes course documents for retrieval.
- **Course-scoped RAG:** Uses ChromaDB and BGE-M3 embeddings to retrieve relevant material for a selected course.
- **Socratic tutoring:** Supports multi-turn learning conversations and guided explanations.
- **LLM integration:** Configurable LLM backend for response generation.
- **Quizzes and learning visuals:** Includes quiz and visualization features in the application.
- **API and web interface:** FastAPI backend with a React, TypeScript, and Vite frontend.
- **Persistent application data:** SQLite for application records and ChromaDB for vector retrieval.

## Architecture

```text
Learner
  │
  ▼
React + TypeScript + Vite frontend
  │  HTTP / JSON
  ▼
FastAPI backend
  ├── Authentication and course management
  ├── PDF ingestion
  │     └── Text extraction and chunking
  ├── RAG retrieval
  │     ├── BGE-M3 embeddings
  │     └── ChromaDB vector store
  ├── Socratic tutoring engine
  ├── LLM backend
  └── Quiz and visualization features
        │
        ▼
SQLite application database
```

## Technology stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, TypeScript, Vite |
| Retrieval | LangChain integration, ChromaDB |
| Embeddings | BAAI/bge-m3 |
| Language model | Configurable hosted or local LLM backend |
| Database | SQLite |
| Document processing | PDF ingestion and text chunking |

## Repository structure

```text
CogniGraph/
├── api_main.py                 # FastAPI application and API routes
├── config.py                   # Application configuration
├── requirements-api.txt        # Backend dependencies
├── frontend/                   # React + TypeScript + Vite application
├── ingestion/                  # Document ingestion pipeline
├── rag/                        # Embeddings, vector store, retrieval
├── llm/                        # LLM integration and Socratic tutoring
├── router/                     # Routing and multimodal logic
├── adapter/                    # Fine-tuning adapter artifacts, if available
├── CogniGraph_Phase1_Dataset/  # Retrieval evaluation materials and reports
├── CogniGraph_Phase4_Answer_Evaluation/
└── CogniGraph_Phase5_Socratic_Evaluation/
```

Some local runtime data, uploaded course PDFs, private evaluation answer keys, raw evaluation transcripts, and temporary files are intentionally not included in the public repository.

## Run locally

### 1. Requirements

- Python 3.10 or newer (use the version supported by the installed dependencies)
- Node.js and npm
- An LLM provider/API key if using a hosted model backend

### 2. Clone the repository

```powershell
git clone <REPOSITORY-URL>
cd <REPOSITORY-FOLDER>
```

### 3. Set up the backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.txt
```

Create a local `.env` file in the project root. For the hosted OpenAI backend used in the current demonstration, the configuration includes:

```env
COGNIGRAPH_LLM_BACKEND=openai
COGNIGRAPH_OPENAI_MODEL=gpt-6.1-sol
COGNIGRAPH_OPENAI_REASONING_EFFORT=low
OPENAI_API_KEY=your_api_key_here
```

Use your own API key. Never commit `.env` or paste credentials into issue reports. The backend configuration supports selecting the LLM backend; check `config.py` for the current supported options and defaults.

Start the API from the project root:

```powershell
python -m uvicorn api_main:app --reload --host 127.0.0.1 --port 8000
```

Health check:

```text
http://127.0.0.1:8000/api/health
```

FastAPI documentation (when enabled):

```text
http://127.0.0.1:8000/docs
```

### 4. Set up the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite in the terminal.

### 5. Use the application

1. Register or sign in.
2. Create or select a course.
3. Upload the course PDF material.
4. Allow the ingestion pipeline to process and index the documents.
5. Start a course conversation and explore the tutoring, quiz, and visualization features available in the interface.

## Evaluation summary

The project was evaluated using a small set of course-based questions and multi-turn tutoring scenarios. These results are useful as portfolio evidence, but they should be interpreted within the limits of the evaluation design.

### Retrieval evaluation

| Metric | Result |
|---|---:|
| Evaluation questions | 50 |
| Top-k | 5 |
| Document-level Hit Rate@5 | **100.0%** |
| Document-level Precision@5 | **96.8%** |
| Document-level MRR | **1.00** |

The retrieval benchmark covered three subject areas: climate science, public health, and development economics. These are **document-level source retrieval metrics**. They do not establish exact passage-level relevance or answer correctness. Page-level metrics were excluded because PDF page-offset alignment had not been verified.

### Answer-generation evaluation

| Metric | Mean score (out of 5) |
|---|---:|
| Correctness | **4.20** |
| Groundedness | **4.67** |
| Relevance | **4.53** |

This evaluation used 15 questions. Scores were produced by an automated LLM judge using the same configured model backend as generation, so they are preliminary estimates and may contain evaluator bias. They are not independent human ratings.

### Socratic tutoring evaluation

| Dimension | Score (out of 5) |
|---|---:|
| Guided learning | **4** |
| Question quality | **3** |
| Misconception handling | **3** |
| Adaptive guidance | **5** |
| Course grounding | **2** |
| Mean overall score | **3.2** |

The run completed five three-turn scenarios (15 learner turns). Each dimension was represented by a small scenario set, so these scores are exploratory indicators rather than broad pedagogical validation. Course grounding and question quality were identified as improvement areas.

## Model and inference notes

A fine-tuned Llama 3.2 3B LoRA adapter was prepared as a separate project artifact/experiment. **It is not the active inference model in the current hosted-backend demonstration.** The current live demo uses the LLM backend selected in the local configuration (OpenAI in the evaluated run). Do not interpret the presence of the adapter files as evidence that the deployed application is currently serving responses from that adapter.

## Screenshots and evidence

The repository includes selected retrieval-evaluation visuals and reports. For example:

![RAG retrieval evaluation dashboard](CogniGraph_Phase1_Dataset/CogniGraph_RAG_Retrieval_Dashboard.png)

![Example retrieval result](CogniGraph_Phase1_Dataset/CogniGraph_Retrieval_Example_Q003.png)

Additional evaluation summaries are available in the Phase 4 and Phase 5 evaluation folders.

## Limitations and future improvements

- Improve source/page alignment and passage-level retrieval evaluation.
- Improve Socratic question quality and consistency of course-grounded responses.
- Add broader human review of generated answers and tutoring sessions.
- Expand test coverage for quiz and visualization workflows.
- Measure API latency and reliability under a defined test workload.

## Security and data handling

- Keep API keys and secrets in a local `.env` file.
- Do not commit user credentials, private answer keys, raw conversation transcripts, local databases, or uploaded course documents.
- Review document copyright and redistribution permissions before sharing source PDFs.

## Author

**Ikram**  
BS Computer Science  
University of Azad Jammu and Kashmir

---

*CogniGraph was developed as a final-year project to explore retrieval-augmented generation and Socratic AI tutoring for interactive learning.*
