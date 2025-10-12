# scripts/iot_simulator.py
import requests
import argparse
import random
import time
from datetime import datetime, timezone

def rand_patient_id(idx):
    return f"P{idx:03d}"

def send_event(url, api_key, payload):
    headers = {'Content-Type': 'application/json', 'X-API-KEY': api_key}
    res = requests.post(url, json=payload, headers=headers)
    print(res.status_code, res.text)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', required=True)
    parser.add_argument('--api-key', required=True)
    parser.add_argument('--count', type=int, default=10)
    args = parser.parse_args()

    for _ in range(args.count):
        p1 = rand_patient_id(random.randint(1, 12))
        p2 = rand_patient_id(random.randint(1, 12))
        if p1 == p2:
            p2 = rand_patient_id(random.randint(1, 24))

        payload = {
            "type": "contact",
            "patient_id": p1,
            "other_patient_id": p2,
            "location": random.choice(["Ward A","Ward B","Cafeteria","ER"]),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "duration_minutes": random.choice([2,5,10,20,40])
        }
        send_event(args.url, args.api_key, payload)
        time.sleep(0.2)

if __name__ == '__main__':
    main()
