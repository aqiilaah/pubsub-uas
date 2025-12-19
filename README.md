# Pub-Sub Log Aggregator Multi-service

## Deskripsi

Proyek ini adalah sistem **Pub-Sub Log Aggregator** berbasis Python (FastAPI) yang dirancang untuk menangani pengiriman log/event dalam skala besar secara asinkron. Sistem ini dilengkapi dengan fitur **Deduplication** persisten dan **Idempotent Consumer** menggunakan PostgreSQL untuk menjamin konsistensi data dan mencegah pemrosesan event ganda di lingkungan multi-worker.

Sistem berjalan sepenuhnya di atas **Docker Compose** dengan isolasi jaringan lokal, serta menggunakan *named volumes* untuk memastikan data tetap persisten meskipun container dihentikan.

---

## Arsitektur Sistem

Sistem terdiri dari beberapa komponen utama yang saling terhubung melalui jaringan internal Docker Compose:

* **Publisher Service**: Mengirim event/log ke Aggregator secara paralel.
* **Aggregator Service**: Bertindak sebagai consumer yang memproses event, melakukan deduplikasi, dan menyimpan data.
* **PostgreSQL Storage**: Menyimpan event unik serta menjadi sumber kebenaran (*source of truth*).

Mekanisme deduplikasi dilakukan menggunakan *composite unique constraint* pada kolom `topic` dan `event_id`.

---

## Skema Event & Asumsi

### Skema Event

Setiap event dikirim dalam format JSON berikut:

```json
{
  "topic": "string",
  "event_id": "string-unik",
  "timestamp": "ISO8601",
  "source": "string",
  "payload": {
    "key": "value"
  }
}
```

### Asumsi Sistem

* Kombinasi `topic` dan `event_id` bersifat unik.
* Event yang sama dapat dikirim lebih dari sekali (retry / concurrency).
* Database menggunakan PostgreSQL dengan isolation level **Read Committed**.
* Deduplication ditangani di sisi database menggunakan mekanisme UPSERT.

---

## Cara Build & Menjalankan Sistem

### Menjalankan dengan Docker Compose (Direkomendasikan)


```bash
# Clone repositori
git clone <github.com/aqiilaah/pubsub-uas>
cd pubsub-uas

# Build dan jalankan semua service
docker compose up --build
```

Saat dijalankan:

* Database akan otomatis diinisialisasi
* Aggregator siap menerima request
* Publisher akan mensimulasikan pengiriman ±20.000 event

---

## Endpoints API

Aggregator dapat diakses melalui port `8080`.

### Daftar Endpoint

* **POST `/publish`**
  Menerima satu event log.
  Response:

  * `processed` → event baru
  * `duplicate_ignored` → event duplikat

* **GET `/stats`**
  Menampilkan statistik pemrosesan event:

  * total received
  * unique processed
  * duplicate dropped

* **GET `/events`**
  Mengambil daftar event unik yang tersimpan di database.

* **GET `/docs`**
  Dokumentasi API interaktif (Swagger UI).

---

## Cara Pengujian

### Pengujian Otomatis (Pytest)

Pengujian mencakup:

* Idempotency
* Deduplication
* Concurrency handling
* Persistensi data

Langkah menjalankan test:

```bash
pip install -r aggregator/requirements.txt
pip install pytest requests

# Pastikan container PostgreSQL berjalan
pytest tests/test_main.py -v
```

---

## Teknologi yang Digunakan

* **Backend**: Python 3.11, FastAPI
* **Database**: PostgreSQL 16
* **Containerization**: Docker & Docker Compose
* **Concurrency Control**: Optimistic Concurrency (UPSERT)
* **Testing**: Pytest (integration testing)

---

## Demo & Dokumentasi Tambahan

Video demo yang menampilkan:

* Arsitektur sistem
* Simulasi event paralel
* Bukti idempotency dan deduplication
* Persistensi data setelah restart container

📺 **Link Video Demo**: 
