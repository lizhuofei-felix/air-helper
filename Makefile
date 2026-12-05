.PHONY: setup dev backend frontend stop dev-legacy test

setup:
	uv sync --locked

dev:
	./start_backend.sh

backend:
	./start_backend.sh

frontend:
	./start_frontend.sh

stop:
	./stop_backend.sh

dev-legacy: backend

test:
	uv run --locked python -m pytest
