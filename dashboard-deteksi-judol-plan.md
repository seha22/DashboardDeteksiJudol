# Plan: Dashboard Deteksi & Pelaporan Judol + Hoaks

## Top-Level Overview

Membangun prototipe full-stack dashboard untuk deteksi konten judi online (judol) dan
hoaks, dalam konteks prioritas nasional Komdigi. Sistem menggunakan klasifikasi
rule-based yang transparan dan dapat diaudit — bukan black-box model. Seluruh data
bersifat sintetis. Auth menggunakan JWT dengan tiga role: Admin, Operator, Auditor.

**Stack:**
- Backend: Python 3.11 + FastAPI + SQLite (via SQLModel/SQLAlchemy)
- Frontend: React + Vite + Tailwind CSS + Recharts
- Auth: JWT (python-jose) + bcrypt password hashing
- Export: CSV (stdlib) + JSON

**Non-goals:**
- Bukan sistem produksi
- Tidak memproses data pribadi warga
- Tidak melakukan fetch URL secara otomatis (harus ada konfirmasi eksplisit user)
- Tidak menggunakan ML/AI model eksternal

**Urutan implementasi:**
1. Auth & User Management
2. Detection Engine (rule-based)
3. Scan API
4. Report & Export
5. Frontend
6. Audit Log

---

## Data Model

### Tabel: `users`
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | INTEGER PK | |
| username | TEXT UNIQUE | |
| hashed_password | TEXT | bcrypt |
| role | TEXT | admin / operator / auditor |
| created_at | DATETIME | |
| is_active | BOOLEAN | default true |

### Tabel: `scan_results`
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | INTEGER PK | |
| input_type | TEXT | text / url |
| raw_input | TEXT | teks atau URL mentah |
| classification | TEXT | judol / hoaks / clean / mixed |
| risk_score | INTEGER | 0–100 |
| signals | JSON | list of triggered rules |
| scan_mode | TEXT | string_only / fetch_confirmed |
| scanned_by | INTEGER FK users.id | |
| created_at | DATETIME | |

### Tabel: `audit_logs`
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | INTEGER PK | |
| user_id | INTEGER FK users.id | |
| action | TEXT | login, scan, export, delete, role_change |
| target_id | INTEGER | nullable, id resource yang diakses |
| detail | JSON | context tambahan |
| created_at | DATETIME | |

---

## Sub-Tasks

---

### Sub-Task 1 — Auth & User Management

**Status:** [ ] pending

**Intent:**
Menyiapkan fondasi keamanan: registrasi (admin-only), login dengan JWT, role enforcement,
dan dependency injection untuk route protection. Semua endpoint lain bergantung pada ini.

**Expected Outcomes:**
- `POST /auth/login` mengembalikan JWT token
- Route protection via `Depends(require_role([...]))` bekerja
- Tiga role (admin, operator, auditor) diverifikasi di level middleware
- Password di-hash dengan bcrypt, tidak pernah disimpan plain-text
- Seed script membuat user admin default + user sintetis tiap role
- Unit test: login berhasil, login gagal, token expired, role mismatch

**Todo List:**
1. Inisialisasi project backend: `backend/` dengan `pyproject.toml` / `requirements.txt`
2. Setup SQLite database dengan SQLModel: file `backend/database.py`
3. Buat model `User` di `backend/models/user.py`
4. Buat `backend/auth/utils.py`: fungsi hash password, verify password, create/decode JWT
5. Buat `backend/auth/dependencies.py`: `get_current_user()`, `require_role()` dependency
6. Buat `backend/routers/auth.py`: endpoint `POST /auth/login`, `GET /auth/me`
7. Buat `backend/routers/users.py`: CRUD user (admin-only)
8. Buat `backend/seed.py`: seed 3 user sintetis (satu per role)
9. Buat `backend/main.py`: daftarkan semua router, CORS config
10. Tulis test `backend/tests/test_auth.py`

