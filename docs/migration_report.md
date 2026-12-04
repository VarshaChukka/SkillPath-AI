# Migration Report

## Repository destination

The production repository is under `SkillPath-AI/`. Original files remain in place and no existing
dataset, notebook, virtual environment, or result file was deleted or overwritten.

## Significant migrations

| Original artifact | New location | Action |
|---|---|---|
| `Skill Gap Analyzer.ipynb` | `notebooks/legacy/` | Verifiable copy |
| `Streamlit_app_py.ipynb` | `notebooks/legacy/` | Verifiable copy |
| `RL PROJECT final/RLProject2.ipynb` | `notebooks/legacy/` | Verifiable copy |
| `RL PROJECT final/app.py` | `legacy/app.py` | Streamlit application archived |
| Updated Excel workbooks | `data/raw/{jobs,learners,courses}/` | Exact copy |
| Historical Q-tables, graphs, summaries | `legacy/results/` | Exact copy |
| Cleaned CSV datasets | `data/raw/external/` | Raw external/cleaned copy |
| Original ZIP archive | `legacy/RL datasets.zip` | Archived copy |

## Architectural decisions

- React and FastAPI are reserved for the final application; no Streamlit dependency is used in core code.
- The existing 106-skill dataset structure is retained while stable normalized skill IDs are generated
  in the data pipeline.
- Historical artifacts are provenance sources, not proof of experimental success.
- The virtual environment `rl_env/` is not migrated.
- Synthetic fallback behavior in notebooks is not implemented in production loaders.
