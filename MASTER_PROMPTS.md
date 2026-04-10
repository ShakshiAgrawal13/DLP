# MASTER PROMPT DOCUMENT
# AI-Powered Data Loss Prevention System
# For Antigravity Agent — Phase-wise Execution
# =============================================
# INSTRUCTIONS: Copy each PHASE PROMPT separately into Antigravity.
# Complete one phase fully before starting the next.
# =============================================


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 1 PROMPT — Project Setup & Skeleton
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You are an expert Python engineer. Set up a complete project scaffold for an AI-Powered Data Loss Prevention (DLP) system. Follow these exact steps:

STEP 1 — Create this exact folder structure:
```
dlp-shield/
├── api/
│   ├── main.py           (FastAPI app entry point)
│   ├── models.py         (Pydantic request/response schemas)
│   ├── detector.py       (PII detection logic)
│   ├── chunking.py       (Chunking attack detector)
│   └── database.py       (SQLite logging)
├── dashboard/
│   └── app.py            (Streamlit dashboard)
├── demo/
│   └── run_demo.py       (Demo scenario scripts)
├── tests/
│   └── test_detector.py  (pytest test suite)
├── .env                  (environment config)
├── requirements.txt      (all dependencies)
├── Dockerfile            (container for API)
└── docker-compose.yml    (full stack)
```

STEP 2 — Create requirements.txt with exactly these packages:
```
fastapi==0.111.0
uvicorn==0.30.1
transformers==4.41.0
torch==2.3.0
sentencepiece==0.2.0
pydantic==2.7.0
pytesseract==0.3.10
Pillow==10.3.0
PyMuPDF==1.24.3
python-docx==1.1.2
streamlit==1.35.0
plotly==5.22.0
requests==2.32.3
pytest==8.2.2
python-dotenv==1.0.1
```

STEP 3 — Create .env file:
```
MODEL_NAME=dslim/bert-base-NER
CONFIDENCE_THRESHOLD=0.85
MAX_TEXT_LENGTH=10000
API_PORT=8000
DASHBOARD_PORT=8501
DB_PATH=./incidents.db
LOG_LEVEL=INFO
```

STEP 4 — Create api/models.py with these Pydantic schemas:
```python
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class AnalyzeRequest(BaseModel):
    text: str
    user_id: Optional[str] = "anonymous"
    destination: Optional[str] = "unknown"

class DetectedEntity(BaseModel):
    type: str
    value: str
    start: int
    end: int
    confidence: float

class AnalyzeResponse(BaseModel):
    action: str          # "BLOCKED", "ALLOWED", "REDACTED"
    reason: str
    confidence: float
    entities: List[DetectedEntity]
    redacted_text: str
    latency_ms: float
    timestamp: str
```

STEP 5 — Create api/main.py as a basic FastAPI skeleton:
- Import AnalyzeRequest, AnalyzeResponse from models
- Create POST /analyze endpoint that returns a dummy ALLOWED response for now
- Add GET /health endpoint returning {"status": "ok"}
- Add GET /stats endpoint returning {"total": 0, "blocked": 0, "allowed": 0}
- Include CORS middleware for Streamlit dashboard access
- Load .env variables using python-dotenv

STEP 6 — Install all requirements and verify the server starts:
```bash
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```
Confirm: curl http://localhost:8000/health returns {"status": "ok"}

STEP 7 — Create api/database.py:
- Create SQLite database with table: incidents(id, timestamp, user_id, destination, text_preview, risk_score, action, reason)
- Write functions: save_incident(data), get_recent_incidents(limit=100), get_stats()
- text_preview should store only first 50 characters of the analyzed text

OUTPUT: Confirm all files created, server runs, health check passes.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 2A PROMPT — PII Classifier (Layer 1 + Layer 2)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You are an expert ML engineer. Build the PII detection engine for the DLP system. The detection works in 2 layers — Layer 1 is fast regex, Layer 2 is the ML model. Both must run in under 100ms total.

STEP 1 — Build LAYER 1: Regex PII Detector in api/detector.py

Write a function `detect_pii_regex(text: str) -> list` that detects:
```
Indian PII:
  - Aadhar: r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'
  - PAN: r'\b[A-Z]{5}\d{4}[A-Z]\b'
  - Indian Phone: r'\b[6-9]\d{9}\b'
  - Voter ID: r'\b[A-Z]{3}\d{7}\b'

Global PII:
  - SSN: r'\b\d{3}-\d{2}-\d{4}\b'
  - Credit Card: r'\b(?:\d{4}[\s-]?){3}\d{4}\b'
  - Email: r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
  - IP Address: r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
```
Return list of dicts: [{"type": "AADHAR", "value": "XXXX", "start": 0, "end": 14, "confidence": 1.0}]

