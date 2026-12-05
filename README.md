# AirHelper

AirHelper is a FastAPI prototype for checking Hong Kong’s Air Quality Health Index (AQHI) and weather before planning outdoor activity. It combines public monitoring data with preset health profiles to explain station conditions and generate activity guidance.

## Features

- Station dashboard with current AQHI, recent trends, temperature, humidity, rainfall, and wind.
- Rule-based recommendations for children, older adults, and people with respiratory conditions, available as a web page and a JSON API.
- Interactive chat that sends a selected station, user profile, and recent conversation to an OpenRouter model when configured.
- In-memory caching with a labeled fixture snapshot when the live AQHI feed yields no usable station data.

Air quality and pollutant data come from Hong Kong’s Environmental Protection Department. Weather data come from the Hong Kong Observatory. [EPD AQHI](https://www.aqhi.gov.hk/) · [Hong Kong Observatory](https://www.hko.gov.hk/)

## Run locally

Install uv. The project uses Python 3.13, which uv can download automatically. [uv installation](https://docs.astral.sh/uv/getting-started/installation/)

From the repository root:

```sh
uv sync --locked
uv run --locked uvicorn src.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open the [station dashboard](http://127.0.0.1:8000/dashboard) and select a station’s recommendation. The [agent](http://127.0.0.1:8000/agent) and [API reference](http://127.0.0.1:8000/docs) are also available. Press Ctrl+C to stop the server.

### Optional chat configuration

On a fresh checkout, copy [`.env.example`](.env.example) to `.env` with `cp .env.example .env`. Set `OPENROUTER_API_KEY`, optionally change `OPENROUTER_MODEL`, and restart the server. The dashboard and rule-based recommendations work without a key.

## Tests

```sh
uv run --locked python -m pytest
```

The suite covers feed parsing and normalization, repository caching and fallback, and the dashboard, recommendation, and agent routes. It uses stubs for the upstream feeds and OpenRouter.

## Project layout

| Path | Role |
| --- | --- |
| `src/app/` | FastAPI routes, templates, and browser assets |
| `src/data_pipeline/` | Public feed retrieval, parsing, and normalization |
| `src/domain/`, `src/storage/` | Shared data models and the cached station repository |
| `src/profiles/`, `src/recommendation/` | Preset profiles, recommendation rules, and OpenRouter integration |
| `data/fixtures/` | Bundled fallback station data |
| `tests/` | Automated tests |

## Status and limitations

- AirHelper began as a course-project demo. Its guidance is for informational use only and should not guide medical decisions.
- Upstream outages can leave some fields blank or cause the app to display an older fixture snapshot. The dashboard labels the fallback when it is active.
- Chat availability depends on OpenRouter. When enabled, chat input and profile details are sent to the provider. The app has no persistent account or conversation storage.

## AI assistance

AI tools assisted with development and documentation.
