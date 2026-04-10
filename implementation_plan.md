# AI-Powered Data Loss Prevention (DLP) System Execution Plan

This execution plan breaks down the development of the AI-Powered DLP shield into 4 main phases, as structured in the `MASTER_PROMPTS.md` and `DLP_Project_Blueprint.docx` files. It ensures an orderly establishment of the application's core systems, AI layers, monitoring dashboards, and deployment packaging.

## User Review Required

> [!IMPORTANT]
> Please review the phased breakdown below to ensure it perfectly aligns with how you prefer to execute the work. Once you approve this plan, I will start executing Phase 1 precisely as defined here.

## Proposed Changes

### Phase 1 — Project Setup & Skeleton
The foundational step to establish the boilerplate and initial server.

*   **Task 1**: Create the project directory structure (`api`, `dashboard`, `demo`, `tests`).
*   **Task 2**: Write `requirements.txt` pinning all dependencies (FastAPI, uvicorn, transformers, torch, streamlit, PyMuPDF, etc.).
*   **Task 3**: Create `.env` file with essential configurations.
*   **Task 4**: Create `api/models.py` detailing Pydantic schemas (`AnalyzeRequest`, `DetectedEntity`, `AnalyzeResponse`).
*   **Task 5**: Create `api/database.py` setting up an SQLite schema (`incidents` table) and functions.
*   **Task 6**: Create `api/main.py` with FastAPI initialization, CORS, dummy `/analyze`, and healthcheck routes.
*   **Task 7**: Ensure the environment builds and the blank API server responds.

---

### Phase 2A — PII Classifier (Layer 1 + 2)
The core detection logic utilizing regex for speed and NLP models for contextual correctness.

*   **Task 1**: Implement `detect_pii_regex()` in `api/detector.py` capturing patterns for Aadhar, PAN, SSN, Credit Cards, Emails, etc.
*   **Task 2**: Implement `is_test_context()` checking for sample/demo contexts using static keywords. 
*   **Task 3**: Implement `detect_pii_ml()` fetching the lazy-loaded HuggingFace pipeline (`dslim/bert-base-NER`).
*   **Task 4**: Write the central `analyze_text()` orchestrator to merge regex, contextual overrides, and ML model outputs.
*   **Task 5**: Connect `analyze_text()` to the `POST /analyze` FastAPI handler and bridge it to the SQLite database.

---

### Phase 2B — Chunking Detector & OCR (Layer 3 + 4)
Adding sophisticated protections for behavioral/network patterns and complex media types.

*   **Task 1**: Implement `ChunkingDetector` class in `api/chunking.py` utilizing a sliding time-window to identify uniform, repeated outgoing packets.
*   **Task 2**: Write the `POST /packet` router on FastAPI, integrating `ChunkingDetector`.
*   **Task 3**: Implement `extract_text_from_file()` in `api/detector.py` supporting PyTesseract/Pillow (images), PyMuPDF (PDFs), and python-docx (docx).
*   **Task 4**: Create the `POST /analyze-file` API route merging the OCR text outputs to the main `analyze_text()` engine.

---

### Phase 3 — Monitor Dashboard & Docker
Adding visual real-time monitoring and containerizing the solution for standard deployment.

*   **Task 1**: Build the Streamlit dashboard in `dashboard/app.py` displaying the 4 main KPI metric cards and Plotly pie graphs.
*   **Task 2**: Generate a real-time event dataframe block and manual API invocation area for demo capabilities.
*   **Task 3**: Create `GET /incidents` handler in `main.py` to fuel the dashboard.
*   **Task 4**: Script up the `Dockerfile` handling system libraries required for OCR, followed by `docker-compose.yml`.

---

### Phase 4 — Testing & Demo Polish
Refining the product for live demonstrations via specific scripted scenario setups and unit validations.

*   **Task 1**: Build the automated scenario script in `demo/run_demo.py` featuring basic PII bypasses, chunking attacks, and context-based allow rules.
*   **Task 2**: Write the core automated testing module `tests/test_detector.py` featuring 10+ edge cases checking redactions, latency constraints (<200ms), and pattern checks.
*   **Task 3**: Complete full integration checks confirming <5% False Positive Rate via synthetic benchmarks.

## Open Questions

> [!WARNING]
> *   Do you want to proceed phase by phase and execute manual verification checks at the end of each phase before jumping to the next?

## Verification Plan

### Automated Tests
Run `pytest tests/ -v --tb=short` after Phase 4 to yield an accuracy reading ensuring all edge cases are met.

### Manual Verification
Run the FastAPI instance locally and ping curl payloads natively before bringing up Streamlit arrays logic. Simulate the payload chunking behavior through the provided python `requests` loops to mimic real-world breaches.