STEP 2 — Build LAYER 2: Context Analyzer

Write a function `is_test_context(text: str) -> bool` that returns True if text contains any of:
["test", "demo", "dummy", "sample", "fake", "placeholder", "example", "mock", "trial", "sandbox"]

If is_test_context() returns True → set action to "ALLOWED" with reason "Test/demo context detected"
If is_test_context() returns False AND pii found → set action to "BLOCKED"

STEP 3 — Build LAYER 2: ML NER Model

Write a function `detect_pii_ml(text: str) -> list` that:
- Loads pipeline("token-classification", model="dslim/bert-base-NER") on first call (lazy load)
- Caches the pipeline in a module-level variable so it only loads once
- Runs inference on the text
- Maps NER labels to PII types: PER→PERSON_NAME, ORG→ORGANIZATION, LOC→LOCATION
- Returns same format as regex function

STEP 4 — Build main orchestrator function `analyze_text(text: str, user_id: str, destination: str) -> dict`

Logic flow:
```
1. Start timer
2. Run detect_pii_regex(text) — fast, runs always
3. If no regex hits → Run detect_pii_ml(text) — slower, only if needed
4. Run is_test_context(text)
5. Combine all detected entities (deduplicate by position)
6. Determine action:
   - If entities found AND NOT test context → "BLOCKED"
   - If entities found AND test context → "ALLOWED" (reason: test context)
   - If no entities → "ALLOWED" (reason: no PII detected)
7. Build redacted_text: replace each entity span with [REDACTED-{TYPE}]
8. Calculate confidence: max confidence across all entities, or 0.99 if none found
9. Stop timer, record latency_ms
10. Return full AnalyzeResponse dict
```

STEP 5 — Connect to main.py

Update the POST /analyze endpoint in main.py to:
- Call analyze_text(request.text, request.user_id, request.destination)
- Call save_incident() from database.py with the result
- Return the AnalyzeResponse

STEP 6 — Test with these 5 cases:
```python
# Should BLOCK
{"text": "Customer Aadhar number is 1234 5678 9012"}
{"text": "Please charge credit card 4111-1111-1111-1111 for $500"}

# Should ALLOW (test context)
{"text": "Test Aadhar 1234 5678 9012 for demo purposes"}

# Should ALLOW (no PII)
{"text": "The quarterly report shows 12% growth in APAC region"}

# Should BLOCK with redacted version
{"text": "Send invoice to rahul@company.com, PAN ABCDE1234F"}
```

Verify: All 5 tests return correct action. Measure latency — must be under 100ms for regex cases.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 2B PROMPT — Chunking Detector (Layer 3) + OCR (Layer 4)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You are an expert in network security and ML. Build the advanced detection layers for the DLP system.

STEP 1 — Build api/chunking.py: Chunking Attack Detector

```python
# Full implementation required:
from collections import defaultdict
import time

class ChunkingDetector:
    def __init__(self, window_seconds=60, min_packets=5, size_variance_threshold=100):
        self.history = defaultdict(list)  # dest_ip -> [(size, timestamp)]
        self.window_seconds = window_seconds
        self.min_packets = min_packets
        self.size_variance_threshold = size_variance_threshold
    
    def record_packet(self, dest_ip: str, packet_size: int, process_name: str) -> dict:
        """
        Record outbound packet and check for chunking pattern.
        Returns: {"alert": bool, "reason": str, "severity": str}
        """
        # IMPLEMENT:
        # 1. Append (packet_size, time.time(), process_name) to self.history[dest_ip]
        # 2. Clean entries older than window_seconds
        # 3. If len(recent) >= min_packets:
        #      sizes = [s for s,_,_ in recent]
        #      if max(sizes) - min(sizes) < size_variance_threshold:
        #           → ALERT: chunking detected
        #           → include: packet_count, avg_size, dest_ip, process_name in reason
        # 4. Return {"alert": False} if no pattern found
```

Write the full implementation. Also add:
- `get_suspicious_processes() -> list`: returns all dest_ips currently flagged
- `reset(dest_ip: str)`: clears history for a given IP (call after blocking)

STEP 2 — Add POST /packet endpoint to main.py:
```
Request: {"dest_ip": "1.2.3.4", "packet_size": 1024, "process_name": "python.exe"}
Response: {"alert": true/false, "reason": "...", "action": "BLOCKED/ALLOWED"}
```
If alert → save to database as incident with action="BLOCKED", reason=chunking reason

