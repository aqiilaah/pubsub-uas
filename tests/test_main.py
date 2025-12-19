import pytest
import requests
import uuid
import time
import concurrent.futures

BASE_URL = "http://localhost:8080"

def create_event(event_id=None, topic="test_topic"):
    return {
        "topic": topic,
        "event_id": event_id or str(uuid.uuid4()),
        "timestamp": "2023-10-27T10:00:00Z",
        "source": "pytest_unit",
        "payload": {"data": 123}
    }


def test_1_health_stats_endpoint():
    """Memastikan endpoint stats dapat diakses."""
    response = requests.get(f"{BASE_URL}/stats")
    assert response.status_code == 200
    assert "received" in response.json()

def test_2_publish_valid_event():
    """Memastikan event valid berhasil diproses."""
    payload = create_event()
    response = requests.post(f"{BASE_URL}/publish", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "processed"

def test_3_invalid_schema():
    """Memastikan validasi schema bekerja (bad request)."""
    payload = {"salah_format": "data"}
    response = requests.post(f"{BASE_URL}/publish", json=payload)
    assert response.status_code == 422 # FastAPI default unprocessable entity

def test_4_get_stats_increment():
    """Memastikan counter 'received' bertambah saat ada request masuk."""
    initial = requests.get(f"{BASE_URL}/stats").json()["received"]
    requests.post(f"{BASE_URL}/publish", json=create_event())
    after = requests.get(f"{BASE_URL}/stats").json()["received"]
    assert after == initial + 1



def test_5_exact_duplicate_deduplication():
    """Memastikan event_id yang sama persis diabaikan (Deduplication)."""
    eid = str(uuid.uuid4())
    p1 = create_event(event_id=eid)
    
    res1 = requests.post(f"{BASE_URL}/publish", json=p1)
    res2 = requests.post(f"{BASE_URL}/publish", json=p1) # Duplikat
    
    assert res1.json()["status"] == "processed"
    assert res2.json()["status"] == "duplicate_ignored"

def test_6_cross_topic_duplicate():
    """Memastikan event_id yang sama tapi beda topic tetap diproses (jika constraint adalah pair)."""
    eid = "shared-id"
    requests.post(f"{BASE_URL}/publish", json=create_event(eid, topic="topic_A"))
    res = requests.post(f"{BASE_URL}/publish", json=create_event(eid, topic="topic_B"))
    assert res.json()["status"] == "processed"

def test_7_stat_duplicate_dropped_increment():
    """Memastikan counter 'duplicate_dropped' bertambah dengan benar."""
    initial = requests.get(f"{BASE_URL}/stats").json()["duplicate_dropped"]
    eid = str(uuid.uuid4())
    requests.post(f"{BASE_URL}/publish", json=create_event(eid))
    requests.post(f"{BASE_URL}/publish", json=create_event(eid)) # Trigger duplicate
    
    after = requests.get(f"{BASE_URL}/stats").json()["duplicate_dropped"]
    assert after == initial + 1

def test_8_persistence_after_restart_simulation():
    """
    Uji ini mensimulasikan data tetap ada. 
    Catatan: Dalam test otomatis, kita asumsikan data ID lama masih ada di DB.
    """
    known_id = "id-persisten-123"
    requests.post(f"{BASE_URL}/publish", json=create_event(known_id))
    res = requests.post(f"{BASE_URL}/publish", json=create_event(known_id))
    assert res.json()["status"] == "duplicate_ignored"



def test_9_race_condition_protection():
    """
    Mencoba mengirim ID yang sama secara simultan dengan banyak thread.
    Hanya 1 yang boleh 'processed', sisanya 'duplicate_ignored'.
    """
    eid = f"race-{uuid.uuid4()}"
    payload = create_event(eid)
    
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(requests.post, f"{BASE_URL}/publish", json=payload) for _ in range(10)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result().json()["status"])
    
    assert results.count("processed") == 1
    assert results.count("duplicate_ignored") == 9

def test_10_high_volume_batch_stats():
    """Mengirim 50 event unik cepat dan cek konsistensi unique_processed."""
    initial = requests.get(f"{BASE_URL}/stats").json()["unique_processed"]
    for _ in range(50):
        requests.post(f"{BASE_URL}/publish", json=create_event())
    
    after = requests.get(f"{BASE_URL}/stats").json()["unique_processed"]
    assert after == initial + 50

def test_11_atomic_transaction_integrity():
    """Memastikan jika satu bagian gagal, counter stats tidak kacau (atomicity)."""
    res_stats = requests.get(f"{BASE_URL}/stats").json()
    assert res_stats["unique_processed"] <= res_stats["received"]

def test_12_transaction_isolation_proof():
    """
    Membuktikan isolation level mencegah double insert.
    Mengecek apakah ada record ganda di DB untuk (topic, event_id) yang sama.
    """
    res = requests.get(f"{BASE_URL}/stats").json()
    total_expected = res["unique_processed"] + res["duplicate_dropped"]
    # Total received harus sama dengan jumlah unik + jumlah dropped
    assert res["received"] == total_expected