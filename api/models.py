from pydantic import BaseModel, Field
from typing import Optional, List

class AnalyzeRequest(BaseModel):
    text: str = Field(..., max_length=10000)
    user_id: Optional[str] = Field("anonymous", max_length=100)
    destination: Optional[str] = Field("unknown", max_length=200)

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

class PacketRequest(BaseModel):
    destination: str
    size: int

class PacketResponse(BaseModel):
    is_attack: bool
    reason: str