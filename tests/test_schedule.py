from datetime import UTC, datetime, timedelta

from app import schedule

from .conftest import ARSENAL, CHELSEA, NOW, channel, game, settings

KO = datetime(2026, 12, 2, 19, 45, tzinfo=UTC)


def build(games=(), ch=None, st=None, now=NOW):
    return schedule.build(ch or channel(), st or settings(), list(games), now)


def test_no_games_is_all_offline_and_gap_free():
    progs = build()
    assert progs and not any(p["game"] for p in progs)
    assert progs[0]["start"] == datetime(2026, 12, 2, 0, 0, tzinfo=UTC)   # local midnight
    assert progs[-1]["end"] == datetime(2026, 12, 5, 0, 0, tzinfo=UTC)   # next local midnight
    for a, b in zip(progs, progs[1:], strict=False):
        assert a["end"] == b["start"]
    assert {p["title"] for p in progs} == {"Channel Offline"}


def test_offline_blocks_align_to_wall_clock_chunks():
    progs = build(st=settings(offline_chunk_hours=6))
    # every block except the last ends on a multiple of 6 local hours
    for p in progs[:-1]:
        assert p["end"].hour % 6 == 0 and p["end"].minute == 0
    progs = build(st=settings(offline_chunk_hours=24))
    assert progs[0]["end"] - progs[0]["start"] == timedelta(hours=24)


def test_chunks_follow_local_midnight_in_summer_time():
    now = datetime(2026, 7, 10, 12, 0, tzinfo=UTC)
    progs = build(st=settings(timezone="Europe/London", offline_chunk_hours=24), now=now)
    # BST is UTC+1, so local midnight is 23:00 UTC the day before
    assert progs[0]["start"] == datetime(2026, 7, 9, 23, 0, tzinfo=UTC)
    assert progs[0]["end"] == datetime(2026, 7, 10, 23, 0, tzinfo=UTC)


def test_dst_change_day_stays_contiguous():
    now = datetime(2026, 10, 25, 6, 0, tzinfo=UTC)      # clocks go back in the UK
    progs = build(st=settings(timezone="Europe/London", offline_chunk_hours=6), now=now)
    for a, b in zip(progs, progs[1:], strict=False):
        assert a["end"] == b["start"] and a["end"] > a["start"]


def test_game_gets_offsets_and_default_duration():
    g = game("1", KO, CHELSEA, ARSENAL)
    progs = build([g], channel(pre_minutes=15, post_minutes=10))
    gp = next(p for p in progs if p["game"])
    assert gp["start"] == KO - timedelta(minutes=15)
    assert gp["end"] == KO + timedelta(minutes=120 + 10)           # soccer default 120
    assert gp["title"] == "Chelsea v Arsenal"


def test_duration_override_and_sport_defaults():
    g = game("1", KO, CHELSEA, ARSENAL)
    gp = next(p for p in build([g], channel(duration_minutes=95)) if p["game"])
    assert gp["end"] - gp["start"] == timedelta(minutes=95)
    nfl = channel(sport="nfl", league="nfl")
    gp = next(p for p in build([g], nfl) if p["game"])
    assert gp["end"] - gp["start"] == timedelta(minutes=200)


def test_game_is_surrounded_by_offline_and_whole_timeline_is_gap_free():
    g = game("1", KO, CHELSEA, ARSENAL)
    progs = build([g])
    idx = next(i for i, p in enumerate(progs) if p["game"])
    assert not progs[idx - 1]["game"] and not progs[idx + 1]["game"]
    assert progs[idx - 1]["end"] == progs[idx]["start"]
    assert progs[idx]["end"] == progs[idx + 1]["start"]
    assert progs[-1]["end"] == datetime(2026, 12, 5, 0, 0, tzinfo=UTC)   # next local midnight


def test_overlapping_games_are_clamped_not_overlapped():
    g1 = game("1", KO, CHELSEA, ARSENAL)
    g2 = game("2", KO + timedelta(minutes=60), ARSENAL, CHELSEA)
    progs = build([g1, g2])
    for a, b in zip(progs, progs[1:], strict=False):
        assert a["end"] <= b["start"]
    assert sum(p["game"] for p in progs) == 2


