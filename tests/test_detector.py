import pytest
import os
import time
from api.detector import (
    detect_pii_regex, is_test_context, redact_text, analyze_text, detect_pii_ml, extract_text_from_file
)
from api.chunking import ChunkingDetector
from fastapi.testclient import TestClient
from api.main import app

# Prepare a client mapping to memory DB
os.environ["DB_PATH"] = ":memory:" 
client = TestClient(app)

def test_01_pii_regex_detection():
    res = detect_pii_regex("My PAN card is ABCDE1234F.")
    assert len(res) == 1
    assert res[0]["type"] == "PAN"
    
def test_02_test_context_detection():
    assert is_test_context("This is a dummy test text") is True
    assert is_test_context("Official bank document") is False

def test_03_redaction_format():
    entities = [{"type": "PAN", "start": 9, "end": 19, "value": "ABCDE1234F"}]
    redacted = redact_text("Here is: ABCDE1234F attached.", entities)
    assert redacted == "Here is: [PAN-REDACTED] attached."

def test_04_api_response_schema():
    res = client.post("/analyze", json={"text": "Clean payload without any PII."})
    assert res.status_code == 200
    data = res.json()
    assert "action" in data
    assert "reason" in data
    assert "latency_ms" in data
    assert "redacted_text" in data
    # Note: risk_score is internal to the engine and NOT part of AnalyzeResponse schema
    assert "entities" in data

def test_05_latency_under_200ms():
    payload = {"text": "Simple test payload without complex structure."}
    # Initial request to warm up the ML cache if lazy loaded
    client.post("/analyze", json=payload)
    
    start = time.time()
    res = client.post("/analyze", json=payload)
    total_time = (time.time() - start) * 1000
    # The actual latency_ms reported by the core engine should be extremely fast (regex primarily)
    engine_latency = res.json()['latency_ms']
    assert engine_latency < 200

def test_06_chunking_detection():
    detector = ChunkingDetector()
    # Sending 4 packets
    for _ in range(4):
        res = detector.analyze_packet("10.0.0.1", 1024)
        assert res["is_attack"] is False
    
    # 5th identical packet triggers
    res = detector.analyze_packet("10.0.0.1", 1024)
    assert res["is_attack"] is True

def test_07_file_extraction():
    text = extract_text_from_file(b"This is a server log dump", "test_file.txt")
    assert "server log" in text

def test_08_false_positive_rate():
    # Should not flag arbitrary words
    text = "She purchased an apple and 7 oranges today at roughly 5 PM."
    res = detect_pii_regex(text)
    assert len(res) == 0

def test_09_ml_detection_triggering():
    # Just asserting it executes without crashing and returns list mapping
    from api.detector import load_ml_model, ner_pipeline
    res = detect_pii_ml("John Doe lives in New York City.")
    assert isinstance(res, list)

def test_10_e2e_analyze_text():
    # Test orchestrator logic directly
    # Use an email without 'test'/'demo'/'dummy'/'sample' to avoid test-context bypass
    res = analyze_text("Please send the report to john.smith@enterprise.com immediately.")
    assert res["action"] == "BLOCKED"
    assert "john.smith@enterprise.com" not in res["redacted_text"]
    assert "[EMAIL-REDACTED]" in res["redacted_text"]
