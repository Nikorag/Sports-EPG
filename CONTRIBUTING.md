# Contributing to SportEPG

Thanks for helping. SportEPG is small on purpose: a FastAPI app, a single-page UI with no build step, and
a Docker image. The rule of thumb is: **the guide must always be valid XMLTV with no gaps**, and **the UI
must work on a phone**.

## Ways to help

- **Report a bug** or **suggest a feature** with the [issue templates](https://github.com/Nikorag/Sports-EPG/issues/new/choose).
  Please blank out playlist URLs, server addresses and API keys.
- **Add a league or competition.** Most are a one-line change in `app/espn.py` (`LEAGUES` or `SOCCER_CUPS`).
  Check the ESPN code returns data first, for example
  `https://site.api.espn.com/apis/site/v2/sports/soccer/<code>/teams`.
- **Improve the docs.** The README's configuration tables should always match the app.

## Setup

You need Python 3.12 or newer, or just Docker.

```sh
git clone https://github.com/Nikorag/Sports-EPG.git && cd Sports-EPG
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
DATA_DIR=./data uvicorn app.main:app --reload --port 8080   # http://localhost:8080
```

To try the container itself, build it from your checkout rather than pulling the published image:

```sh
docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build
```

Before you push:

```sh
ruff check .          # lint (includes bandit-style security rules)
pytest --cov          # unit and API tests; CI requires 85% coverage
bandit -r app -c pyproject.toml
pip-audit -r requirements.txt
```

## Project layout

| Path | What's in it |
|---|---|
| `app/espn.py` | ESPN client: league list, team lists, fixtures, normalising events, the disk cache |
| `app/schedule.py` | Turns fixtures + channel settings into a gap-free list of programmes |
| `app/xmltv.py` | Renders programmes as XMLTV |
| `app/main.py` | FastAPI app: config, API, XMLTV endpoints, background refresher, logo upload |
| `app/static/` | The web UI (`index.html`, no build step) and favicon |
| `tests/` | pytest suite; ESPN is always mocked, tests never touch the network |
| `entrypoint.sh` | Fixes `/data` ownership, then drops privileges |

## Tests

Tests live in `tests/` and run with pytest. They never call ESPN: `espn._get` and `espn.refresh_team`
are mocked. When you change scheduling logic, add a test with a fixed `now` so it's deterministic.

## Pull requests

Open an issue first for anything big. Keep PRs focused, fill in the template, and make sure CI is green.
