# Project Rules – Judol & Hoaks Detection Dashboard (Prototype)

## Tujuan
Prototipe ilustratif untuk deteksi & pelaporan konten judi online + hoaks.
Bukan sistem produksi. Jangan klaim akurasi tinggi.

## Data
- Hanya gunakan data sintetis.
- Jangan pernah menyimpan / memproses data pribadi warga.
- Semua nomor kontak, URL, dan teks harus palsu.

## Security First
- Semua input user harus disanitasi.
- Jangan trust raw URL/text.
- Setiap kali menambah fitur deteksi, jalankan security review.
- Prefer rule-based + regex yang transparan daripada black-box model.

## Tech Preference
- Backend: Python + FastAPI
- Frontend: React + Vite + Tailwind + Recharts
- Storage: SQLite (prototype)
- Classification: Rule-based + keyword + pattern matching (jelas & bisa diaudit)