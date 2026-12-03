# Music Academy Management System — API & Setup Guide

## 1. Prerequisites
- Python 3.12+ (tested on Python 3.14)
- Node.js 20+ & npm
- PostgreSQL 15+ (running on `localhost:5432`)

## 2. Database Setup
1. Create a PostgreSQL database named `music_academy`:
   ```sql
   CREATE DATABASE music_academy;
   ```
2. Copy `.env.example` to `.env` in `music-academy-management/` (and optionally `backend/.env`), and set:
   - `DATABASE_URL`
   - `JWT_SECRET_KEY`
   - `INITIAL_ADMIN_USERNAME`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`

## 3. Backend Setup & Migrations
```powershell
cd music-academy-management/backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python -m app.cli create-admin
uvicorn app.main:app --reload --port 8000
```
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 4. Frontend Setup
```powershell
cd music-academy-management/frontend
npm install
npm run dev
```
- Web App: `http://localhost:5173`

## 5. Key API Endpoints (`/api/v1`)
- `POST /auth/login`, `GET /auth/me`, `POST /auth/change-password`
- `GET /dashboard/admin` (Main Admin), `GET /dashboard/staff`
- `GET/POST/PUT/DELETE /staff`, `PATCH /staff/{id}/status`, `POST /staff/{id}/reset-password`, `GET /staff/{id}/students`
- `GET /instruments`
- `GET/POST/PUT /students`, `GET /students/export`, `POST /students/{id}/assign-staff`
- `GET/POST/PUT /schedules`, `POST /schedules/{id}/cancel`
- `GET/POST/PUT /attendance`, `GET /attendance/daily-sheet`, `POST /attendance/bulk`, `GET /attendance/{id}/audit`, `GET /attendance/staff-report`
- `GET /entry-exit`, `GET /entry-exit/currently-inside`, `POST /entry-exit/check-in`, `POST /entry-exit/check-out`, `PUT /entry-exit/{id}/correct`
- `GET /reports/{report_type}`, `GET /reports/{report_type}/export?format=csv|excel|pdf`
- `GET /notifications`, `GET /notifications/unread-count`, `POST /notifications/{id}/read`, `POST /notifications/read-all`
