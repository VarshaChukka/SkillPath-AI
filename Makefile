.PHONY: test process build-frontend backend

process:
	python scripts/process_data.py

test:
	python -m pytest tests -q

build-frontend:
	cd frontend && npm run build

backend:
	uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
