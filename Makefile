.PHONY: install dev test lint format run cli ingest sync-regulations clean docker-build docker-up

# ── Setup ─────────────────────────────────────────────────────
install:
	pip install -r requirements.txt

dev:
	pip install -r requirements.txt
	pip install ruff mypy

# ── Run ───────────────────────────────────────────────────────
run:
	python main.py

cli:
	python cli.py

ingest:
	python scripts/ingest.py

sync-regulations:
	python scripts/sync_regulations.py

# ── Quality ───────────────────────────────────────────────────
test:
	pytest tests/ -v --tb=short

test-cov:
	pytest tests/ -v --tb=short --cov=cira --cov-report=html

lint:
	ruff check cira/ tests/ main.py cli.py scripts/

format:
	ruff format cira/ tests/ main.py cli.py scripts/

typecheck:
	mypy cira/

# ── Docker ────────────────────────────────────────────────────
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

# ── Cleanup ───────────────────────────────────────────────────
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name .mypy_cache -exec rm -rf {} +
	rm -rf htmlcov .coverage
