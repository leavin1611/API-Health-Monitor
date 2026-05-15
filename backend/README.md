# AI-Powered API Monitoring Backend

## Setup

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Database

This project now uses SQLite by default, so you do not need to install or start PostgreSQL.

When the app starts, it creates this SQL database file automatically:

```text
backend/api_monitoring.db
```

The default SQLAlchemy database URL is:

```text
sqlite:///backend/api_monitoring.db
```

You can still use another SQL database later by setting `DATABASE_URL` before running the app.

PowerShell example:

```powershell
$env:DATABASE_URL="sqlite:///C:/Users/Ashmita/api_monitoring/backend/api_monitoring.db"
```

## Run FastAPI

From the `backend` folder:

```bash
uvicorn main:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
```

## Run Monitoring Engine

In a second terminal, from the `backend` folder:

```bash
python monitor.py
```

The monitor runs every 5 seconds, stores metrics in SQLite, creates alerts for abnormal results, and saves fallback recommendations.

The demo monitor automatically seeds these APIs:

- JSONPlaceholder Posts
- JSONPlaceholder Users
- JSONPlaceholder Todos
- HTTPBin GET
- GitHub API
- Public Dog API

The monitor also simulates random latency spikes so the dashboard can show a realistic mix of `NORMAL`, `WARNING`, and `CRITICAL` data. `DOWN` is only used when an API returns a non-200 status code.

## Check Database Data

From the project root:

```bash
python backend/check_db.py
```

## Main API Routes

- `GET /health`
- `GET /metrics`
- `GET /alerts`
- `GET /recommendations`
- `GET /health-score`
- `GET /incidents`
- `GET /endpoints`
- `POST /endpoints`
