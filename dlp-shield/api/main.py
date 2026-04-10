from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Any
from datetime import datetime, timezone
from .models import AnalyzeRequest, AnalyzeResponse, PacketRequest, PacketResponse
from . import database
from .detector import analyze_text, extract_text_from_file
from .chunking import ChunkingDetector

chunking_detector = ChunkingDetector()

# Load env variables
load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[Any, None]:
    # Initialize DB on startup
    database.init_db()
    yield

app = FastAPI(title="AI DLP Shield", lifespan=lifespan)


# Enable CORS for Streamlit
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.get("/stats")
async def get_stats_endpoint():
    from .database import get_stats
    return get_stats()

@app.get("/incidents")
async def get_incidents_endpoint():
    from .database import get_recent_incidents
    return get_recent_incidents()

@app.post("/packet", response_model=PacketResponse)
async def analyze_packet(request: PacketRequest):
    result = chunking_detector.analyze_packet(request.destination, request.size)
    return PacketResponse(
        is_attack=result["is_attack"],
        reason=result["reason"]
    )

@app.post("/analyze-file", response_model=AnalyzeResponse)
async def analyze_file_endpoint(file: UploadFile = File(...)):
    # Read file completely in memory
    file_bytes = await file.read()
    filename = file.filename
    
    # Extract text based on filetype
    extracted_text = extract_text_from_file(file_bytes, filename)
    
    # Run through the standard analyze engine
    result = analyze_text(extracted_text)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    database.save_incident(
        action=result["action"],
        reason=f"File: {filename} - {result['reason']}",
        risk_score=result["risk_score"],
        user_id="file-upload",
        destination="unknown",
        text_preview=extracted_text,
        timestamp=timestamp,
        latency_ms=result["latency_ms"]
    )
    
    return AnalyzeResponse(
        action=result["action"],
        reason=result["reason"],
        confidence=result["confidence"],
        entities=result["entities"],
        redacted_text=result["redacted_text"],
        latency_ms=result["latency_ms"],
        timestamp=timestamp
    )

@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest):
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    # Run the detection orchestrator
    result = analyze_text(request.text)
    
    database.save_incident(
        action=result["action"],
        reason=result["reason"],
        risk_score=result["risk_score"],
        user_id=request.user_id,
        destination=request.destination,
        text_preview=request.text,
        timestamp=timestamp,
        latency_ms=result["latency_ms"]
    )
    
    return AnalyzeResponse(
        action=result["action"],
        reason=result["reason"],
        confidence=result["confidence"],
        entities=result["entities"],
        redacted_text=result["redacted_text"],
        latency_ms=result["latency_ms"],
        timestamp=timestamp
    )
