# Dashboard Deteksi Judol & Hoaks — Prototipe Komdigi

> **Prototipe ilustratif.** Hanya data sintetis. Bukan sistem produksi.

---

## Struktur Proyek

```
backend/   → FastAPI + SQLite
frontend/  → React + Vite + Tailwind
```

## Setup Backend

```bash
cd backend

# 1. Buat virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt

# 3. Salin env (opsional – ada default)
copy .env.example .env        # Windows
# cp .env.example .env        # Linux/Mac

# 4. Seed data sintetis
python seed.py

# 5. Jalankan server
uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

## Setup Frontend

```bash
cd frontend

# 1. Install dependencies
npm install

# 2. Jalankan dev server
npm run dev
```

Dashboard: http://localhost:5173

## Kredensial Sintetis (dari seed.py)

| Role     | Username          | Password      |
|----------|-------------------|---------------|
| admin    | admin_komdigi     | Admin@1234!   |
| operator | operator_satu     | Operator@1!   |
| operator | operator_dua      | Operator@2!   |
| auditor  | auditor_satu      | Auditor@1!    |

## Menjalankan Tests

```bash
cd backend
pytest -v
```

## Security Notes

- JWT disimpan di React state (bukan localStorage) — mitigasi XSS
- URL fetch hanya aktif jika user konfirmasi eksplisit
- CSV export meng-escape formula injection
- Audit log bersifat append-only
- Semua input disanitasi sebelum masuk engine
