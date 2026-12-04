# Engineering Audit

## Audit scope

This audit covers the project files visible in the workspace, including the root notebooks, the
`RL datasets/RL PROJECT final` implementation, the updated Excel datasets, cleaned CSV datasets,
training summaries, graphs, and serialized Q-tables. The existing virtual environment was inventoried
but was not used as an application dependency.

## Verified datasets

| Dataset | Rows | Columns | Missing values | Duplicate rows |
|---|---:|---:|---:|---:|
| `job_roles_250.xlsx` | 250 | 107 | 0 | 0 |
| `learners_500.xlsx` | 500 | 108 | 0 | 0 |
| `courses_60.xlsx` | 60 | 5 | 0 | 0 |

The three workbook datasets contain 106 shared skill dimensions plus role/learner identifiers.
Learner values range from 0.0 to 0.935 and job values range from 0.0 to 1.0. All 500 learner target
roles match one of the 250 unique job roles; 214 of those role names appear as learner targets. There
are 500 unique learner IDs. The course skill-index and improvement lists have matching lengths for
every course, and every referenced index is within the 106-skill range.

## Existing notebooks

- `Skill Gap Analyzer.ipynb` implements a custom `SkillGapEnv`, epsilon-greedy tabular Q-learning,
  epsilon decay, JSON Q-table export, reward/gap histories, and CLI-style inference. It also attempts
  CSV fallback/synthetic fallback behavior.
- `RLProject2.ipynb` in `RL datasets/RL PROJECT final` is a second implementation of the same broad
  tabular-RL and inference pattern and is tied to the `/content` paths used in a hosted notebook.
- `Streamlit_app_py.ipynb` contains a Streamlit inference application.

## Existing Streamlit application

`RL datasets/RL PROJECT final/app.py` loads job/course Excel files, dynamically discovers Q-table
JSON/NumPy artifacts, and builds a course plan. Its gap metric is Euclidean distance over the full
skill vector. The UI limits user input to the eight strongest target skills and initializes omitted
skills to zero, so it does not consistently represent the learner's full proficiency vector.

## Existing RL implementation

The implemented environment and inferred design use:

- A 106-dimensional continuous skill vector.
- Discrete course selection actions (60 actions for the updated course catalog).
- 10-level discretization of each state dimension.
- A maximum episode length of 8 or 20 steps depending on the notebook.
- Reward equal to negative Euclidean skill gap.
- Epsilon-greedy tabular Q-learning with epsilon decay.
- Learning rate 0.2, discount factor 0.95, and epsilon starting at 0.2 in the summarized code.
- Terminal state on gap tolerance or maximum steps.

The notebooks serialize Q-table keys as stringified Python tuples and load them with tuple parsing.
The keys are not versioned and contain no schema, seed, dataset hash, or action metadata.

## Historical results

The workspace contains training summary CSV data, reward and gap PNG graphs, and JSON Q-table
checkpoints at episodes 600 and 800 plus final variants. The summary should be treated as historical
output rather than evidence of convergence or generalization. No complete held-out test protocol,
multiple-seed uncertainty report, leakage analysis, or reproducible experiment configuration is
present in the audited sources.

## Identified technical findings

1. **Mathematically incorrect gap metric in UI and environment risk:** Euclidean distance penalizes
   over-proficiency because it squares positive differences, while skill readiness requires
   `max(target - current, 0)`.
2. **Repeated actions:** Existing environment and inference code do not consistently track or mask
   completed courses. `argmax` on all-zero or sparse states can repeatedly select the same action.
3. **No prerequisite graph:** Course prerequisites are not represented in the datasets or audited
   implementations.
4. **Fragile course mappings:** Courses store comma-separated numerical skill indices. Numeric indices
   must be replaced by stable, validated skill identifiers for the production pipeline.
5. **State explosion:** Full 106-dimensional binned states create an enormous possible tabular state
   space. Compact or aggregated state representations are required for reliable tabular inference.
