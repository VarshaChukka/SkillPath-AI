# SkillPath AI

**Adaptive Career Intelligence and Personalized Learning Path Optimization using Reinforcement Learning**

SkillPath AI transforms audited offline career datasets into a role-aware learning platform using
FastAPI, PostgreSQL/SQLAlchemy, React/Vite, and a validated reinforcement-learning environment.

## Verified scope

- 250 job roles
- 500 learner profiles
- 60 courses
- 106 skill dimensions
- Offline role search and course-roadmap generation
- No fabricated live-market or experimental claims

## Architecture

```mermaid
flowchart LR
    Data[Validated Excel and CSV data] --> Pipeline[Data and taxonomy pipeline]
    Pipeline --> Gap[Skill-gap analysis]
    Pipeline --> Env[Gymnasium learning environment]
    Env --> Agent[Tabular Q-learning baseline]
    Gap --> API[FastAPI]
    Env --> API
    API --> Web[React dashboard]
    API --> DB[(PostgreSQL)]
```

## Quick start

```powershell
cd SkillPath-AI
python -m pip install -r requirements.txt -r requirements-dev.txt
python scripts/process_data.py
python -m pytest tests -q

uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

cd frontend
npm install
npm run dev
```

The frontend uses `VITE_API_URL` or defaults to `http://localhost:8000`.

## Docker

Copy `.env.example` to `.env`, set real credentials, then run:

```powershell
docker compose up --build
```

The API is available on port 8000 and the frontend on port 5173.

## Historical artifacts

Original notebooks, Streamlit code, virtual-environment locations, Q-tables, graphs, and datasets
are preserved. Recoverable copies are under `legacy/` and `notebooks/legacy/`.

## Current limitations

- Learner synthetic/observational provenance is not established by the supplied datasets.
- DQN and external job-market ingestion require additional integration and real credentials/data.
- The tabular baseline is not claimed superior until repeated-seed evaluation is completed.
- PostgreSQL credentials must be supplied through environment variables.

## Updated learner workflow (development candidate)

Use My Skills for manual proficiency entry or Resume Analysis for import. Select a target role, analyze gaps, generate a roadmap, mark study modules completed, and take a diagnostic where available. Completion does not increase proficiency. Reopen the roadmap and regenerate after assessment. The application planner uses a separate 106-module single-skill catalog with assumed 12-hour duration and 0.25 potential gain; these are study suggestions, not actual hosted courses, measured effects or paid offerings. Original 60-course research data and benchmarks are preserved and do not validate this new planner. Six skills have five authored diagnostic questions each; scores are limited proficiency estimates. The legacy score endpoint is self-reported. Existing historical course-completion estimates are not retrospectively validated.

Install requirements, run `python scripts/seed_database.py`, then start backend and frontend as above. Use a fresh test database for this candidate; back up existing databases first. Production deployment and live PostgreSQL remain unverified.

## Deployment candidate

The application uses a deterministic, skill-specific study-module planner; original RL experiments remain research artifacts. Diagnostics cover six skills; study completion does not establish proficiency.

Deploy the API using `render.yaml` and a managed PostgreSQL database. Set `DATABASE_URL` to the provider connection string and `CORS_ORIGINS` to the exact deployed frontend origin. Render generates the signing secret. On Vercel, select `frontend` as root, Vite as framework, and set `VITE_API_URL` to the HTTPS API origin before building. No accounts or deployments have been created by this package. CI is configured to test SQLite, PostgreSQL and the frontend; a successful CI run is required before release.
