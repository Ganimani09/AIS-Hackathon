import requests
import time
import json

BASE_URL = "http://localhost:8000/api"

def run_demo():
    print("--- Starting AI-Zavuch Live Fallback Demo ---")
    time.sleep(1)

    print("\n[Step 1] Initializing Database & Backend checks...")
    try:
        requests.get("http://localhost:8000/")
        print("Backend is running!")
    except Exception as e:
        print(f"Backend is not running. Please start 'python main.py'. Error: {e}")
        return

    print("\n[Step 2] Sending Attendance Report (L1 Action - Auto Execution)")
    attendance_payload = {
        "class_name": "7A",
        "text": "В 7А сегодня 25 человек, 2 болеют."
    }
    res = requests.post(f"{BASE_URL}/attendance/parse", json=attendance_payload)
    print("Response:", json.dumps(res.json(), indent=2, ensure_ascii=False))
    
    print("\n[Step 3] Sending Teacher Absence for Substitution (L2 Action - Needs Approval)")
    sub_payload = {"teacher_name": "Иванов И.И."}
    res = requests.post(f"{BASE_URL}/substitution/teacher-absent", json=sub_payload)
    print("Response:", json.dumps(res.json(), indent=2, ensure_ascii=False))

    print("\n[Step 4] Polling Approval Queue (Waiting for Director)")
    res = requests.get(f"{BASE_URL}/approval/pending")
    queue_data = res.json()
    print("Pending Approvals:", json.dumps(queue_data, indent=2, ensure_ascii=False))
    
    if queue_data.get("pending"):
        print("\n=> In the UI, the Director sees this and clicks 'Approve'.")
    
    print("\n--- Demo sequence finished ---")

if __name__ == "__main__":
    run_demo()
