# AirHelper (Based on CCAI9028-GP-Group9)

## Team Members: Li Zhuofei (3036481468), Lu Zengyue (3036480749), Sun Yutong (3036482216)

**_Notice: This is a demo of our project for the final project report._**

LLM-powered air quality interpretation and health advisory assistant for Hong Kong.

## Overview

This repository now contains a working FastAPI prototype for turning Hong Kong AQHI, pollutant, and weather feeds into readable station dashboards, profile-based recommendations, and an interactive agent.

The system is built around three layers:

- `live data pipeline`: fetches and normalizes official AQHI and HKO feeds
- `advisory layer`: produces structured recommendation output from station context plus user profile
- `web app`: exposes dashboard, recommendation, and agent pages through FastAPI

When live upstream feeds fail, the app falls back to local fixture data so the demo remains usable.

## Current Features

- station dashboard covering AQHI, trend, temperature, humidity, rainfall, and wind
- recommendation page and JSON API driven by preset user profiles
- interactive agent page with structured initialization and daily request packages
- OpenRouter model health check and chat endpoint
- live-data caching with automatic fixture fallback
- test coverage for routes, parsers, normalizers, repository behavior, and agent endpoints

## Data Sources

The current pipeline integrates official Hong Kong public feeds:

- current AQHI by station
- AQHI history
- pollutant concentrations
- current weather report
- hourly rainfall
- regional temperature
- regional humidity
- regional wind

See `docs/project_apis_cleaned.txt` (if present) for the original API planning notes.

**⚠️ Note: Some APIs require Hong Kong network environment (VPN to HK may be necessary for access outside Hong Kong).**

## App Routes

- `/` and `/dashboard`: station dashboard
- `/recommendation`: HTML recommendation view
- `/api/recommendation`: JSON recommendation response
- `/agent`: interactive agent UI
- `/api/agent/chat`: structured agent chat endpoint
- `/api/agent/model-status`: OpenRouter connectivity/model status
- `/health`: simple health check

## Project Structure

- `src/app/`: FastAPI app, routes, templates, static assets, and settings
- `src/data_pipeline/`: feed fetchers, parsers, normalizers, and live refresh services
- `src/recommendation/`: recommendation formatter, agent client, schemas, and model status checks
- `src/profiles/`: preset user profiles and structured input schema
- `src/storage/`: station repository, cache, and fixture fallback logic
- `src/domain/`: shared domain models for air quality, weather, stations, and advisories
- `data/fixtures/`: fallback station snapshot used when live feeds are unavailable
- `tests/`: automated tests

## Quick Start

On a fresh checkout, complete [Manual Setup](#manual-setup) through dependency installation first, then use the launchers below.

### 1. Start the backend

```bash
./start_backend.sh
```

What this script does:

- creates `.venv` if it does not exist
- installs dependencies from `requirements.txt` if `uvicorn` is missing
- starts FastAPI at `http://127.0.0.1:8000`

### 2. Open the frontend

```bash
./start_frontend.sh
```

This script checks `/health`, starts the backend in the background if needed, writes logs to `logs/backend.log`, and opens the dashboard in the browser when possible.

### 3. Stop the backend

```bash
./stop_backend.sh
```

## Make Targets

```bash
make setup
make backend
make frontend
make stop
make test
```

`make dev` and `make backend` both start the FastAPI backend. `make frontend` launches the browser-oriented flow.

## Manual Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) first. Run setup from this project root. This project uses an independent `.venv` and keeps `requirements.txt` as its dependency source; it does not use `uv sync` or a second dependency manifest.

For a fresh checkout only, create the environment (`.python-version` selects Python 3.13):

```sh
uv venv --python 3.13 .venv
```

Install dependencies, or update an existing environment after editing `requirements.txt`:

```sh
uv pip install --python .venv/bin/python -r requirements.txt
uv pip check --python .venv/bin/python
.venv/bin/python --version
```

Skip environment creation when `.venv` already exists. uv can download Python 3.13 if it is unavailable locally. `uv pip` does not require pip to be installed inside `.venv`.

Select `.venv/bin/python` in the IDE and use it to run Python scripts. Optional shell activation is `source .venv/bin/activate`; exit with `deactivate`. Keep `.venv/`, `.venv.before-uv-*/`, and credentials out of Git. This requirements-based workflow does not provide a complete transitive lockfile.

Start the backend using the installed environment:

```sh
.venv/bin/python -m uvicorn src.app.main:app --host 127.0.0.1 --port 8000 --reload
```

After this setup, the existing `start_backend.sh` reuses `.venv/bin/uvicorn`. Its fallback installer still uses built-in venv and pip, so complete this uv setup before using the launcher on a fresh checkout.

## Local URLs

- Dashboard: [http://127.0.0.1:8000/dashboard](http://127.0.0.1:8000/dashboard)
- Recommendation demo: [http://127.0.0.1:8000/recommendation?station=Causeway%20Bay&profile=respiratory_patient](http://127.0.0.1:8000/recommendation?station=Causeway%20Bay&profile=respiratory_patient)
- Agent: [http://127.0.0.1:8000/agent](http://127.0.0.1:8000/agent)
- Health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

## OpenRouter Configuration

The interactive agent can run without OpenRouter, but chat responses will fall back to a configuration/error message until a key is provided.

Configuration can come from:

- `.env`
- `openrouter.env`
- `openrouter.txt` in the project root

`openrouter.txt` is the most explicit project-local option. Example:

```bash
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openai/gpt-4.1-mini
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_SITE_URL=http://127.0.0.1:8000
OPENROUTER_APP_NAME=HK Environmental Health Assistant
```

After updating configuration, restart the backend.

## Preset Profiles

The recommendation and agent flows currently ship with three preset profiles:

- `elderly`
- `child`
- `respiratory_patient`

Profile definitions live in [src/profiles/defaults](src/profiles/defaults).

## Testing

Run the full test suite with:

```bash
make test
```

Or:

```bash
.venv/bin/python -m pytest
```

## Current Behavior and Limits

- The recommendation page is currently generated by local rule-based logic, not by an LLM.
- The interactive agent uses OpenRouter only for `/api/agent/chat`.
- Live feed loading is cached for a short TTL to avoid repeated upstream requests.
- If live feeds fail or return unusable content, the app serves fixture data and surfaces the failure in the UI.
- There is no persistent user/session storage yet.
