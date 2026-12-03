import asyncio

import pytest

from app import espn


def event(eid="1", date="2026-12-06T16:30Z", status="STATUS_SCHEDULED", time_valid=True,
          season_type="1", venue="Emirates Stadium", broadcasts=None, geo=None, competitors=None):
    comps = competitors if competitors is not None else [
        {"homeAway": "home", "id": "359", "team": {"id": "359", "displayName": "Arsenal", "abbreviation": "ARS",
                                                   "logos": [{"href": "https://l/dark.png", "rel": ["full", "dark"]},
                                                             {"href": "https://l/a.png", "rel": ["full", "default"]}]}},
        {"homeAway": "away", "id": "363", "team": {"id": "363", "displayName": "Chelsea", "abbreviation": "CHE",
                                                   "logo": "https://l/c.png"}},
    ]
    return {"id": eid, "date": date, "seasonType": {"id": season_type},
            "competitions": [{"date": date, "timeValid": time_valid, "venue": {"fullName": venue},
                              "status": {"type": {"name": status}}, "competitors": comps,
                              "broadcasts": broadcasts or [], "geoBroadcasts": geo or []}]}


def test_normalize_happy_path():
    g = espn.normalize(event(), "English Premier League")
    assert g["id"] == "1" and g["start"] == "2026-12-06T16:30:00+00:00"
    assert g["home"] == {"id": "359", "name": "Arsenal", "abbr": "ARS", "logo": "https://l/a.png"}
    assert g["away"]["logo"] == "https://l/c.png"
    assert g["competition"] == "English Premier League" and g["venue"] == "Emirates Stadium"


@pytest.mark.parametrize("status", ["STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_SUSPENDED"])
def test_normalize_skips_games_that_wont_be_played(status):
    assert espn.normalize(event(status=status), "x") is None


def test_normalize_skips_unconfirmed_times_and_broken_events():
    assert espn.normalize(event(time_valid=False), "x") is None
    assert espn.normalize({"id": "1", "competitions": []}, "x") is None
    assert espn.normalize(event(competitors=[]), "x") is None
    one_side = event()["competitions"][0]["competitors"][:1]
    assert espn.normalize(event(competitors=one_side), "x") is None


def test_normalize_marks_playoffs():
    assert espn.normalize(event(season_type="3"), "NFL")["competition"] == "NFL Playoffs"
    assert espn.normalize(event(season_type="2"), "NFL")["competition"] == "NFL"


def test_normalize_collects_unique_broadcasters():
    ev = event(broadcasts=[{"names": ["ESPN", "ABC"]}], geo=[{"media": {"shortName": "ESPN"}},
                                                             {"media": {"shortName": "TNT"}}])
    assert espn.normalize(ev, "x")["tv"] == "ESPN, ABC, TNT"


def test_parse_dt_handles_z_suffix_and_offsets():
    assert espn._parse_dt("2026-12-06T16:30Z").isoformat() == "2026-12-06T16:30:00+00:00"
    assert espn._parse_dt("2026-12-06T17:30:00+01:00").isoformat() == "2026-12-06T16:30:00+00:00"


@pytest.fixture
def fake_api(monkeypatch, tmp_path):
    monkeypatch.setattr(espn, "CACHE_DIR", tmp_path)
    calls = []

    async def fake_get(url, params=None):
        calls.append((url, params))
        return responses.get((url.split("/sports/")[1], tuple(sorted((params or {}).items()))))

    responses = {}
    monkeypatch.setattr(espn, "_get", fake_get)
    return calls, responses


def run(coro):
    return asyncio.run(coro)


def test_soccer_fetches_results_and_fixtures_and_dedupes(fake_api):
    calls, responses = fake_api
    past, upcoming = event("1", "2026-11-29T16:30Z"), event("2", "2026-12-06T16:30Z")
    responses[("soccer/eng.1/teams/359/schedule", ())] = {"events": [past, upcoming]}
    responses[("soccer/eng.1/teams/359/schedule", (("fixture", "true"),))] = {"events": [upcoming]}
    games = run(espn.fetch_team_games("eng.1", "359"))
    assert [g["id"] for g in games] == ["1", "2"]
    assert len(calls) == 2


def test_us_sports_fetch_regular_season_and_playoffs(fake_api):
    calls, responses = fake_api
    responses[("football/nfl/teams/12/schedule", (("seasontype", "2"),))] = {"events": [event("1")]}
    responses[("football/nfl/teams/12/schedule", (("seasontype", "3"),))] = {"events": [event("2", season_type="3")]}
    games = run(espn.fetch_team_games("nfl", "12"))
    assert {g["competition"] for g in games} == {"NFL", "NFL Playoffs"}


def test_cup_games_are_merged_only_for_selected_competitions(fake_api):
    calls, responses = fake_api
    responses[("soccer/eng.1/teams/359/schedule", ())] = {"events": [event("1")]}
    responses[("soccer/uefa.champions/teams/359/schedule", (("fixture", "true"),))] = {"events": [event("9")]}
    entry = run(espn.refresh_team("eng.1", "359", ["uefa.champions", "bogus.comp"]))
    assert {g["id"] for g in entry["games"]} == {"1", "9"}
    assert not any("bogus" in url for url, _ in calls)
    assert espn.cached_team("eng.1", "359")["games"] == entry["games"]


def test_api_outage_keeps_previous_cache(fake_api):
    calls, responses = fake_api
    responses[("soccer/eng.1/teams/359/schedule", ())] = {"events": [event("1")]}
    run(espn.refresh_team("eng.1", "359", []))
    responses.clear()                                  # ESPN now returns nothing / errors
    entry = run(espn.refresh_team("eng.1", "359", []))
    assert [g["id"] for g in entry["games"]] == ["1"]


def test_get_teams_parses_sorts_and_caches(fake_api):
    calls, responses = fake_api
    raw = [{"team": {"id": "2", "displayName": "Zeta", "abbreviation": "ZET", "logos": [{"href": "z.png"}]}},
           {"team": {"id": "1", "displayName": "Alpha", "abbreviation": "ALP"}}]
    responses[("soccer/eng.1/teams", (("limit", 500),))] = {"sports": [{"leagues": [{"teams": raw}]}]}
    teams = run(espn.get_teams("eng.1"))
    assert [t["name"] for t in teams] == ["Alpha", "Zeta"] and teams[1]["logo"] == "z.png"
    run(espn.get_teams("eng.1"))
    assert len(calls) == 1                              # second call served from cache


def test_every_league_has_a_known_sport_default():
    for lg in espn.LEAGUES:
        assert lg["sport"] in espn.SPORT_DEFAULTS and lg["sport"] in espn.SPORT_NAMES
    assert {"eng.1", "eng.2", "nfl", "mlb", "nba", "nhl"} <= set(espn.LEAGUE_BY_KEY)