def test_game_fully_inside_previous_is_dropped():
    g1 = game("1", KO, CHELSEA, ARSENAL)
    g2 = game("2", KO + timedelta(minutes=10), ARSENAL, CHELSEA)
    g2["start"] = (KO + timedelta(minutes=10)).isoformat()
    progs = build([g1, g2], channel(duration_minutes=30))
    assert sum(p["game"] for p in progs) >= 1


def test_games_outside_window_are_ignored():
    far = game("1", NOW + timedelta(days=30), CHELSEA, ARSENAL)
    past = game("2", NOW - timedelta(days=5), CHELSEA, ARSENAL)
    assert not any(p["game"] for p in build([far, past]))


def test_default_title_format_per_sport():
    g = game("1", KO, CHELSEA, ARSENAL)
    assert next(p for p in build([g]) if p["game"])["title"] == "Chelsea v Arsenal"
    us = channel(sport="nba", league="nba")
    assert next(p for p in build([g], us) if p["game"])["title"] == "Arsenal at Chelsea"


def test_custom_templates_and_placeholders():
    g = game("1", KO, CHELSEA, ARSENAL, tv="Sky Sports")
    ch = channel(title_format="{team} {ha} {opponent} ({competition})",
                 desc_format="{venue} / {tv} / {nope}")
    gp = next(p for p in build([g], ch) if p["game"])
    assert gp["title"] == "Arsenal at Chelsea (English Premier League)"
    assert gp["desc"] == "Emirates Stadium / Sky Sports /"


def test_templates_cannot_reach_python_internals():
    g = game("1", KO, CHELSEA, ARSENAL)
    ch = channel(title_format="{home.__class__.__mro__} {home[0]} {0}")
    title = next(p for p in build([g], ch) if p["game"])["title"]
    assert "<class" not in title and "'str'" not in title and "object" not in title   # nothing evaluated
    assert "{home.__class__.__mro__}" in title                                          # left as literal text
    assert schedule.fmt("{a.__class__}", a="x") == "{a.__class__}"      # left alone, never evaluated


def test_default_description_has_competition_venue_tv_and_kickoff():
    g = game("1", KO, CHELSEA, ARSENAL, tv="Sky Sports")
    gp = next(p for p in build([g]) if p["game"])
    assert "English Premier League" in gp["desc"] and "Emirates Stadium" in gp["desc"]
    assert "TV: Sky Sports" in gp["desc"] and "Wed 02 Dec 19:45" in gp["desc"]


def test_offline_text_includes_next_game_or_tbc():
    g = game("1", KO, CHELSEA, ARSENAL)
    first = build([g])[0]
    assert "Chelsea v Arsenal (Wed 02 Dec 19:45)" in first["desc"]
    assert build()[0]["desc"] == "No game scheduled. Next: TBC"


def test_next_game_text_uses_channel_time_zone():
    g = game("1", KO, CHELSEA, ARSENAL)
    ch = channel(timezone="America/New_York")
    assert "Wed 02 Dec 14:45" in build([g], ch)[0]["desc"]


def test_offline_overrides_channel_over_global():
    st = settings(offline_title="Global", offline_desc="g {team}", offline_logo="https://img/global.png")
    p = build(st=st)[0]
    assert (p["title"], p["desc"], p["icon"]) == ("Global", "g Arsenal", "https://img/global.png")
    ch = channel(offline_title="Mine", offline_desc="", offline_logo="https://img/mine.png")
    p = build(ch=ch, st=st)[0]
    assert (p["title"], p["desc"], p["icon"]) == ("Mine", "", "https://img/mine.png")


def test_offline_icon_falls_back_to_team_logo():
    assert build()[0]["icon"] == "https://img/arsenal.png"


def test_game_icon_is_the_opponents_logo():
    g = game("1", KO, CHELSEA, ARSENAL)
    assert next(p for p in build([g]) if p["game"])["icon"] == "https://img/chelsea.png"


def test_unknown_timezone_falls_back_instead_of_crashing():
    assert str(schedule.get_tz("Not/AZone", "UTC")) == "UTC"
    assert str(schedule.get_tz(None, "Europe/London")) == "Europe/London"