**Relevant Context:**
- `AGENTS.md`: semua input harus disanitasi, security first
- JWT secret harus dari environment variable, bukan hardcoded
- CORS harus di-scope ke localhost saja untuk prototipe

---

### Sub-Task 2 — Detection Engine

**Status:** [ ] pending

**Intent:**
Inti dari aplikasi ini: klasifikasi rule-based yang transparan. Engine harus menghasilkan
daftar "signals" yang menjelaskan *mengapa* sebuah konten diklasifikasikan, bukan hanya
skor akhir. Ini yang membuat sistem dapat diaudit.

**Expected Outcomes:**
- Modul `backend/detection/` dengan pemisahan bersih antara rules, classifier, dan scorer
- Daftar keyword judol sintetis (≥30 kata) dan hoaks (≥20 frasa) sebagai seed
- Setiap detection menghasilkan: `classification`, `risk_score`, `signals[]`
- Setiap signal memuat: `rule_name`, `matched_text`, `weight`
- Risk score adalah weighted sum dari signals, di-cap ke 0–100
- Fungsi khusus untuk analisis URL (string-only mode): cek domain pattern, path, query params
- Unit test mencakup: teks bersih, teks judol murni, teks hoaks murni, teks campuran, URL judol

**Todo List:**
1. Buat `backend/detection/keywords.py`: seed list judol (slot, togel, jackpot, dll.) dan hoaks
2. Buat `backend/detection/patterns.py`: regex untuk nomor kontak (+62xxx), URL shortener, domain pola judi
3. Buat `backend/detection/rules.py`: fungsi-fungsi individual rule (keyword_match, phone_pattern, url_domain, urgency_phrase, dll.)
4. Buat `backend/detection/scorer.py`: weighted sum logic, normalisasi ke 0–100, threshold classification
5. Buat `backend/detection/engine.py`: orchestrator — menerima `raw_input` + `input_type`, menjalankan semua rules, mengagregasi signals, mengembalikan `DetectionResult`
6. Buat `backend/detection/url_analyzer.py`: string-only URL analysis (parse domain, path tokens, query params)
7. Definisikan weight table: setiap rule punya bobot eksplisit yang terdokumentasi
8. Tulis test `backend/tests/test_detection.py` dengan minimal 10 fixture kasus

**Relevant Context:**
- `AGENTS.md`: prefer rule-based + regex yang transparan
- Weight table harus ada di kode sebagai dict berisi komentar, bukan angka magic
- URL fetch mode tidak diimplementasi di sub-task ini (itu di Sub-Task 3)

---

### Sub-Task 3 — Scan API

**Status:** [ ] pending

**Intent:**
Menghubungkan Detection Engine ke HTTP endpoint, dengan validasi input yang ketat,
throttling sederhana, dan mekanisme konfirmasi eksplisit untuk URL fetch mode.

**Expected Outcomes:**
- `POST /scan` menerima `{input_type, raw_input, fetch_confirmed?}` dan mengembalikan `DetectionResult` lengkap
- Input disanitasi sebelum masuk engine (strip HTML, limit panjang)
- Scan result disimpan ke tabel `scan_results`
- URL fetch mode hanya dieksekusi jika `fetch_confirmed: true` dikirim eksplisit
- Response menyertakan `signals` yang bisa dibaca manusia
- Rate limit sederhana per user (max N scan per menit) untuk prototipe
- `GET /scan/{id}` mengembalikan detail satu scan result
- Test: scan teks judol, scan URL string-only, scan URL fetch-confirmed, input terlalu panjang

**Todo List:**
1. Buat Pydantic schema `backend/schemas/scan.py`: `ScanRequest`, `ScanResponse`, `SignalItem`
2. Buat `backend/routers/scan.py`: endpoint POST /scan dengan auth dependency (operator+admin)
3. Implementasi input sanitization di `backend/utils/sanitize.py`: strip HTML tags, trim whitespace, enforce max length
4. Implementasi URL fetch mode (opsional) di `backend/detection/url_fetcher.py`: httpx + timeout ketat + domain blocklist
5. Tambahkan in-memory rate limiter sederhana di `backend/utils/rate_limiter.py`
6. Simpan hasil ke `scan_results` tabel setelah setiap scan
7. Tambahkan audit log entry untuk setiap scan action
8. Tulis test `backend/tests/test_scan_api.py`

