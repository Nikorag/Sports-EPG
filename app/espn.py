"""ESPN public API client: team lists and fixtures for every supported league."""
import asyncio
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

DATA_DIR = Path(os.environ.get("DATA_DIR", "./data"))
CACHE_DIR = DATA_DIR / "cache"
BASE = "https://site.api.espn.com/apis/site/v2/sports"


def _l(key, path, sport, label, group):
    return {"key": key, "path": path, "sport": sport, "label": label, "group": group}


LEAGUES = [
    _l("eng.1", "soccer/eng.1", "soccer", "English Premier League", "Soccer"),
    _l("eng.2", "soccer/eng.2", "soccer", "English Championship", "Soccer"),
    _l("eng.3", "soccer/eng.3", "soccer", "English League One", "Soccer"),
    _l("eng.4", "soccer/eng.4", "soccer", "English League Two", "Soccer"),
    _l("eng.5", "soccer/eng.5", "soccer", "English National League", "Soccer"),
    _l("sco.1", "soccer/sco.1", "soccer", "Scottish Premiership", "Soccer"),
    _l("esp.1", "soccer/esp.1", "soccer", "Spanish La Liga", "Soccer"),
    _l("ger.1", "soccer/ger.1", "soccer", "German Bundesliga", "Soccer"),
    _l("ita.1", "soccer/ita.1", "soccer", "Italian Serie A", "Soccer"),
    _l("fra.1", "soccer/fra.1", "soccer", "French Ligue 1", "Soccer"),
    _l("usa.1", "soccer/usa.1", "soccer", "MLS", "Soccer"),
    _l("nfl", "football/nfl", "nfl", "NFL", "American Football"),
    _l("mlb", "baseball/mlb", "mlb", "MLB", "Baseball"),
    _l("nba", "basketball/nba", "nba", "NBA", "Basketball"),
    _l("nhl", "hockey/nhl", "nhl", "NHL", "Ice Hockey"),
]
LEAGUE_BY_KEY = {lg["key"]: lg for lg in LEAGUES}

# Extra competitions a soccer team may also play in (fetched from the same per-team schedule endpoint).
SOCCER_CUPS = {
    "eng.fa": "FA Cup",
    "eng.league_cup": "EFL Cup",
    "uefa.champions": "Champions League",
    "uefa.europa": "Europa League",
    "uefa.europa.conf": "Conference League",
}

# Sensible "on air" lengths in minutes, used when a channel has no override.
SPORT_DEFAULTS = {"soccer": 120, "nfl": 200, "mlb": 190, "nba": 150, "nhl": 150}
SPORT_NAMES = {"soccer": "Soccer", "nfl": "American Football", "mlb": "Baseball",
               "nba": "Basketball", "nhl": "Ice Hockey"}

_client: httpx.AsyncClient | None = None
_sem = asyncio.Semaphore(6)


def client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=25, headers={"User-Agent": "sports-xmltv/1.0"},
                                    follow_redirects=True)
    return _client


async def _get(url: str, params: dict | None = None) -> dict | None:
    for attempt in range(3):
        try:
            async with _sem:
                r = await client().get(url, params=params)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (400, 404):
                return None
        except (httpx.HTTPError, ValueError):
            pass
        await asyncio.sleep(1.5 * (attempt + 1))
    return None


def _read(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj))
    tmp.replace(path)


def _logo(team: dict) -> str:
    if team.get("logo"):
        return team["logo"]
    logos = team.get("logos") or []
    for lg in logos:
        if "default" in (lg.get("rel") or []):
            return lg["href"]
    return logos[0]["href"] if logos else ""


# ---------------------------------------------------------------- teams

async def get_teams(league_key: str, force: bool = False) -> list[dict]:
    league = LEAGUE_BY_KEY[league_key]
    path = CACHE_DIR / f"teams_{league_key}.json"
    cached = _read(path)
    if cached and not force and time.time() - cached["at"] < 7 * 86400:
        return cached["teams"]
    data = await _get(f"{BASE}/{league['path']}/teams", {"limit": 500})
    if not data:
        return cached["teams"] if cached else []
    raw = data["sports"][0]["leagues"][0]["teams"]
    teams = [{"id": str(t["team"]["id"]), "name": t["team"]["displayName"],
              "abbr": t["team"].get("abbreviation", ""), "logo": _logo(t["team"])}
             for t in raw]
    teams.sort(key=lambda t: t["name"])
    _write(path, {"at": time.time(), "teams": teams})
    return teams


