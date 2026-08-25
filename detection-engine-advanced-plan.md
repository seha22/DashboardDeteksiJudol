# Detection Engine Advanced – Plan

## Top-Level Overview

Memperkuat mesin deteksi dan observabilitas dashboard berdasarkan 5 keputusan desain yang telah dikonfirmasi:

1. **Word-boundary matching** — ganti substring match flat dengan `\b` regex agar tidak match di tengah kata
2. **Keyword Management UI** — admin bisa tambah/edit/hapus keyword dari dashboard, disimpan di DB
3. **Sub-klasifikasi** — tambah `sub_category` field di signal untuk granularitas deteksi lebih tinggi
4. **`/stats` endpoint** — agregasi server-side yang akurat, gantikan kalkulasi frontend dari 100 record
5. **Feedback loop** — operator bisa tandai hasil scan benar/salah di Case Detail

Semua perubahan bersifat additive — tidak ada breaking change pada model data yang sudah ada, tidak ada migrasi destruktif.

---

## Sub-Task 1 — Word-Boundary Matching

**Status:** [x] done

### Intent
Saat ini `rule_judol_keywords` dan `rule_hoaks_keywords` menggunakan `kw in text` (substring biasa). Ini menyebabkan false positive — kata "slot" match di "absolut". Tambahkan `\b` word-boundary pada setiap keyword match.

### Expected Outcomes
- Keyword match hanya terjadi pada batas kata, bukan di dalam kata lain
- Test yang ada tetap hijau
- Tidak ada perubahan pada API response shape

### Todo List
1. Di `backend/detection/rules.py`, ganti logika `kw in text` dengan `re.search(r'\b' + re.escape(kw) + r'\b', text)` untuk `rule_judol_keywords` dan `rule_hoaks_keywords`
2. Import `re` di file tersebut
3. Kompilasi regex per keyword saat module load (bukan per-call) untuk performa — simpan sebagai dict `{kw: compiled_pattern}` di level modul
4. Jalankan test suite: `cd backend && python -m pytest`

### Relevant Context
- `backend/detection/rules.py` — fungsi `rule_judol_keywords`, `rule_hoaks_keywords`
- `backend/detection/keywords.py` — `JUDOL_KEYWORDS`, `HOAKS_KEYWORDS`
- `backend/tests/` — test yang sudah ada untuk engine

---

## Sub-Task 2 — Sub-Klasifikasi Signal

**Status:** [x] done

### Intent
Tambah field `sub_category` pada setiap signal dict untuk membedakan sub-tipe deteksi (misal `judol:afiliasi`, `hoaks:phishing`, `hoaks:kesehatan`). Ini memperkaya data tanpa mengubah klasifikasi utama.

### Expected Outcomes
- Setiap signal dict memiliki field `sub_category` (string, nullable/optional)
- Sub-kategori tampil di UI Case Detail di bawah setiap signal
- Tidak ada perubahan pada field `classification` utama di `ScanResult`

### Todo List
1. Di `backend/detection/keywords.py`, tambah field `"sub_category"` pada setiap entry keyword (contoh: `judol:afiliasi`, `judol:promosi`, `hoaks:phishing`, `hoaks:kesehatan`, `hoaks:politik`)
2. Di `backend/detection/patterns.py`, tambah field `sub_category` pada setiap `Pattern` NamedTuple
3. Di `backend/detection/rules.py`, propagate `sub_category` ke signal dict yang dihasilkan
4. Di `backend/detection/url_analyzer.py`, lakukan hal yang sama untuk signal dari URL analyzer
5. Di `backend/schemas/scan.py`, tambah `sub_category: Optional[str] = None` pada `SignalItem`
6. Di `frontend/src/components/SignalList.tsx`, tampilkan `sub_category` sebagai tag kecil di samping `rule_name`

### Relevant Context
- `backend/detection/keywords.py` — setiap entry dict keyword
- `backend/detection/patterns.py` — `Pattern` NamedTuple
- `backend/detection/rules.py` — konstruksi signal dict
- `backend/detection/url_analyzer.py` — konstruksi signal dict URL
- `backend/schemas/scan.py` — `SignalItem` schema
- `frontend/src/components/SignalList.tsx` — render sinyal di UI

---

## Sub-Task 3 — Keyword Management UI

**Status:** [ ] pending

### Intent
Izinkan admin menambah/edit/hapus keyword deteksi dari dashboard tanpa menyentuh kode. Keywords dari DB digabung dengan keywords hardcoded saat runtime.

### Expected Outcomes
- Tabel baru `custom_keywords` di SQLite
- Endpoint CRUD `/keywords/` (admin only)
- Halaman baru di frontend: "Kelola Keyword" (admin only)
- Engine membaca keywords dari DB + hardcoded saat `run_detection` dipanggil
- Audit log tercatat untuk setiap create/update/delete keyword

### Todo List
1. Buat `backend/models/keyword.py` — model `CustomKeyword` dengan field: `id`, `keyword`, `weight`, `category` (judol/hoaks), `sub_category`, `is_active`, `created_by`, `created_at`
2. Buat `backend/routers/keywords.py` — router dengan endpoint:
   - `GET /keywords/` — list semua keyword (semua role terautentikasi)
   - `POST /keywords/` — tambah keyword baru (admin only)
   - `PUT /keywords/{id}` — update (admin only)
   - `DELETE /keywords/{id}` — soft delete via `is_active=False` (admin only)