**Relevant Context:**
- Fetch mode wajib hanya jalan jika `fetch_confirmed=true` — validasi di layer schema level
- Maksimal panjang input: 5000 karakter untuk teks, 2048 untuk URL
- Operator dan Admin bisa scan; Auditor hanya read-only

---

### Sub-Task 4 — Report & Export

**Status:** [ ] pending

**Intent:**
Menyediakan endpoint untuk listing, filtering, dan export scan results — yang akan
menjadi basis data yang ditampilkan di dashboard frontend.

**Expected Outcomes:**
- `GET /reports` dengan query params: filter by `classification`, `date_from`, `date_to`, `min_score`, `scanned_by`; pagination
- `GET /reports/{id}` mengembalikan detail lengkap termasuk signals
- `GET /reports/export?format=csv` dan `?format=json` — streaming response
- Export hanya tersedia untuk Operator dan Admin
- Test: filter kombinasi, export CSV, export JSON, pagination

**Todo List:**
1. Buat `backend/schemas/report.py`: `ReportListItem`, `ReportDetail`, `ReportFilter`
2. Buat `backend/routers/reports.py`: endpoint GET /reports dengan filter + pagination
3. Implementasi query builder untuk filter dinamis
4. Implementasi CSV export menggunakan Python stdlib `csv` module (tidak butuh library tambahan)
5. Implementasi JSON export dengan `json.dumps`
6. Pastikan Auditor bisa akses GET tapi tidak bisa export
7. Tulis test `backend/tests/test_reports.py`

**Relevant Context:**
- Export harus streaming (StreamingResponse di FastAPI) agar tidak memory-hog untuk data besar
- Field yang di-export: id, input_type, classification, risk_score, signals summary, created_at
- Jangan export raw_input secara penuh di CSV untuk menghindari inject formula (CSV injection)

---

### Sub-Task 5 — Frontend

**Status:** [ ] pending

**Intent:**
Membangun UI React yang fungsional: login, dashboard ringkasan, form scan, list laporan
dengan filter, dan detail hasil scan. Semua data dari API backend.

**Expected Outcomes:**
- Login page dengan form username/password, JWT disimpan di memory (bukan localStorage untuk keamanan)
- Dashboard home: ringkasan statistik (total scan, breakdown klasifikasi, chart tren harian) menggunakan Recharts
- Scan page: textarea/URL input, toggle URL fetch mode dengan konfirmasi dialog, tampil hasil + signals
- Reports page: tabel hasil scan, filter by classification/score/date, pagination, tombol export
- Role-based UI: Auditor tidak melihat tombol scan dan export
- Responsif, menggunakan Tailwind CSS

**Todo List:**
1. Inisialisasi project frontend: `frontend/` dengan Vite + React + TypeScript
2. Setup Tailwind CSS
3. Setup React Router untuk navigasi: `/login`, `/`, `/scan`, `/reports`, `/audit`
4. Buat `frontend/src/lib/api.ts`: axios/fetch wrapper dengan JWT header injection dan 401 handling
5. Buat `frontend/src/context/AuthContext.tsx`: store JWT + user info + role, tidak pakai localStorage
6. Buat halaman Login (`frontend/src/pages/Login.tsx`)
7. Buat komponen layout `frontend/src/components/Layout.tsx`: sidebar nav dengan role-based menu
8. Buat halaman Dashboard (`frontend/src/pages/Dashboard.tsx`): stats cards + Recharts bar/line chart
9. Buat halaman Scan (`frontend/src/pages/Scan.tsx`): form input, URL fetch confirmation dialog, hasil scan + signals list
10. Buat halaman Reports (`frontend/src/pages/Reports.tsx`): tabel, filter panel, pagination, export button
11. Buat komponen `RiskBadge`, `SignalList`, `ClassificationTag` yang reusable
12. Hubungkan semua halaman ke API endpoints dari Sub-Task 3 & 4

