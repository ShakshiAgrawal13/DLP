import re
import os
import time
import io
from typing import List, Dict, Any, Tuple
from transformers import pipeline
from dotenv import load_dotenv
import pytesseract
from PIL import Image
import fitz
import docx

load_dotenv()
tesseract_path = os.getenv("TESSERACT_PATH")
if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path

MODEL_NAME = os.getenv("MODEL_NAME", "dslim/bert-base-NER")

# Global variables for model caching
ner_pipeline = None

# Regex patterns for various PII types
REGEX_PATTERNS = {
    "AADHAR": r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b",
    "PAN": r"\b[A-Z]{5}\d{4}[A-Z]{1}\b",
    "VOTER_ID": r"\b[A-Z]{3}\d{7}\b",
    "PASSPORT": r"\b[A-PR-WYa-pr-wy][1-9]\d\s?\d{4}[1-9]\b",
    "PHONE_IN": r"\b(?:\+91[-.\s]?)?[6-9]\d{9}\b",
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    "CREDIT_CARD": r"\b(?:\d[ -]*?){13,16}\b",
    "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
}

def load_ml_model():
    """Lazily load the ML model to save memory until first use"""
    global ner_pipeline
    if ner_pipeline is None:
        try:
            ner_pipeline = pipeline("ner", model=MODEL_NAME, aggregation_strategy="simple")
        except Exception as e:
            print(f"Error loading NER model: {e}")
            ner_pipeline = None

def detect_pii_regex(text: str) -> List[Dict[str, Any]]:
    entities = []
    for pii_type, pattern in REGEX_PATTERNS.items():
        for match in re.finditer(pattern, text):
            entities.append({
                "type": pii_type,
                "value": match.group(),
                "start": match.start(),
                "end": match.end(),
                "confidence": 1.0 # High confidence for explicit regex matches
            })
    return entities

def is_test_context(text: str) -> bool:
    test_keywords = r"\b(test|demo|dummy|sample)\b"
    return bool(re.search(test_keywords, text, re.IGNORECASE))

def detect_pii_ml(text: str) -> List[Dict[str, Any]]:
    load_ml_model()
    entities = []
    if ner_pipeline:
        try:
            results = ner_pipeline(text)
            for res in results:
                entity_group = res.get("entity_group", res.get("entity", "UNKNOWN"))
                # Filter out low confidence detections and non-sensitive tags if necessary
                if res["score"] > 0.85:
                    entities.append({
                        "type": entity_group,
                        "value": res["word"],
                        "start": res["start"],
                        "end": res["end"],
                        "confidence": float(res["score"])
                    })
        except Exception as e:
            print(f"ML detection failed: {e}")
    return entities

def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    ext = filename.lower().split('.')[-1]
    
    if ext in ['png', 'jpg', 'jpeg']:
        try:
            image = Image.open(io.BytesIO(file_bytes))
            return pytesseract.image_to_string(image)
        except Exception as e:
            print(f"OCR Error: {e}")
            return ""
            
    elif ext == 'pdf':
        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            text = ""
            for page in doc:
                text += page.get_text()
            return text
        except Exception as e:
            print(f"PDF Parsing Error: {e}")
            return ""
            
    elif ext == 'docx':
        try:
            doc = docx.Document(io.BytesIO(file_bytes))
            return '\n'.join([paragraph.text for paragraph in doc.paragraphs])
        except Exception as e:
            print(f"DOCX Parsing Error: {e}")
            return ""
            
    elif ext in ['txt', 'csv']:
        return file_bytes.decode('utf-8', errors='ignore')
        
    return ""  # Unsupported type

def redact_text(text: str, entities: List[Dict[str, Any]]) -> str:
    # Sort entities by start index descending to avoid shifting indices during redaction
    sorted_entities = sorted(entities, key=lambda x: x["start"], reverse=True)
    redacted = text
    for ent in sorted_entities:
        start = ent["start"]
        end = ent["end"]
        label = f"[{ent['type']}-REDACTED]"
        redacted = redacted[:start] + label + redacted[end:]
    return redacted

def analyze_text(text: str) -> Dict[str, Any]:
    start_time = time.time()
    
    # Run detections
    regex_entities = detect_pii_regex(text)
    ml_entities = detect_pii_ml(text)
    
    # Combine entities and resolve overlaps (simplified: just combine them for now)
    all_entities = regex_entities + ml_entities
    
    has_test_context = is_test_context(text)
    redacted = redact_text(text, all_entities)
    
    # Determine action and risk score
    risk_score = 0.0
    action = "ALLOWED"
    reason = "No sensitive data detected."
    
    if all_entities:
        risk_score = min(1.0, len(all_entities) * 0.2)
        if has_test_context:
            action = "ALLOWED"
            reason = "Sensitive data detected but running in test context."
            risk_score = risk_score * 0.5 
        else:
            action = "BLOCKED"
            reason = f"Blocked: {len(all_entities)} sensitive data entities detected."
            risk_score = 1.0

    latency_ms = (time.time() - start_time) * 1000.0

    return {
        "action": action,
        "reason": reason,
        "confidence": 1.0 if not all_entities else max([e["confidence"] for e in all_entities]),
        "entities": all_entities,
        "redacted_text": redacted,
        "latency_ms": latency_ms,
        "risk_score": risk_score
    }
