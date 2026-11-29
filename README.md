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

## Integrated dataset pipeline

The `integration` branch connects the existing LLM requirement parser, data-acquisition
services, and data-engineering services to the FastAPI request pipeline.

- **LLM:** when a provider key and model are configured in `.env`, extracted field names
  become additional discovery hints. The structured request fields remain authoritative.
  Without credentials, the pipeline continues using the supplied fields.
- **Acquisition:** public GitHub, UCI and CKAN-compatible open-data connectors are registered.
  Sources with missing or unrecognized licenses are not downloaded. Acquired originals are
  retained under `storage/raw/<domain>/<source-id>/` with checksums and provenance metadata.
- **Web scraping:** the crawler runs only when `DATAFORGE_SCRAPE_ALLOWED_DOMAINS` is set
  and the request itself contains explicit URLs on those allowlisted hosts. Scraped pages
  with unknown licenses are registered for review, not treated as eligible real data.
- **Engineering:** supported files are loaded through the unified dataset loader, applicable
  domain processors run only when their required canonical columns exist, exact duplicates
  are removed from the processed copy, and quality metrics are computed from the actual
  resulting DataFrame. Raw files are not modified.
- **Adaptive strategy:** the decision is made after acquisition and measurement, using the
  actual acquired record count, feature coverage, label distribution, license eligibility,
  relevance and measured quality dimensions.

### Optional environment settings

See `.env.example` for LLM provider settings, `GITHUB_TOKEN`,
`DATAFORGE_OPENDATA_API`, `DATAFORGE_STORAGE_DIR`, and
`DATAFORGE_SCRAPE_ALLOWED_DOMAINS`.

### Current integration boundary

Synthetic generation is intentionally still a placeholder. A generation job records the
planned count with `generated_count=0` and `status=pending`; no synthetic rows are fabricated.
Until the ML generation module is connected, the dataset artifact contains only real rows
that were successfully acquired and processed. Its record count and quality status reflect
that actual artifact, not the requested target. A quality dimension without configured
validation rules is reported as unassessed rather than as a measured pass.
