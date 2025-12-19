import psycopg2
from psycopg2.extras import RealDictCursor
import os
import time

# Koneksi ke DB
def get_db_connection():
    while True:
        try:
            conn = psycopg2.connect(
                host=os.getenv('DB_HOST', 'storage'),
                database=os.getenv('DB_NAME', 'db'),
                user=os.getenv('DB_USER', 'userkila'),
                password=os.getenv('DB_PASS', 'passkila')
            )
            return conn
        except:
            time.sleep(2) # Tunggu DB siap

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    # Tabel utama dengan UNIQUE constraint pada topic & event_id
    cur.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id SERIAL PRIMARY KEY,
            topic TEXT NOT NULL,
            event_id TEXT NOT NULL,
            source TEXT,
            timestamp TIMESTAMP,
            payload JSONB,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(topic, event_id)
        );
    ''')
    # Tabel statistik (untuk mendemonstrasikan transaksi update)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS stats (
            key TEXT PRIMARY KEY,
            count INTEGER DEFAULT 0
        );
    ''')
    # Inisialisasi awal statistik
    for key in ['received', 'unique_processed', 'duplicate_dropped']:
        cur.execute("INSERT INTO stats (key, count) VALUES (%s, 0) ON CONFLICT DO NOTHING", (key,))
    
    conn.commit()
    cur.close()
    conn.close()