import os
import tempfile

# Must be set before the app is imported: DATA_DIR is read at import time.
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="sports-xmltv-test-")

from datetime import UTC, datetime  # noqa: E402

import pytest  # noqa: E402

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def team(tid, name, abbr="", logo=""):
    return {"id": tid, "name": name, "abbr": abbr or name[:3].upper(), "logo": logo}


def game(gid, start, home, away, comp="English Premier League", venue="Emirates Stadium", tv=""):
    """A normalised game dict like espn.normalize() returns."""
    return {"id": gid, "start": start.isoformat() if hasattr(start, "isoformat") else start,
            "home": home, "away": away, "competition": comp, "venue": venue, "tv": tv}


ARSENAL = team("359", "Arsenal", "ARS", "https://img/arsenal.png")
CHELSEA = team("363", "Chelsea", "CHE", "https://img/chelsea.png")


def channel(**kw):
    base = {"id": "arsenal.eng.1", "name": "Arsenal", "sport": "soccer", "league": "eng.1",
            "team_id": "359", "team_name": "Arsenal", "logo": "https://img/arsenal.png"}
    base.update(kw)
    return base


def settings(**kw):
    base = {"timezone": "UTC", "offline_title": "Channel Offline",
            "offline_desc": "No game scheduled. Next: {next_game}", "offline_logo": "",
            "offline_chunk_hours": 6, "days_ahead": 2, "language": "en"}
    base.update(kw)
    return base


@pytest.fixture
def now():
    return NOW