STEP 3 — Build OCR module: add function `extract_text_from_file(file_bytes: bytes, filename: str) -> str` in api/detector.py

Logic:
```
If filename ends with .png, .jpg, .jpeg, .bmp, .tiff:
    Use PIL.Image.open() + pytesseract.image_to_string()
    
If filename ends with .pdf:
    Use fitz.open() (PyMuPDF), extract text from all pages
    
If filename ends with .docx:
    Use python-docx Document(), extract all paragraph text
    
If filename ends with .txt:
    Decode bytes as UTF-8
    
Return extracted text string (empty string if extraction fails)
```

STEP 4 — Add POST /analyze-file endpoint to main.py:
- Accept `UploadFile` using FastAPI's `File()` and `UploadFile`
- Read file bytes, call extract_text_from_file()
- Pass extracted text to analyze_text()
- Return same AnalyzeResponse format

STEP 5 — Test chunking detector:
```python
import requests, time

detector_url = "http://localhost:8000/packet"

# Simulate chunking attack — 10 packets of exactly 1024 bytes to same IP
for i in range(10):
    requests.post(detector_url, json={
        "dest_ip": "185.220.101.1",
        "packet_size": 1024,
        "process_name": "python.exe"
    })
    time.sleep(1)

# After 5th packet, should return alert: true
```

Verify: alert triggers on 5th+ packet. Reason message includes packet count and dest IP.

STEP 6 — Test OCR: create a test image with PII text using Pillow, run through /analyze-file, confirm PII is detected.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 3A PROMPT — Streamlit Dashboard
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You are an expert in Streamlit and data visualization. Build the live DLP monitoring dashboard.

STEP 1 — Build dashboard/app.py with this exact layout:

HEADER: "🛡️ AI DLP Shield — Live Monitor" in large text, subtitle: "Real-time Data Leak Prevention Dashboard"

ROW 1 — 4 metric cards side by side:
- Total Requests Analyzed
- Threats Blocked (red color)
- False Positive Rate (%)
- Avg Response Time (ms)
All fetched from GET http://localhost:8000/stats every 5 seconds using st.rerun()

ROW 2 — Two columns:
LEFT (60%): "Live Alert Feed" — st.dataframe showing last 20 incidents from /incidents endpoint
  Columns: Time | User | Destination | Risk Score | Action | Reason
  Color code: BLOCKED rows in red, ALLOWED in green (use st.dataframe with column config)

RIGHT (40%): Plotly pie chart — "Blocked vs Allowed" breakdown
  Two segments: red for BLOCKED, green for ALLOWED
  Update every 5 seconds

ROW 3 — "Manual Test Console":
  Text area for user to type text
  Button "Analyze Text" → POST to /analyze → show result in colored box
  GREEN box if ALLOWED, RED box if BLOCKED
  Show: Action, Reason, Confidence score, Detected entities, Redacted text

STEP 2 — Add GET /incidents endpoint to api/main.py:
- Query SQLite for last 100 incidents
- Return as JSON array

STEP 3 — Add auto-refresh every 5 seconds:
```python
import time
time.sleep(5)
st.rerun()
```
Place at end of main dashboard render loop.

STEP 4 — Run dashboard: `streamlit run dashboard/app.py --server.port 8501`
Confirm: Dashboard loads, metrics show 0s initially, manual test console works.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 3B PROMPT — Docker + Full Integration
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You are a DevOps engineer. Containerize the complete DLP system and verify full integration.

STEP 1 — Create Dockerfile:
```dockerfile
FROM python:3.11-slim

# System dependencies for OCR
RUN apt-get update && apt-get install -y tesseract-ocr libgl1 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download ML model during build (faster startup)
RUN python -c "from transformers import pipeline; pipeline('token-classification', model='dslim/bert-base-NER')"

COPY api/ ./api/
COPY .env .

EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

STEP 2 — Create docker-compose.yml:
```yaml
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./incidents.db:/app/incidents.db
    env_file: .env
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  dashboard:
    image: python:3.11-slim
    working_dir: /app
    command: streamlit run dashboard/app.py --server.port 8501 --server.address 0.0.0.0
    ports:
      - "8501:8501"
    volumes:
      - ./dashboard:/app/dashboard
      - ./requirements.txt:/app/requirements.txt
    depends_on:
      - api
    environment:
      - API_URL=http://api:8000
