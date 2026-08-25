# Deployment Guide - Coolify

Panduan deployment Dashboard Deteksi Judol & Hoaks ke Coolify.

## Prerequisites

- Akun Coolify yang sudah setup
- Repository GitHub sudah terhubung ke Coolify
- Domain atau subdomain (opsional, bisa pakai domain Coolify)

## Environment Variables

Sebelum deploy, siapkan environment variables berikut di Coolify:

### Backend Environment Variables

```env
SECRET_KEY=your-super-secret-key-min-32-characters
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
DATABASE_URL=sqlite:///./data/judol_dashboard.db
ALLOWED_ORIGINS=https://your-frontend-domain.com
```

**PENTING:** 
- Ganti `SECRET_KEY` dengan string random minimal 32 karakter
- Ganti `ALLOWED_ORIGINS` dengan domain frontend Anda
- Untuk multiple origins, pisahkan dengan koma: `https://domain1.com,https://domain2.com`

### Frontend Environment Variables

```env
VITE_API_URL=https://your-backend-domain.com
```

**PENTING:**
- Ganti dengan URL backend Anda di Coolify

## Deployment Steps di Coolify

### 1. Create New Project

1. Login ke Coolify dashboard
2. Klik **"+ New"** → **"Project"**
3. Beri nama project: `dashboard-deteksi-judol`

### 2. Deploy Backend Service

1. Di project, klik **"+ New"** → **"Resource"** → **"Docker Compose"**
2. Pilih repository: `seha22/DashboardDeteksiJudol`
3. Branch: `master`
4. Docker Compose file: `docker-compose.yml`
5. Service: Pilih **backend**
6. Konfigurasi:
   - **Port**: 8000
   - **Health Check Path**: `/health`
   - **Environment Variables**: Tambahkan semua backend env vars di atas
7. Klik **"Deploy"**

### 3. Deploy Frontend Service

1. Di project yang sama, klik **"+ New"** → **"Resource"** → **"Docker Compose"**
2. Pilih repository yang sama: `seha22/DashboardDeteksiJudol`
3. Branch: `master`
4. Docker Compose file: `docker-compose.yml`
5. Service: Pilih **frontend**
6. Konfigurasi:
   - **Port**: 80
   - **Health Check Path**: `/`
   - **Environment Variables**: Tambahkan frontend env vars di atas
7. Klik **"Deploy"**

### 4. Setup Domain (Opsional)

1. Untuk backend:
   - Klik service backend → **"Domains"**
   - Tambahkan domain/subdomain: `api.yourdomain.com`
   - Coolify akan auto-generate SSL certificate

2. Untuk frontend:
   - Klik service frontend → **"Domains"**
   - Tambahkan domain/subdomain: `dashboard.yourdomain.com`
   - Coolify akan auto-generate SSL certificate

### 5. Update Environment Variables

Setelah domain setup:

1. Update backend `ALLOWED_ORIGINS`:
   ```
   ALLOWED_ORIGINS=https://dashboard.yourdomain.com
   ```

2. Update frontend `VITE_API_URL`:
   ```
   VITE_API_URL=https://api.yourdomain.com
   ```

3. Redeploy kedua services

## Verifikasi Deployment

### Backend Health Check

```bash
curl https://api.yourdomain.com/health
```

Response:
```json
{
  "status": "ok",
  "note": "prototype – synthetic data only"
}
```

### Frontend Access

Buka browser: `https://dashboard.yourdomain.com`

## Initial Setup

### 1. Seed Database (Opsional)

Jika ingin populate database dengan data sintetis:

1. Masuk ke backend container di Coolify
2. Jalankan:
   ```bash
   python seed.py
   ```

### 2. Create Admin User

Login pertama kali akan membuat user admin otomatis.

Default credentials (GANTI SEGERA):
- Username: `admin`
- Password: `admin123`

## Monitoring

### Logs

Di Coolify dashboard:
1. Klik service → **"Logs"**
2. Monitor real-time logs untuk debugging

### Health Checks

Coolify akan otomatis monitor health checks:
- Backend: `/health` endpoint
- Frontend: root `/` endpoint

Jika health check gagal, Coolify akan restart container otomatis.

## Troubleshooting

### Backend tidak bisa connect ke database

**Solusi:**
- Pastikan volume `backend-data` sudah di-mount
- Check logs: `docker logs judol-backend`

### Frontend tidak bisa connect ke backend

**Solusi:**
1. Pastikan `VITE_API_URL` sudah benar
2. Pastikan backend `ALLOWED_ORIGINS` include frontend domain
3. Check CORS headers di browser DevTools

### Container restart terus-menerus

**Solusi:**
1. Check logs untuk error messages
2. Verify environment variables
3. Pastikan health check endpoint accessible

## Security Notes

⚠️ **PENTING - Ini adalah PROTOTYPE:**

1. **Ganti SECRET_KEY** dengan string random yang kuat
2. **Jangan expose** database file ke public
3. **Gunakan HTTPS** untuk production
4. **Rate limiting** sudah ada di backend, tapi monitor usage
5. **Backup database** secara berkala (volume `backend-data`)

## Backup & Restore

### Backup Database

```bash
# Di Coolify, masuk ke backend container
docker cp judol-backend:/app/data/judol_dashboard.db ./backup-$(date +%Y%m%d).db
```

### Restore Database

```bash
# Upload backup file ke container
docker cp ./backup-20260825.db judol-backend:/app/data/judol_dashboard.db
# Restart container
docker restart judol-backend
```

## Updates & Maintenance

### Deploy Update dari GitHub

1. Push changes ke GitHub repository
2. Di Coolify, klik service → **"Redeploy"**
3. Coolify akan pull latest code dan rebuild

### Zero-Downtime Deployment

Coolify mendukung zero-downtime deployment:
1. Build image baru
2. Start container baru
3. Health check passed
4. Stop container lama

## Support

Untuk issues atau questions:
- GitHub Issues: https://github.com/seha22/DashboardDeteksiJudol/issues
- Coolify Docs: https://coolify.io/docs

---

**Disclaimer:** Ini adalah prototype untuk demo/edukasi. Tidak untuk production dengan data real.
