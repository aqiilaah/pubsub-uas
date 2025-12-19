import requests
import time
import uuid
import random

TARGET_URL = "http://aggregator:8000/publish"

def send_events():
    print("Publisher started. Waiting for aggregator...")
    time.sleep(5) # Tunggu aggregator siap
    
    # Kumpulan ID unik agar kita bisa kirim ulang (duplikat)
    unique_ids = [str(uuid.uuid4()) for _ in range(5000)]
    
    total_sent = 0
    while total_sent < 20000:
        # 40% kemungkinan ambil ID lama (duplikat)
        if random.random() < 0.4:
            event_id = random.choice(unique_ids)
        else:
            event_id = str(uuid.uuid4())
            unique_ids.append(event_id)
            
        payload = {
            "topic": "sensor_logs",
            "event_id": event_id,
            "timestamp": "2023-10-27T10:00:00Z",
            "source": "thermal_sensor_01",
            "payload": {"temp": random.randint(20, 30)}
        }
        
        try:
            requests.post(TARGET_URL, json=payload)
            total_sent += 1
            if total_sent % 1000 == 0:
                print(f"Sent {total_sent} events...")
        except:
            time.sleep(1)

if __name__ == "__main__":
    send_events()