import os
import pytest

# Set DB before importing FastAPI app to ensure it uses test DB environment
os.environ["DB_PATH"] = "./test_incidents.db"

from fastapi.testclient import TestClient
from api.main import app
from api import database
import sqlite3

# Test lifespan events
client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    # Setup
    database.init_db()
    yield
    # Teardown
    if os.path.exists("./test_incidents.db"):
        try:
            os.remove("./test_incidents.db")
        except PermissionError:
            pass # On windows, open connections might prevent removal, but it's test DB

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_analyze_endpoint_creation():
    payload = {
        "text": "This is a test with a lot of normal text to see if the system handles it well",
        "user_id": "test_user_id",
        "destination": "api.test.com"
    }
    response = client.post("/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "ALLOWED"
    assert data["reason"] == "No sensitive data detected."

    # Verify db was populated
    stats = database.get_stats()
    assert stats["total"] == 1
    recent = database.get_recent_incidents(1)
    assert len(recent) == 1
    assert recent[0]["user_id"] == "test_user_id"

def test_stats_endpoint():
    response = client.get("/stats")
    assert response.status_code == 200
    assert "total" in response.json()

def test_payload_too_large():
    payload = {
        "text": "A" * 15000, # Max is 10000
    }
    response = client.post("/analyze", json=payload)
    assert response.status_code == 422 # Unprocessable Entity
