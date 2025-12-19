from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
from database import get_db_connection, init_db
from psycopg2.extras import RealDictCursor
import json

app = FastAPI()

class Event(BaseModel):
    topic: str
    event_id: str
    timestamp: str
    source: str
    payload: dict

@app.on_event("startup")
def startup():
    init_db()

@app.post("/publish")
async def publish_event(event: Event):
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Transaksi dimulai di sini
        # Update counter received
        cur.execute("UPDATE stats SET count = count + 1 WHERE key = 'received'")
        
        # INSERT ON CONFLICT (Deduplication Kuat & Idempotency)
        # Isolation Level Default: Read Committed (mencegah lost update pada row level)
        cur.execute("""
            INSERT INTO events (topic, event_id, source, timestamp, payload)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (topic, event_id) DO NOTHING
            RETURNING id;
        """, (event.topic, event.event_id, event.source, event.timestamp, json.dumps(event.payload)))
        
        result = cur.fetchone()
        
        if result:
            cur.execute("UPDATE stats SET count = count + 1 WHERE key = 'unique_processed'")
            status = "processed"
        else:
            cur.execute("UPDATE stats SET count = count + 1 WHERE key = 'duplicate_dropped'")
            status = "duplicate_ignored"
        
        conn.commit() # Selesaikan transaksi secara atomik
        return {"status": status, "event_id": event.event_id}
    
    except Exception as e:
        conn.rollback() # Batalkan jika ada error
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()

@app.get("/stats")
async def get_stats():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT key, count FROM stats")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return {row['key']: row['count'] for row in rows}


@app.get("/events")
async def get_events(limit: int = 100):
    """
    Mengambil daftar event yang tersimpan di database.
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        # Ganti 'events' dengan nama tabel kamu jika berbeda
        cur.execute("SELECT * FROM events ORDER BY created_at DESC LIMIT %s", (limit,))
        events = cur.fetchall()
        cur.close()
        conn.close()
        return events
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))