6. **Synthetic/fallback behavior:** Some notebook code contains synthetic default datasets and
   fallback values when source files are missing. This conflicts with production requirements and
   must be removed from production data-loading code.
7. **Notebook portability:** Several paths use `/content` or local hard-coded locations.
8. **Incomplete evaluation:** No independent baselines, held-out learner/test split, repeated seeds,
   prerequisite violation metrics, repeated recommendation metrics, or inference latency results are
   verified.
9. **No production backend:** There is no FastAPI application, authentication, SQLAlchemy model,
   PostgreSQL migration, or React application in the audited implementation.
10. **No resume/NLP pipeline:** The audited notebooks do not provide verified resume parsing,
    deterministic taxonomy matching, or document evidence extraction.
11. **Serialization safety:** Q-table JSON loading is not schema-validated and NumPy loading can
    enable unsafe object deserialization if allow-pickle is used. Production loading must reject
    unknown formats and unsafe deserialization.
12. **Historical output provenance:** Some duplicate and variant Q-table files have identical names
    or similar sizes but lack checksums and metadata. They are retained as legacy artifacts.

## Valid work to reuse

- The 250-role, 500-learner, and 60-course datasets.
- The existing course-effect representation as skill indices and improvements.
- The tabular epsilon-greedy Q-learning baseline concept.
- Historical reward/gap plots and Q-table checkpoints, preserved for provenance and comparison.
- Existing Streamlit UI can provide domain requirements, but not final implementation code.

## Security and privacy findings

- No credentials were found in the audited source snippets.
- Streamlit and notebook code contains no configured authentication or user-isolation model.
- Raw-resume storage and upload validation are absent.
- Password and private-user tables do not exist.

## Missing capabilities

Data provenance, data validation, stable taxonomy, skill-gap correctness, Gymnasium environment,
action masking, prerequisites, reward configuration, baselines, DQN, backend API, database,
authentication, React frontend, Docker deployment, tests, and CI remain to be implemented.

## Re-audit findings and corrections

The original implementation status overstated completion. A source-level re-audit found a
monolithic FastAPI application, placeholder backend folder structure, no modular route usage,
frontend pages with incomplete workflows, no trained-policy recommendation integration, and
Docker/PostgreSQL/browser claims without runtime evidence. The corrected implementation now
addresses the following items.

### Backend architecture

The backend includes environment configuration, SQLAlchemy database configuration, Pydantic
schemas, authentication security, modular auth/catalog/learner routers, and service modules.
Registration and login are backed by PBKDF2 password hashing and bearer JWTs. Learner profile,
learner-skill, assessment, completion, progress, roadmap, and catalog operations are persisted
through SQLAlchemy. The largest legacy route implementation remains in `app/main.py`, but
meaningful modular routers now handle auth, catalog, and learner operations rather than those
folders being empty.

### AI and reinforcement learning

The project has validated loaders, stable normalized IDs, non-negative skill-gap calculations,
course masking, the Gymnasium-compatible environment, tabular Q-learning, and a PyTorch DQN
with replay, Double-DQN target selection, masking, checkpointing, and CPU support.

The DQN checkpoint is loaded by the recommendation and roadmap APIs. Generated roadmaps are
policy-inferred rather than a static frontend response. The course catalog has no supplied cost
data or prerequisite relationships, so the implementation reports those values as unavailable or
empty rather than inventing them.

### Actual training and evaluation

A 49.16-second CPU run completed 300 tabular-Q episodes and 300 DQN episodes for seeds 7 and 21.
The fixed split used 350 training, 75 validation, and 75 test learner profiles. All 75 test
profiles were evaluated for random, greedy, content-based, tabular Q-learning, and DQN policies.

On held-out seed 7:

