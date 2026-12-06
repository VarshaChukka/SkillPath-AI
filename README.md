<div align="center">
  <img src="docs/images/banner.svg" alt="SkillPath AI — Adaptive career intelligence" width="100%" />

  <br />

  ![Python](https://img.shields.io/badge/Python-493326?style=for-the-badge&logo=python&logoColor=white)
  ![React](https://img.shields.io/badge/React-89664D?style=for-the-badge&logo=react&logoColor=white)
  ![FastAPI](https://img.shields.io/badge/FastAPI-493326?style=for-the-badge&logo=fastapi&logoColor=white)
  ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-89664D?style=for-the-badge&logo=postgresql&logoColor=white)
  ![PyTorch](https://img.shields.io/badge/PyTorch-493326?style=for-the-badge&logo=pytorch&logoColor=white)

  **Discover career opportunities. Identify missing skills. Build a personalized learning path.**

 [Overview](#overview) · [Datasets](#datasets) · [Features](#features) · [Architecture](#system-architecture) · [Research](#research--evaluation) · [Setup](#local-setup)
</div>

---

## Overview

SkillPath AI is a full-stack career intelligence platform that connects a learner's existing skills with the requirements of a target career. It combines resume analysis, skill profiling, personalized recommendations, knowledge graphs and progress tracking in a unified learning workspace.

| Career roles | Skill dimensions | Research learner profiles | Research courses |
| :---: | :---: | :---: | :---: |
| **250** | **106** | **500** | **60** |


## Datasets

SkillPath AI uses structured datasets representing career requirements, learner skill profiles and course-level learning outcomes.

| Dataset | Records | Description |
| --- | ---: | --- |
| Job Roles | 250 | Career roles and required skill proficiency levels |
| Learner Profiles | 500 | Learner skill profiles used for training and evaluation |
| Courses | 60 | Learning resources with skill improvement estimates and duration |
| Skill Taxonomy | 106 skills | Standardized skill dimensions used across the system |

The datasets are organized into three layers:

- **Raw Data:** Original Excel and CSV datasets.
- **Processed Data:** Cleaned and standardized datasets used for training, evaluation and database seeding.
- **Reference Data:** Skill taxonomy and supporting metadata.

[Raw Datasets](data/raw/) · [Processed Datasets](data/processed/) · [Skill Taxonomy](data/reference/)


## Application preview

<img src="docs/images/career-explorer.png" alt="SkillPath AI career explorer with searchable career cards" width="100%" />

*Career Explorer — discover target roles through a searchable offline career catalog.*

## Features

| Capability | Description |
| --- | --- |
| Resume intelligence | Extract skill signals from uploaded resumes. |
| Skill portfolio | Maintain a personal inventory of skills and proficiency levels. |
| Career explorer | Discover and select target roles. |
| Skill gap analysis | Compare current proficiency against target-role requirements. |
| Learning roadmap | Generate prioritized learning recommendations. |
| Knowledge graph | Explore relationships between career roles, skills and learning resources. |
| Assessments | Record skill evidence through supported quizzes. |
| Progress tracking | Track learning activity and proficiency changes. |
| Model evaluation | Explore reinforcement learning and baseline experiments. |

## System architecture

```mermaid
flowchart TD
    U[React / Vite workspace] <-->|REST API / JWT| A[FastAPI backend]
    A --> S[Skill profiling and resume NLP]
    A --> G[Skill gap and career intelligence]
    A --> R[Learning recommendations]
    A --> K[Knowledge graph and assessments]
    A <--> D[(SQLAlchemy / PostgreSQL)]
    O[Raw and processed datasets] --> P[Data processing and seeding]
    P --> D
    P --> E[Gymnasium learning environment]
    E --> M[Q-learning / DQN / Baselines]
    M --> V[Evaluation artifacts]
```

## Learning workflow

```mermaid
flowchart LR
    A[Create profile] --> B[Add skills or import resume]
    B --> C[Choose target career]
    C --> D[Analyze skill gaps]
    D --> E[Generate roadmap]
    E --> F[Learn and assess]
    F --> G[Track progress]
    G --> D
```

## Research & evaluation

The project includes a Gymnasium learning environment, tabular Q-learning, deep Q-networks and baseline policies for studying learning-path optimization. Training and evaluation scripts, checkpoints and recorded experiment outputs are included in the repository.

<img src="results/plots/training_curves.png" alt="Recorded reinforcement learning training curves" width="100%" />

[Evaluation results](results/) · [RL formulation](docs/rl_formulation.md)

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, Vite, React Router, Recharts |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLAlchemy, Alembic, SQLite for local development |
| Machine learning | PyTorch, Gymnasium, NumPy, pandas |
| NLP and graphs | Sentence Transformers, NetworkX, PDF and DOCX parsing |
| Authentication | JWT, PBKDF2 password hashing |
| Testing and deployment | pytest, Vitest, GitHub Actions, Render and Vercel configuration |

## Repository structure

```text

SkillPath-AI/
├── backend/          # API, services, database models and migrations
├── frontend/         # React application
├── src/skillpath/    # Career intelligence, NLP, RL and recommendations
├── data/
│   ├── raw/          # Original datasets
│   │   ├── jobs/
│   │   ├── learners/
│   │   ├── courses/
│   │   └── external/
│   ├── processed/    # Cleaned and standardized datasets
│   └── reference/    # Skill taxonomy
├── checkpoints/      # Trained model artifacts
├── results/          # Experiment outputs and training plots
├── scripts/          # Processing, seeding, training and evaluation
├── tests/            # Unit and integration tests
├── docs/             # Engineering and research documentation
└── render.yaml       # Backend deployment configuration

```

## Local setup

Prerequisites: Python 3.11+, Node.js and npm.
The required datasets are included in the repository and are available after cloning. They support data preprocessing, database seeding, model training and evaluation.

```bash
git clone https://github.com/VarshaChukka/SkillPath-AI.git
cd SkillPath-AI
python -m pip install -r requirements.txt -r requirements-dev.txt
```

Initialize the database and start the backend:

```bash
python scripts/seed_database.py
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

In a separate terminal:

```bash
cd frontend
npm ci
npm run dev
```

| Service | Local URL |
| --- | --- |
| Web application | http://localhost:5173 |
| API documentation | http://localhost:8000/docs |

## Deployment

Deployment configuration is provided for Render (FastAPI) and Vercel (React), with managed PostgreSQL. Set `DATABASE_URL`, `APP_SECRET_KEY`, `CORS_ORIGINS` and frontend `VITE_API_URL` in the appropriate hosting environments. Never commit production secrets. Provision the required catalog data before serving the application.

## Testing

```bash
python -m pytest tests -q
cd frontend
npm test
npm run build
```

Dataset-dependent tests use the datasets included in the repository.

---
<div align="center">
  <strong>SkillPath AI</strong><br />
  Career intelligence · Personalized learning · Applied machine learning
</div>