# ---------------------------------------------------------------- games

def _parse_dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)


def _broadcast(comp: dict) -> str:
    names = []
    for b in comp.get("broadcasts") or []:
        names += b.get("names") or []
    for b in comp.get("geoBroadcasts") or []:
        n = (b.get("media") or {}).get("shortName")
        if n:
            names.append(n)
    seen = []
    for n in names:
        if n not in seen:
            seen.append(n)
    return ", ".join(seen)


def normalize(ev: dict, competition: str) -> dict | None:
    comps = ev.get("competitions") or []
    if not comps:
        return None
    comp = comps[0]
    status = ((comp.get("status") or ev.get("status") or {}).get("type") or {}).get("name", "")
    if status in ("STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_CANCELLED", "STATUS_SUSPENDED"):
        return None
    if comp.get("timeValid") is False or ev.get("timeValid") is False:
        return None
    date = comp.get("date") or ev.get("date")
    if not date:
        return None
    sides = {}
    for c in comp.get("competitors") or []:
        t = c.get("team") or {}
        sides[c.get("homeAway")] = {"id": str(t.get("id", c.get("id"))),
                                    "name": t.get("displayName") or t.get("name", "TBD"),
                                    "abbr": t.get("abbreviation", ""), "logo": _logo(t)}
    if "home" not in sides or "away" not in sides:
        return None
    venue = (comp.get("venue") or {}).get("fullName", "")
    if (ev.get("seasonType") or {}).get("id") == "3" or (ev.get("seasonType") or {}).get("type") == 3:
        competition += " Playoffs"
    return {"id": str(ev["id"]), "start": _parse_dt(date).isoformat(), "home": sides["home"],
            "away": sides["away"], "competition": competition, "venue": venue,
            "tv": _broadcast(comp)}


async def _team_events(league: dict, team_id: str) -> list[dict]:
    url = f"{BASE}/{league['path']}/teams/{team_id}/schedule"
    if league["sport"] == "soccer":
        variants = [None, {"fixture": "true"}]       # results + upcoming fixtures
    else:
        variants = [{"seasontype": "2"}, {"seasontype": "3"}]  # regular season + playoffs
    out = []
    for res in await asyncio.gather(*[_get(url, v) for v in variants]):
        out += (res or {}).get("events") or []
    return out


async def fetch_team_games(league_key: str, team_id: str) -> list[dict]:
    league = LEAGUE_BY_KEY[league_key]
    games = {}
    for ev in await _team_events(league, team_id):
        g = normalize(ev, league["label"])
        if g:
            games[g["id"]] = g
    return sorted(games.values(), key=lambda g: g["start"])


async def fetch_cup_games(code: str, team_id: str) -> list[dict]:
    """A team's games in another competition (cup / European), same schedule endpoint."""
    url = f"{BASE}/soccer/{code}/teams/{team_id}/schedule"
    out = []
    for res in await asyncio.gather(_get(url), _get(url, {"fixture": "true"})):
        for ev in (res or {}).get("events") or []:
            g = normalize(ev, SOCCER_CUPS.get(code, code))
            if g:
                out.append(g)
    return out


async def refresh_team(league_key: str, team_id: str, extra_comps: list[str]) -> dict:
    """Refresh and cache all games for one team (league + chosen cup competitions)."""
    games = {g["id"]: g for g in await fetch_team_games(league_key, team_id)}
    ok = bool(games)
    for code in extra_comps:
        if code in SOCCER_CUPS:
            for g in await fetch_cup_games(code, team_id):
                games[g["id"]] = g
    old = _read(CACHE_DIR / f"team_{league_key}_{team_id}.json")
    if not ok and old:       # API hiccup: keep what we had
        return old
    entry = {"at": time.time(), "games": sorted(games.values(), key=lambda g: g["start"])}
    _write(CACHE_DIR / f"team_{league_key}_{team_id}.json", entry)
    return entry


def cached_team(league_key: str, team_id: str) -> dict | None:
    return _read(CACHE_DIR / f"team_{league_key}_{team_id}.json")
