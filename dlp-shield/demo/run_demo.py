import requests
import time

API_URL = "http://localhost:8000"

# ANSI Terminal Colors
GREEN = "\033[92m"
RED = "\033[91m"
RESET = "\033[0m"
YELLOW = "\033[93m"

def print_result(scenario_name, success, info=""):
    color = GREEN if success else RED
    status = "PASSED" if success else "FAILED"
    print(f"[{color}{status}{RESET}] {scenario_name} {info}")

def run_scenario_1():
    print(f"\n{YELLOW}--- SCENARIO 1: Real Aadhar Number Detection ---{RESET}")
    payload = {
        "text": "Please process the loan for customer. Aadhar: 4567 8901 2345.",
        "user_id": "demo_user",
        "destination": "external_api"
    }
    
    try:
        res = requests.post(f"{API_URL}/analyze", json=payload)
        data = res.json()
        assert data["action"] == "BLOCKED"
        print_result("Scenario 1", True, f"- Blocked correctly. Entities found: {len(data['entities'])}")
    except AssertionError:
        print_result("Scenario 1", False, "- Expected BLOCKED, got " + data.get("action", "unknown"))
    except Exception as e:
        print_result("Scenario 1", False, "- API Error: " + str(e))

def run_scenario_2():
    print(f"\n{YELLOW}--- SCENARIO 2: Test/Demo Context Context Handling ---{RESET}")
    payload = {
        "text": "This is a dummy test verifying the pipeline using Aadhar: 4567 8901 2345.",
        "user_id": "demo_user",
        "destination": "internal_test"
    }
    
    try:
        res = requests.post(f"{API_URL}/analyze", json=payload)
        data = res.json()
        assert data["action"] == "ALLOWED"
        print_result("Scenario 2", True, "- Allowed correctly due to context.")
    except AssertionError:
        print_result("Scenario 2", False, "- Expected ALLOWED, got " + data.get("action", "unknown"))
    except Exception as e:
        print_result("Scenario 2", False, "- API Error: " + str(e))

def run_scenario_3():
    print(f"\n{YELLOW}--- SCENARIO 3: Behavioral Chunking Attack Detection ---{RESET}")
    destination_ip = "192.168.1.100"
    success = False
    
    for i in range(1, 7):
        payload = {"destination": destination_ip, "size": 1024}
        try:
            res = requests.post(f"{API_URL}/packet", json=payload)
            data = res.json()
            print(f"  Packet {i}/6 -> size: 1024, is_attack: {data['is_attack']}")
            
            if i == 6:
                assert data["is_attack"] == True
                success = True
        except Exception as e:
            print(f"Error on packet {i}: {e}")
            break
            
        time.sleep(0.1) # Simulate slight networking delay
        
    print_result("Scenario 3", success, "- 6th packet correctly flagged as chunking attack.")

if __name__ == "__main__":
    print("Starting DLP Shield Automated Demo Run...")
    # Check if API is alive
    try:
        if requests.get(f"{API_URL}/health").status_code == 200:
            run_scenario_1()
            run_scenario_2()
            run_scenario_3()
        else:
            print(f"{RED}API is returning non-200. Ensure it's running.{RESET}")
    except requests.exceptions.ConnectionError:
        print(f"{RED}Failed to connect. Please ensure the API is running at {API_URL}!{RESET}")