3. Register router di `backend/main.py`
4. Di `backend/detection/rules.py`, buat fungsi `get_all_keywords(session)` yang merge `JUDOL_KEYWORDS + HOAKS_KEYWORDS` (hardcoded) dengan records aktif dari `CustomKeyword` di DB
5. Update `run_detection` di `backend/detection/engine.py` untuk menerima `session` dan pass ke rules yang membutuhkan DB keywords
6. Update `backend/routers/scan.py` untuk pass `session` ke `run_detection`
7. Buat `frontend/src/pages/Keywords.tsx` — tabel keyword dengan tombol Tambah, Edit (inline), Hapus (admin only)
8. Tambah route `/keywords` di `frontend/src/App.tsx` (hanya tampil di nav untuk role admin)

### Relevant Context
- `backend/models/` — contoh model: `backend/models/scan.py`, `backend/models/comment.py`
- `backend/routers/` — contoh router dengan CRUD dan audit log
- `backend/auth/dependencies.py` — `require_role` untuk restrict admin-only
- `backend/detection/engine.py` — `run_detection` signature
- `frontend/src/App.tsx` — routing dan nav
- `frontend/src/context/AuthContext.tsx` — role check di frontend

---

## Sub-Task 4 — `/stats` Endpoint & Dashboard Fix

**Status:** [ ] pending

### Intent
Ganti kalkulasi statistik frontend (dari 100 record) dengan endpoint backend yang menghitung agregasi langsung dari seluruh database menggunakan SQL GROUP BY dan COUNT.

### Expected Outcomes
- Endpoint `GET /stats/` mengembalikan: total scan, breakdown per klasifikasi, rata-rata risk score, trend 7 hari (per hari per klasifikasi)
- Dashboard menampilkan angka yang akurat terlepas jumlah total record
- Tidak ada lagi fetch `page_size=100` di Dashboard.tsx

### Todo List
1. Buat `backend/routers/stats.py` dengan endpoint `GET /stats/`:
   - Query: `SELECT classification, COUNT(*), AVG(risk_score) FROM scan_results GROUP BY classification`
   - Query trend: `SELECT DATE(created_at), classification, COUNT(*) FROM scan_results WHERE created_at >= (now - 7 days) GROUP BY DATE(created_at), classification`
   - Return schema: `{ total, by_classification: {judol, hoaks, mixed, clean}, avg_score, trend: [{date, judol, hoaks, mixed, clean, total}] }`
2. Buat `backend/schemas/stats.py` — Pydantic schema untuk response
3. Register router di `backend/main.py`
4. Update `frontend/src/pages/Dashboard.tsx`:
   - Ganti `api.get('/reports/?page_size=100')` dengan `api.get('/stats/')`
   - Hapus kalkulasi agregasi yang ada di frontend
   - Gunakan data `trend` dari response langsung untuk LineChart

### Relevant Context
- `backend/routers/reports.py` — contoh query dengan SQLModel + session
- `backend/database.py` — `get_session`
- `frontend/src/pages/Dashboard.tsx` — kalkulasi yang akan dihapus (baris 38–61)

---

## Sub-Task 5 — Feedback Loop di Case Detail

**Status:** [ ] pending

### Intent
Operator/admin bisa menandai hasil scan sebagai benar atau salah (dengan klasifikasi yang seharusnya). Data feedback tersimpan di DB dan bisa digunakan untuk audit akurasi mesin secara manual.

### Expected Outcomes
- Field `feedback` (`benar`/`salah`/null) dan `feedback_classification` (string nullable) di tabel `scan_results`
- Endpoint `PATCH /reports/{id}/feedback` (semua role terautentikasi)
- Tombol feedback di UI CaseDetail: "✓ Klasifikasi Benar" dan "✗ Salah, seharusnya: [dropdown]"
- Audit log tercatat untuk setiap feedback submission
- Admin bisa filter laporan berdasarkan feedback di halaman Reports

### Todo List
1. Tambah kolom `feedback` dan `feedback_classification` ke model `ScanResult` di `backend/models/scan.py`
2. Buat migration script `backend/migrate_add_feedback.py` (ikuti pola `backend/migrate_add_status.py`)
3. Buat `backend/schemas/report.py` — tambah `FeedbackUpdate` schema dengan field `feedback: Literal["benar", "salah"]` dan `feedback_classification: Optional[str]`
4. Di `backend/routers/reports.py`, tambah endpoint `PATCH /{report_id}/feedback`
5. Update `ReportDetail` dan `ReportListItem` schema untuk include `feedback` dan `feedback_classification`
6. Di `frontend/src/pages/CaseDetail.tsx`, tambah section "Feedback Deteksi":
   - Jika belum ada feedback: tampilkan dua tombol "✓ Benar" dan "✗ Salah"
   - Jika "Salah" dipilih: tampilkan dropdown klasifikasi yang seharusnya
   - Tampilkan feedback yang sudah ada jika sudah pernah disubmit
7. Di `frontend/src/pages/Reports.tsx`, tambah filter dropdown "Feedback" (semua / benar / salah / belum dinilai)

### Relevant Context
- `backend/models/scan.py` — `ScanResult` model, tambah 2 field baru
- `backend/migrate_add_status.py` — pola migration yang harus diikuti
- `backend/routers/reports.py` — endpoint `PATCH /{report_id}/status` sebagai pola
- `backend/schemas/report.py` — `StatusUpdate`, `ReportDetail` yang perlu di-extend
- `frontend/src/pages/CaseDetail.tsx` — section yang akan ditambah UI feedback
- `frontend/src/pages/Reports.tsx` — filter yang akan ditambah