| Algorithm | Mean final gap | Mean reduction | Cumulative reward |
|---|---:|---:|---:|
| Random valid | 3.6903 | 7.14% | 0.0918 |
| Greedy gap reduction | 2.3157 | 46.80% | 0.7766 |
| Content-based | 2.3586 | 46.01% | 0.7594 |
| Tabular Q-learning | 3.6363 | 8.49% | 0.1121 |
| DQN | 2.7270 | 36.39% | 0.5662 |

Seed 21 produced similar relative ordering. The greedy and content baselines outperformed the
short-trained tabular and deep policies on this run. These results are not evidence that a
baseline will always be superior; they show the actual current result and the need for longer,
better-tuned training. No result is fabricated.

Actual artifacts include `checkpoints/q_learning_seed_7.json`,
`checkpoints/q_learning_seed_21.json`, `checkpoints/dqn_seed_7.pt`,
`checkpoints/dqn_seed_21.pt`, `results/training_evaluation.csv`,
`results/training_evaluation.json`, and `results/plots/training_curves.png`.

### Frontend and workflow

The frontend includes registration/login, dashboard navigation, career search, course discovery,
proficiency-aware skill-gap analysis, DQN roadmap generation, resume upload, knowledge graph,
assessments, course completion, progress, evaluation, and profile pages. The skill-gap page sends
real user proficiency values, the roadmap page persists the generated roadmap, and assessment/course
completion pages send real API updates.

### Database and migrations

Alembic migration and SQLite seeding are executed successfully. A live PostgreSQL service is
configured but was not started or verified in this environment. Docker Compose configuration is
present, but Docker itself is unavailable on this machine.

### Testing and quality

The complete Python suite executed 33 passing tests. Ruff passed. MyPy passed across 39 source
files. The React Vite production build passed. Browser automation was not available, so no claim
of end-to-end browser verification is made.

### Security and remaining blockers

Passwords are hashed and access tokens are signed. API ownership checks protect learner profile,
progress, and roadmap routes. Resume uploads validate extensions and size and delete temporary
files after parsing. No raw resume is persisted.

Remaining external/runtime blockers are a live PostgreSQL service, Docker Desktop or Docker Engine,
and browser automation. Longer training and hyperparameter tuning may improve RL performance but
are not claimed complete based on the 300-episode CPU experiment.

## Mandatory Phase 0 re-audit

The project was re-audited recursively after implementation had been marked complete. This section
records the second pass and replaces directory/file-count-based completion claims.

### Inventory summary

- Relevant project-owned files discovered: 136.
- Python source and test files manually/automatically inspected: 40 source files plus integration/unit tests.
- Zero-byte project-owned files: 4; all are legitimate package initializers.
- Intentionally empty files: `backend/app/__init__.py`, route/schema/service/middleware `__init__.py` package markers.
- Generated runtime/database artifacts: `skillpath.db`, `checkpoints/*`, `results/*`, processed CSV/JSON, and Vite build output.
- Historical/legacy files: notebooks, legacy Streamlit application, original ZIP, and historical Q-table/result files.
- External blockers: live PostgreSQL runtime, Docker Engine, and managed deployment credentials.

### Confirmed corrections

1. The previous FastAPI app duplicated authentication, jobs, and skill-gap endpoints with modular routers.
   Duplicate routes and OpenAPI operation-name warnings were removed; modular routers are now the canonical
   auth/catalog/learner path.
2. `analyze_resume` deleted `db` and `user` variables before recording resume analysis. The variables are now used
   and a resume analysis row is persisted.
3. `security.py` lost the `os` import during configuration refactoring. It is restored and password hashing works
   in live registration.
4. CORS allowed only `localhost:5173`; the browser uses `127.0.0.1:5173`. Both origins are configured and browser
   registration was verified.
5. The frontend had no protected-route guard. `RequireAuth` now protects application routes.
6. The frontend skill-gap page did not persist target role or learner skill updates. It now loads and patches the
   learner profile and skill rows.
