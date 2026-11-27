# DataForge

DataForge is an AI-powered data intelligence platform that automates data collection, transforms raw information into structured datasets, and generates high-quality synthetic data using intelligent AI-driven workflows.

## Backend

The backend is built using **FastAPI**, **PostgreSQL**, and **Alembic**.

### Setup

```bash
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

Create your environment file:

```bash
copy .env.example .env
```

Fill in the required environment variables in `.env`, then run database migrations:

```bash
alembic upgrade head
```

Start the backend server:

```bash
uvicorn app.main:app --reload --port 5000
```

API documentation: http://localhost:5000/docs

Authentication endpoint: `/api/v1/auth/google/login`

### Tests

Run the backend tests:

```bash
pytest -q
```

Tests use a separate PostgreSQL database named `dataforge_test`.

For API endpoints, data formats, and integration details, see `docs/HANDOFF.md`.