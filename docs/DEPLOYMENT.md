# BADDIE — Deployment Guide (Windows & Docker)

## Local Development (Windows PowerShell)

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

## Docker Compose (PostgreSQL + Redis + Backend + Frontend)
```powershell
Copy-Item .env.example .env
docker compose up --build
```
