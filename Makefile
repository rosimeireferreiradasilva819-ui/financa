PY=python3
PIP=$(PY) -m pip
UVICORN=uvicorn

.PHONY: venv install run-api test fmt lint live

venv:
	$(PY) -m venv .venv

install: venv
	. .venv/bin/activate && $(PIP) install -U pip
	. .venv/bin/activate && $(PIP) install -r requirements.txt
	. .venv/bin/activate && $(PIP) install black ruff pytest

run-api:
	. .venv/bin/activate && $(UVICORN) backend.app:app --reload --port 8000

test:
	. .venv/bin/activate && pytest -q

fmt:
	. .venv/bin/activate && black backend

lint:
	. .venv/bin/activate && ruff check backend

live:
	# Servir o front (porta 5173) — escolha um
	cd frontend && python3 -m http.server 5173
