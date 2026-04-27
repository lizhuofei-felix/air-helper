PYTHON := .venv/bin/python
PIP := .venv/bin/pip
UVICORN := .venv/bin/uvicorn

.PHONY: setup dev backend frontend stop test

setup:
	python3 -m venv .venv
	$(PIP) install -r requirements.txt

dev:
	./start_backend.sh

backend:
	./start_backend.sh

frontend:
	./start_frontend.sh

stop:
	./stop_backend.sh

dev-legacy:
	@if [ ! -d ".venv" ]; then python3 -m venv .venv; fi
	@if [ ! -x "$(UVICORN)" ]; then $(PIP) install -r requirements.txt; fi
	$(UVICORN) src.app.main:app --reload

test:
	@if [ ! -d ".venv" ]; then python3 -m venv .venv; fi
	@if [ ! -x "$(PYTHON)" ]; then python3 -m venv .venv; fi
	@if [ ! -x "$(UVICORN)" ]; then $(PIP) install -r requirements.txt; fi
	$(PYTHON) -m pytest