7. The roadmap page previously called the in-memory recommendation endpoint. It now persists a DQN-generated
   roadmap through `/api/roadmaps`.
8. Resume skill confirmation was implemented by the API but not exposed in the frontend service. It is now exposed
   and the browser page can confirm extracted skills.
9. The knowledge graph, evaluation, and profile pages are now backed by actual catalog, result, progress, and
   learner-profile APIs.
10. `skillpath.db` is now backed by migration 002 and contains resume/recommendation provenance tables.
11. The DQN training script now uses a fixed seed argument for learner sampling instead of deriving randomness from
    tensor size.
12. Processed normalized datasets are now generated reproducibly from the audited Excel sources.
13. Nginx now includes SPA fallback and reverse-proxy API routing.
14. Frontend Vitest is configured and passed its authentication guard test.

### File inventory and classifications

#### Root and deployment

| Relative file | Classification | Verification |
|---|---|---|
| `.dockerignore` | COMPLETE | Deployment exclusions verified |
| `.env.example` | COMPLETE | Secrets and local defaults documented |
| `.gitignore` | COMPLETE | Generated artifacts and secrets excluded |
| `Makefile` | COMPLETE | Local commands inspectable |
| `alembic.ini` | COMPLETE | Migration configuration tested |
| `docker-compose.yml` | COMPLETE | YAML parsed; runtime Docker blocked |
| `pyproject.toml` | COMPLETE | Pytest, Ruff, and MyPy configuration |
| `requirements.txt` | COMPLETE | Runtime dependencies declared |
| `requirements-dev.txt` | COMPLETE | Development tools declared |
| `README.md` | COMPLETE | Actual launch instructions |
| `skillpath.db` | GENERATED | SQLite runtime database verified |

#### Backend

| Relative file | Classification | Verification |
|---|---|---|
| `backend/app/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `backend/app/config.py` | COMPLETE | Environment configuration integrated with database, CORS, and upload settings |
| `backend/app/database.py` | COMPLETE | SQLAlchemy engine/session and dependency tested |
| `backend/app/main.py` | COMPLETE | Live health and 20-route OpenAPI application verified |
| `backend/app/security.py` | COMPLETE | Password hash and JWT live registration/login verified |
| `backend/app/models.py` | COMPLETE | Normalized persistence models and constraints verified |
| `backend/app/middleware/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `backend/app/middleware/request_context.py` | COMPLETE | Request ID and structured logging integrated |
| `backend/app/routes/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `backend/app/routes/auth.py` | COMPLETE | Modular registration/login router |
| `backend/app/routes/catalog.py` | COMPLETE | Modular job, gap, relation, and description routes |
| `backend/app/routes/learner.py` | COMPLETE | Owned profile and skill routes |
| `backend/app/schemas/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `backend/app/schemas/auth.py` | COMPLETE | Pydantic auth schemas |
| `backend/app/schemas/learner.py` | COMPLETE | Pydantic profile/skill schemas |
| `backend/app/services/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `backend/app/services/auth_service.py` | COMPLETE | Authentication persistence and token issuance |
| `backend/app/services/catalog_service.py` | COMPLETE | Core catalog and skill-gap integration |
| `backend/migrations/env.py` | COMPLETE | Alembic environment |
| `backend/migrations/script.py.mako` | COMPLETE | Migration template |
| `backend/migrations/versions/001_initial_skillpath_schema.py` | GENERATED | Migration applied |
| `backend/migrations/versions/002_resume_and_recommendation_history.py` | GENERATED | Migration applied; provenance tables and columns created |

#### Core AI modules

| Relative file | Classification | Verification |
|---|---|---|
| `src/skillpath/__init__.py` | COMPLETE | Package export |
| `src/skillpath/agents/dqn.py` | COMPLETE | Training, replay, masking, checkpoint loading verified |
| `src/skillpath/agents/tabular_q.py` | COMPLETE | Masked updates and safe checkpoint verified |
| `src/skillpath/agents/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `src/skillpath/assessment/progress.py` | COMPLETE | Assessment/course update unit tests |
| `src/skillpath/assessment/skill_gap.py` | COMPLETE | Non-negative gap, readiness, strengths, and effort tests |
| `src/skillpath/assessment/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `src/skillpath/baselines/policies.py` | COMPLETE | Random, greedy, content, and agent adapters |
| `src/skillpath/baselines/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `src/skillpath/career/intelligence.py` | COMPLETE | Offline role search, compatibility, related roles, job text parsing |
| `src/skillpath/career/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `src/skillpath/data/loader.py` | COMPLETE | Workbooks validated and processed artifacts written |
| `src/skillpath/data/taxonomy.py` | COMPLETE | Stable normalized skill IDs and aliases |
| `src/skillpath/data/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `src/skillpath/environment/learning_env.py` | COMPLETE | Gymnasium, masking, budget, repeat, reward, assessment state verified |
| `src/skillpath/environment/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `src/skillpath/knowledge_graph/graph.py` | COMPLETE | NetworkX graph construction and cycle validation |
| `src/skillpath/knowledge_graph/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `src/skillpath/nlp/resume.py` | COMPLETE | PDF/DOCX extraction, exact matching, optional embeddings, evidence extraction |
| `src/skillpath/nlp/__init__.py` | INTENTIONALLY EMPTY | Package marker |
| `src/skillpath/recommendation/engine.py` | COMPLETE | Greedy and loaded-DQN roadmap generation |
| `src/skillpath/recommendation/__init__.py` | INTENTIONALLY EMPTY | Package marker |

