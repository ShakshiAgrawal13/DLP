import requests
import sys

BASE = "http://localhost:8000"

def sep(title):
    print(f"\n{'='*50}")
    print(f"  {title}")
    print("="*50)

def ok(msg):
    print(f"  [PASS] {msg}")

def fail(msg):
    print(f"  [FAIL] {msg}")

sep("1. Health Check")
r = requests.get(f"{BASE}/health")
if r.status_code == 200 and r.json().get("status") == "ok":
    ok(f"GET /health => {r.json()}")
else:
    fail(f"GET /health => {r.status_code} {r.text}")

sep("2. Stats Endpoint")
r = requests.get(f"{BASE}/stats")
if r.status_code == 200:
    ok(f"GET /stats => {r.json()}")
else:
    fail(f"GET /stats => {r.status_code} {r.text}")

sep("3. Incidents Endpoint")
r = requests.get(f"{BASE}/incidents")
if r.status_code == 200:
    ok(f"GET /incidents => {len(r.json())} incidents")
else:
    fail(f"GET /incidents => {r.status_code} {r.text}")

sep("4. Analyze - Safe Text (expect ALLOWED)")
r = requests.post(f"{BASE}/analyze", json={
    "text": "Hello world, nothing sensitive here.",
    "user_id": "test_user",
    "destination": "internal"
})
data = r.json()
if r.status_code == 200 and data["action"] == "ALLOWED":
    ok(f"Action: {data['action']} | Reason: {data['reason']}")
else:
    fail(f"Action: {data.get('action')} | Status: {r.status_code}")

sep("5. Analyze - Aadhar PII (expect BLOCKED)")
r = requests.post(f"{BASE}/analyze", json={
    "text": "Customer Aadhar: 4567 8901 2345",
    "user_id": "employee1",
    "destination": "external.api.com"
})
data = r.json()
if r.status_code == 200 and data["action"] == "BLOCKED":
    ok(f"Action: {data['action']} | Entities: {len(data['entities'])} | Redacted: {data['redacted_text']}")
else:
    fail(f"Action: {data.get('action')} | Status: {r.status_code}")

sep("6. Analyze - Email PII (expect BLOCKED)")
r = requests.post(f"{BASE}/analyze", json={
    "text": "Please send to john.doe@company.org the quarterly report.",
    "user_id": "emp2",
    "destination": "external"
})
data = r.json()
if r.status_code == 200 and data["action"] == "BLOCKED":
    ok(f"Action: {data['action']} | Redacted: {data['redacted_text']}")
else:
    fail(f"Action: {data.get('action')} | Status: {r.status_code}")

sep("7. Analyze - Test/Demo Context (expect ALLOWED)")
r = requests.post(f"{BASE}/analyze", json={
    "text": "This is a dummy test. Aadhar: 1234 5678 9012",
    "user_id": "qa",
    "destination": "staging"
})
data = r.json()
if r.status_code == 200 and data["action"] == "ALLOWED":
    ok(f"Action: {data['action']} (test context bypass working)")
else:
    fail(f"Action: {data.get('action')} | Status: {r.status_code}")

sep("8. Analyze - PAN Card (expect BLOCKED)")
r = requests.post(f"{BASE}/analyze", json={
    "text": "PAN card number is ABCDE1234F for this customer.",
    "user_id": "finance",
    "destination": "bank.api.com"
})
data = r.json()
if r.status_code == 200 and data["action"] == "BLOCKED":
    ok(f"Action: {data['action']} | Entities: {data['entities']}")
else:
    fail(f"Action: {data.get('action')} | Status: {r.status_code}")

sep("9. Chunking Attack Detection")
success_on_5th = False
for i in range(1, 7):
    r = requests.post(f"{BASE}/packet", json={"destination": "10.0.0.99", "size": 2048})
    d = r.json()
    flag = "ATTACK" if d["is_attack"] else "OK"
    print(f"   Packet {i}/6 => is_attack={d['is_attack']} [{flag}]")
    if i == 5 and d["is_attack"]:
        success_on_5th = True
if success_on_5th:
    ok("Chunking attack detected correctly at packet #5+")
else:
    fail("Chunking attack not detected as expected")

sep("10. Oversized Payload (expect 422)")
r = requests.post(f"{BASE}/analyze", json={"text": "A" * 15000})
if r.status_code == 422:
    ok(f"Status: {r.status_code} (Unprocessable Entity - validation working)")
else:
    fail(f"Status: {r.status_code} (expected 422)")

sep("11. Final Stats (after all requests)")
r = requests.get(f"{BASE}/stats")
if r.status_code == 200:
    ok(f"Stats: {r.json()}")
else:
    fail(f"Stats failed: {r.status_code}")

print("\nAll feature tests completed.")