**Relevant Context:**
- JWT disimpan di React state / context, bukan localStorage / sessionStorage (XSS mitigation)
- Signals harus ditampilkan dengan bahasa yang dapat dibaca — bukan JSON mentah
- Recharts digunakan untuk: bar chart klasifikasi, line chart scan per hari

---

### Sub-Task 6 — Audit Log

**Status:** [ ] pending

**Intent:**
Melengkapi sistem dengan audit trail yang dapat ditelusuri — siapa melakukan apa dan kapan.
Penting untuk konteks pelaporan ke Komdigi.

**Expected Outcomes:**
- Semua aksi signifikan (login, scan, export, perubahan role) tercatat di tabel `audit_logs`
- `GET /audit` endpoint tersedia hanya untuk Admin dan Auditor
- Filter audit log by: user_id, action, date range
- Frontend Audit Log page menampilkan log yang bisa difilter
- Audit entries tidak bisa dihapus (append-only enforcement di level aplikasi)

**Todo List:**
1. Buat `backend/utils/audit.py`: fungsi `log_action(user_id, action, target_id, detail)` — dipanggil dari router lain
2. Buat `backend/routers/audit.py`: `GET /audit` dengan filter + pagination
3. Pastikan router scan, auth, dan export sudah memanggil `log_action` dengan benar
4. Buat `frontend/src/pages/AuditLog.tsx`: tabel audit log dengan filter, hanya visible untuk Admin & Auditor
5. Tulis test `backend/tests/test_audit.py`: verifikasi bahwa scan action menghasilkan audit entry

**Relevant Context:**
- `audit_logs` adalah append-only — tidak ada endpoint DELETE
- Detail field adalah JSON untuk fleksibilitas; frontend me-render sebagai key-value list
- Auditor bisa *baca* audit log tapi tidak bisa baca laporan scan penuh (sesuai role definition)

---

## Security Checklist (per Sub-Task)

| Area | Mitigasi |
|---|---|
| Input injection | Sanitasi di `sanitize.py` sebelum masuk engine |
| CSV injection | Escape leading `=`, `+`, `-`, `@` di export |
| SQL injection | Gunakan ORM query builder, tidak ada raw SQL string concat |
| JWT secret | Dari env var `JWT_SECRET_KEY`, tidak hardcoded |
| URL fetch | Hanya jika `fetch_confirmed=true`, timeout ketat, domain blocklist |
| CORS | Scope ke `localhost` saja di prototipe |
| Password | bcrypt, never logged, never returned in response |
| XSS | JWT di memory React, bukan localStorage |
| Rate limit | Per-user in-memory limiter di scan endpoint |
| Audit trail | Append-only, tidak ada DELETE endpoint |

---

## Struktur File Target

```
backend/
  main.py
  database.py
  seed.py
  requirements.txt
  auth/
    utils.py
    dependencies.py
  models/
    user.py
    scan.py
    audit.py
  schemas/
    scan.py
    report.py
    user.py
  routers/
    auth.py
    users.py
    scan.py
    reports.py
    audit.py
  detection/
    engine.py
    keywords.py
    patterns.py
    rules.py
    scorer.py
    url_analyzer.py
    url_fetcher.py
  utils/
    sanitize.py
    rate_limiter.py
    audit.py
  tests/
    test_auth.py
    test_detection.py
    test_scan_api.py
    test_reports.py
    test_audit.py

frontend/
  index.html
  vite.config.ts
  tailwind.config.js
  src/
    main.tsx
    App.tsx
    lib/
      api.ts
    context/
      AuthContext.tsx
    components/
      Layout.tsx
      RiskBadge.tsx
      SignalList.tsx
      ClassificationTag.tsx
    pages/
      Login.tsx
      Dashboard.tsx
      Scan.tsx
      Reports.tsx
      AuditLog.tsx
```