#### Frontend

| Relative file | Classification | Verification |
|---|---|---|
| `frontend/index.html` | COMPLETE | Vite entry |
| `frontend/package.json` | COMPLETE | Runtime and Vitest dependencies |
| `frontend/package-lock.json` | GENERATED | Production npm audit found zero vulnerabilities |
| `frontend/vite.config.js` | COMPLETE | Vitest/jsdom configuration |
| `frontend/src/main.jsx` | COMPLETE | React entry |
| `frontend/src/App.jsx` | COMPLETE | Protected route and page routing |
| `frontend/src/components/RequireAuth.jsx` | COMPLETE | Browser auth guard |
| `frontend/src/layouts/AppLayout.jsx` | COMPLETE | Navigation layout |
| `frontend/src/services/api.js` | COMPLETE | Real API and auth-header handling |
| `frontend/src/styles.css` | COMPLETE | Responsive application styling |
| `frontend/src/pages/Landing.jsx` | COMPLETE | Real landing navigation |
| `frontend/src/pages/Login.jsx` | COMPLETE | Register/login browser flow |
| `frontend/src/pages/Dashboard.jsx` | COMPLETE | Live health/database/progress links |
| `frontend/src/pages/Careers.jsx` | COMPLETE | Role/course API search |
| `frontend/src/pages/SkillGap.jsx` | COMPLETE | Proficiency form, API gap, chart |
| `frontend/src/pages/Roadmap.jsx` | COMPLETE | Profile-backed DQN roadmap persistence |
| `frontend/src/pages/Resume.jsx` | COMPLETE | DOCX/PDF upload and manual confirmation |
| `frontend/src/pages/KnowledgeGraph.jsx` | COMPLETE | API graph nodes, edges, and selection |
| `frontend/src/pages/Assessments.jsx` | COMPLETE | Assessment and course-completion API actions |
| `frontend/src/pages/Progress.jsx` | COMPLETE | API-backed persisted state |
| `frontend/src/pages/Evaluation.jsx` | COMPLETE | Actual recorded experiment visualization |
| `frontend/src/pages/Profile.jsx` | COMPLETE | Profile and learner constraints |
| `frontend/src/test/setup.js` | COMPLETE | Vitest DOM setup |
| `frontend/src/test/App.test.jsx` | COMPLETE | Authentication redirect test |

