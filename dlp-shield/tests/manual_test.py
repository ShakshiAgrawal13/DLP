import requests
import sys

API_URL = "http://localhost:8000"

def test_manual_health():
    print("Testing /health ...", end=" ")
    try:
        r = requests.get(f"{API_URL}/health")
        if r.status_code == 200:
            print("OK")
        else:
            print(f"FAILED ({r.status_code})")
    except Exception as e:
        print(f"ERROR: {e}")
        return False
    return True

def test_manual_analyze():
    print("Testing /analyze with standard payload...", end=" ")
    payload = {
        "text": "Please verify this text string securely.",
        "user_id": "security_auditor",
        "destination": "internal-audit"
    }
    try:
        r = requests.post(f"{API_URL}/analyze", json=payload)
        if r.status_code == 200:
            print(f"OK. Response action: {r.json()['action']}")
        else:
            print(f"FAILED ({r.status_code}) - {r.text}")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    print("---------------------------------")
    print("Running manual test model checks")
    print("---------------------------------")
    # If the health check fails, the local server is probably not running, advise the user.
    if test_manual_health():
        test_manual_analyze()
        print("Manual verification complete. Ensure to test edge cases via UI/Swagger at /docs when available.")
    else:
        print("Failed to reach server. Please run `uvicorn api.main:app --reload` first.")
