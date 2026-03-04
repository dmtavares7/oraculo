# AGENTS.md

## Cursor Cloud specific instructions

### Overview

**Oráculo Logístico** is a Python FastAPI application for Brazilian road freight logistics analysis. All Python source files live in the repository root (flat structure, no sub-packages). The API server runs on port **9999**.

### Running the API server

```bash
uvicorn api_server:app --host 0.0.0.0 --port 9999 --reload
```

Swagger docs: http://localhost:9999/docs

### Key endpoints that work without external API keys

- `GET /api/v1/health` — health check
- `POST /api/v1/calculate-custo` — operational cost calculation (works offline)
- `POST /api/v1/piso-antt` — ANTT floor price calculation (scrapes ANTT site; has local fallback)

### Endpoints requiring `GOOGLE_MAPS_API_KEY`

- `POST /api/v1/analyze-frete` — freight viability analysis
- `POST /api/v1/roteirizar` — route optimization
- `POST /api/v1/roteirizar-completo` — full route + cost calculation
- `POST /api/v1/matriz-distancias` — distance matrix

### Environment variables

Configured via `.env` file (loaded by `pydantic-settings`). Only `GOOGLE_MAPS_API_KEY` is required for full functionality. AI provider keys and `DATABASE_URL` are optional. See `config.py` for all settings.

### Dependency caveats

- `ortools` (Google OR-Tools) is imported by `roteirizador.py` but **missing from `requirements.txt`** — must be installed separately.
- `requirements.txt` has a dependency conflict: `crewai==0.28.8` requires `langchain>=0.1.10` but the file pins `langchain==0.1.0`. Use `pip install --no-deps -r requirements.txt` then install transitive deps. CrewAI features are optional and gracefully degrade.
- `soupsieve` is needed by `beautifulsoup4` for CSS selector support.
- `starlette==0.35.1` is required (matching `fastapi==0.109.0`); newer versions are incompatible.

### Lint and tests

No linter or test framework is configured in the repo. Use `flake8 --max-line-length=150 *.py` for basic linting. No automated test suite exists; test manually via the API endpoints or the CLI (`python main.py`).