#### Scripts, tests, data, and artifacts

| Relative file | Classification | Verification |
|---|---|---|
| `scripts/process_data.py` | COMPLETE | Verified 250/500/60/106 processing |
| `scripts/seed_database.py` | COMPLETE | SQLite catalog seeding |
| `scripts/evaluate_smoke.py` | COMPLETE | Historical smoke-only baseline comparison |
| `scripts/train_evaluate.py` | COMPLETE | 300-episode Q/DQN CPU training and held-out evaluation |
| `tests/unit/*.py` | COMPLETE | Unit behavior coverage |
| `tests/integration/test_api.py` | COMPLETE | Live and TestClient workflow coverage |
| `data/raw/jobs/job_roles_250.xlsx` | GENERATED/EXTERNAL SOURCE | 250 rows, 106 skills |
| `data/raw/learners/learners_500.xlsx` | GENERATED/EXTERNAL SOURCE | 500 rows, 106 skills |
| `data/raw/courses/courses_60.xlsx` | GENERATED/EXTERNAL SOURCE | 60 courses |
| `data/raw/external/*.csv` | LEGACY/EXTERNAL SOURCE | Preserved source/cleaned copies |
| `data/processed/*` | GENERATED | Reproducible normalized exports |
| `data/reference/skill_taxonomy.json` | COMPLETE | Alias reference |
| `checkpoints/*` | GENERATED | Q/DQN checkpoints load or are versioned |
| `results/training_evaluation.*` | GENERATED | Actual experiment metrics |
| `results/baseline_smoke_comparison.*` | GENERATED | Historical smoke metrics |
| `results/plots/training_curves.png` | GENERATED | Actual training curves |

#### Docker and CI

| Relative file | Classification | Verification |
|---|---|---|
| `docker/backend.Dockerfile` | COMPLETE | Backend image definition |
| `docker/frontend.Dockerfile` | COMPLETE | Multi-stage Vite/Nginx image |
| `docker/nginx.conf` | COMPLETE | SPA fallback and API proxy |
| `.github/workflows/ci.yml` | COMPLETE | Python/Node CI definition |

#### Legacy and documentation

| Relative file | Classification | Verification |
|---|---|---|
| `notebooks/legacy/*.ipynb` | LEGACY | Preserved original work; not final execution pipeline |
| `legacy/app.py` | LEGACY | Preserved Streamlit implementation; excluded from dependencies |
| `legacy/RL datasets.zip` | LEGACY | Original archive preserved |
| `legacy/results/*` | LEGACY | Historical graphs/Q-tables preserved |
| `docs/engineering_audit.md` | COMPLETE | Comprehensive corrected audit |
| `docs/implementation_status.md` | COMPLETE | Accuracy-corrected checklist |
| `docs/migration_report.md` | COMPLETE | Migration decisions |
| `docs/data_quality_report.md` | COMPLETE | Verified source quality |
| `docs/rl_formulation.md` | COMPLETE | Reward/state/action documentation |

### Remaining external blockers

- Live PostgreSQL runtime was not available, so PostgreSQL was configured and Alembic-tested locally with SQLite.
- Docker Engine was unavailable, so Docker Compose YAML and Dockerfiles were validated but containers were not started.
- Cloud deployment credentials and hosting resources were not available and no cloud deployment is claimed.

## Learner workflow revision

Implemented manual skill portfolio, profile identity fields, server-graded introductory diagnostics, completion without automatic skill gain, persisted roadmap retrieval, focused career map and progress history. Original research artifacts retained. The new single-skill study catalog is explicitly hypothetical and separate from the original course catalog. No external learning content or validated prerequisite data is available. Python compilation and two new isolated tests passed; full API/browser/build verification unavailable because runtime dependencies are missing. Prior audit results apply to the previous revision only.
