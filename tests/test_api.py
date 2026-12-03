import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app import espn, main

from .conftest import ARSENAL, CHELSEA, channel, game


def ch(**kw):
    return channel(**kw)


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(espn, "CACHE_DIR", tmp_path / "cache")
    kickoff = datetime.now(UTC) + timedelta(hours=5)
    games = [game("1", kickoff, CHELSEA, ARSENAL, tv="Sky")]
    refreshed = []

    async def fake_refresh(league, team_id, comps):
        refreshed.append((league, team_id, list(comps)))
        return {"at": 0, "games": games}

    monkeypatch.setattr(espn, "refresh_team", fake_refresh)
    monkeypatch.setattr(espn, "cached_team", lambda league, tid: None)
    c = TestClient(main.app)         # no `with`: skips the lifespan, so no background refresher
    c.refreshed = refreshed
    return c


def put(client, channels, **settings):
    return client.put("/api/config", json={"settings": settings, "channels": channels})


def test_status_and_meta(client):
    assert client.get("/api/status").json()["refreshing"] is False
    meta = client.get("/api/meta").json()
    assert {lg["key"] for lg in meta["leagues"]} >= {"eng.1", "eng.2", "nfl", "mlb", "nba", "nhl"}
    assert "Europe/London" in meta["timezones"] and "eng.fa" in meta["cups"]


def test_gui_is_served_with_security_headers(client):
    r = client.get("/")
    assert r.status_code == 200 and "SportEPG" in r.text
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"


def test_default_config_then_roundtrip(client):
    cfg = client.get("/api/config").json()
    assert cfg["channels"] == [] and cfg["settings"]["offline_title"] == "Channel Offline"
    assert cfg["settings"]["auto_refresh"] is True
    assert put(client, [ch(pre_minutes=15)], offline_title="Nope!", refresh_hours=1.5).status_code == 200
    saved = client.get("/api/config").json()
    assert saved["channels"][0]["pre_minutes"] == 15
    assert saved["settings"]["offline_title"] == "Nope!" and saved["settings"]["refresh_hours"] == 1.5


def test_adding_a_team_fetches_its_fixtures_immediately(client):
    put(client, [ch(extra_comps=["eng.fa"])])
    assert client.refreshed == [("eng.1", "359", ["eng.fa"])]
    client.refreshed.clear()
    put(client, [ch(extra_comps=["eng.fa"])])           # unchanged: no refetch
    assert client.refreshed == []


@pytest.mark.parametrize("bad_id", ["has space", "../etc/passwd", "a/b", "", "semi;colon", "x<y>"])
def test_channel_ids_are_validated(client, bad_id):
    assert put(client, [ch(id=bad_id)]).status_code == 400


@pytest.mark.parametrize("bad", [{"pre_minutes": -5}, {"post_minutes": -1}, {"pre_minutes": 100000},
                                 {"duration_minutes": 0}, {"duration_minutes": -30}])
def test_timing_bounds_are_enforced(client, bad):
    assert put(client, [ch(**bad)]).status_code == 422


def test_duplicate_channel_ids_rejected(client):
    assert put(client, [ch(), ch(team_id="363")]).status_code == 400


@pytest.mark.parametrize("settings", [{"refresh_hours": 0.01}, {"refresh_hours": 9999},
                                      {"days_ahead": 0}, {"offline_chunk_hours": 99}])
def test_setting_bounds_are_enforced(client, settings):
    assert put(client, [], **settings).status_code == 422


def test_xmltv_all_and_single_channel(client):
    put(client, [ch(), ch(id="chelsea.eng.1", name="Chelsea", team_id="363", team_name="Chelsea", enabled=False)])
    r = client.get("/xmltv.xml")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/xml")
    root = ET.fromstring(r.content)
    assert [c.get("id") for c in root.findall("channel")] == ["arsenal.eng.1"]     # disabled one omitted
    titles = [p.find("title").text for p in root.findall("programme")]
    assert "Chelsea v Arsenal" in titles and "Channel Offline" in titles
    one = ET.fromstring(client.get("/xmltv/chelsea.eng.1.xml").content)             # but reachable directly
    assert [c.get("id") for c in one.findall("channel")] == ["chelsea.eng.1"]


def test_unknown_channel_is_404(client):
    assert client.get("/xmltv/nope.xml").status_code == 404
    assert client.get("/api/preview/nope").status_code == 404


def test_relative_logo_urls_use_configured_base_url(client):
    put(client, [ch(logo="/logos/a.png")], base_url="http://tv.lan:8080/")
    root = ET.fromstring(client.get("/xmltv.xml").content)
    assert root.find("channel/icon").get("src") == "http://tv.lan:8080/logos/a.png"


def test_preview_and_summary(client):
    put(client, [ch()])
    prev = client.get("/api/preview/arsenal.eng.1").json()
    assert any(p["game"] and p["title"] == "Chelsea v Arsenal" for p in prev)
    assert client.get("/api/summary").json()["arsenal.eng.1"]["title"] == "Chelsea v Arsenal"


def test_teams_endpoint_rejects_unknown_league(client):
    assert client.get("/api/teams?league=../../etc").status_code == 404


PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


def test_logo_upload_and_serving_is_sandboxed(client):
    r = client.post("/api/logo?name=my crest!.PNG", content=PNG)
    assert r.status_code == 200
    url = r.json()["url"]
    assert url.startswith("/logos/") and url.endswith(".png")      # extension is normalised to lower case
    served = client.get(url)
    assert served.status_code == 200 and served.content == PNG
    assert "sandbox" in served.headers["content-security-policy"]
    assert served.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("name", ["evil.html", "evil.php", "noext", "x.png.exe", "../../etc/passwd"])
def test_logo_upload_rejects_non_images(client, name):
    assert client.post(f"/api/logo?name={name}", content=PNG).status_code == 400


def test_logo_upload_rejects_empty_and_oversized(client):
    assert client.post("/api/logo?name=a.png", content=b"").status_code == 400
    assert client.post("/api/logo?name=a.png", content=b"0" * 5_000_001).status_code == 400


def test_logo_filename_cannot_escape_the_logo_dir(client):
    r = client.post("/api/logo?name=..%2F..%2Fescape.png", content=PNG)
    assert r.status_code == 200
    name = r.json()["url"][len("/logos/"):]
    assert "/" not in name and (main.LOGO_DIR / name).exists()
    assert not (main.LOGO_DIR.parent / "escape.png").exists()


def test_favicon_is_served(client):
    r = client.get("/favicon.png")
    assert r.status_code == 200 and r.content.startswith(b"\x89PNG")