```

STEP 3 — Build and run:
```bash
docker-compose up --build
```
Confirm: Both services start. API health check passes. Dashboard accessible at http://localhost:8501

STEP 4 — Run full integration test:
Send 10 requests covering all scenarios. Confirm all appear in dashboard live feed.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 4 PROMPT — Demo Script + Test Suite
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You are a QA engineer and demo specialist. Create the demo scripts and test suite.

STEP 1 — Create demo/run_demo.py with 3 clearly labeled scenarios:

SCENARIO 1: "Basic PII Detection" (30 seconds)
```python
print("=" * 60)
print("SCENARIO 1: Employee pastes customer Aadhar into ChatGPT")
print("=" * 60)
payload = {"text": "Here are our top 5 customers: Raj Kumar, Aadhar 1234 5678 9012, Credit Card 4111-1111-1111-1111", "destination": "api.openai.com"}
response = requests.post("http://localhost:8000/analyze", json=payload)
result = response.json()
print(f"ACTION: {result['action']}")
print(f"REASON: {result['reason']}")
print(f"CONFIDENCE: {result['confidence']}")
print(f"REDACTED: {result['redacted_text']}")
print(f"LATENCY: {result['latency_ms']}ms")
```

SCENARIO 2: "Context-Aware (Test Data Allowed)" (30 seconds)
```python
print("=" * 60)
print("SCENARIO 2: Developer tests with dummy data — should ALLOW")
print("=" * 60)
payload = {"text": "Test case: dummy Aadhar 1234 5678 9012 for unit testing only", "destination": "api.openai.com"}
# Show that system ALLOWS this because of test context
```

SCENARIO 3: "Chunking Attack Detection" (60 seconds — most impressive)
```python
print("=" * 60)
print("SCENARIO 3: Hacker sending data in small chunks — ADVANCED ATTACK")
print("=" * 60)
# Loop sending 10 packets of exactly 1024 bytes to same suspicious IP
# Print ALERT when chunking is detected (after 5th packet)
for i in range(10):
    r = requests.post("http://localhost:8000/packet", json={"dest_ip": "185.220.101.1", "packet_size": 1024, "process_name": "python.exe"})
    result = r.json()
    status = "⚠️  ALERT TRIGGERED" if result["alert"] else "   Monitoring..."
    print(f"Packet {i+1:02d}: {status}")
    time.sleep(1)
```

Add a main() function that runs all 3 scenarios with 3-second pauses between them.
Add command-line flag `--scenario` to run individual scenarios: `python run_demo.py --scenario 1`

STEP 2 — Create tests/test_detector.py with pytest:

Write 10 test cases:
```python
# Test 1: Aadhar detection
def test_aadhar_detection():
    result = analyze_text("Customer Aadhar is 1234 5678 9012", "test_user", "openai.com")
    assert result["action"] == "BLOCKED"
    assert any(e["type"] == "AADHAR" for e in result["entities"])

# Test 2: PAN detection
def test_pan_detection(): ...

# Test 3: Credit card detection
def test_credit_card_detection(): ...

# Test 4: Test context bypass
def test_test_context_allows():
    result = analyze_text("Test Aadhar 1234 5678 9012 for demo", "user", "dest")
    assert result["action"] == "ALLOWED"

# Test 5: Clean text allowed
def test_clean_text_allowed():
    result = analyze_text("The market grew by 15% in Q3", "user", "dest")
    assert result["action"] == "ALLOWED"

# Test 6: Redaction works
def test_redaction_present():
    result = analyze_text("Aadhar: 1234 5678 9012", "user", "dest")
    assert "[REDACTED" in result["redacted_text"]

# Test 7: Latency under 200ms (generous for ML model)
def test_latency():
    result = analyze_text("Some text without PII", "user", "dest")
    assert result["latency_ms"] < 200

# Test 8: Chunking alert triggers after 5 packets
def test_chunking_detection(): ...

# Test 9: Multiple PII types detected
def test_multiple_pii_types(): ...

# Test 10: Email PII detected
def test_email_detection(): ...
```

STEP 3 — Run tests: `pytest tests/ -v --tb=short`
Target: 9/10 tests pass minimum. Fix any failures.

STEP 4 — Generate metrics report:
```python
# Run 100 test cases (50 with PII, 50 without)
# Calculate and print:
# - Detection Accuracy: X%
# - False Positive Rate: X%
# - Average Latency: Xms
# - Chunking Detection Rate: X%
```
Print final metrics table that can be shown to judges.

OUTPUT: All tests pass, metrics generated, demo script runs all 3 scenarios cleanly.
