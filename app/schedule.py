"""Turn a team's fixtures + channel settings into a gap-free list of programmes."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .espn import SPORT_DEFAULTS, SPORT_NAMES

DEFAULT_TITLE = {"soccer": "{home} v {away}"}
FALLBACK_TITLE = "{away} at {home}"


class _Safe(dict):
    def __missing__(self, key):
        return ""


def fmt(template: str, **kw) -> str:
    try:
        return template.format_map(_Safe(**kw)).strip()
    except (ValueError, IndexError, KeyError):
        return template


def get_tz(name: str | None, fallback: str) -> ZoneInfo:
    for n in (name, fallback, "UTC"):
        try:
            return ZoneInfo(n)
        except Exception:
            continue
    return ZoneInfo("UTC")


def _utc(s: str) -> datetime:
    return datetime.fromisoformat(s)


def _next_boundary(t: datetime, tz: ZoneInfo, chunk_hours: int) -> datetime:
    """Next wall-clock boundary (multiples of chunk_hours, local time) after t."""
    local = t.astimezone(tz)
    h = (local.hour // chunk_hours + 1) * chunk_hours
    day = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if h >= 24:
        day += timedelta(days=1)
        h = 0
    nxt = day.replace(hour=h).astimezone(timezone.utc)
    return nxt if nxt > t else t + timedelta(hours=chunk_hours)


def build(channel: dict, settings: dict, games: list[dict], now: datetime) -> list[dict]:
    tz = get_tz(channel.get("timezone"), settings["timezone"])
    sport = channel["sport"]
    team_id = channel["team_id"]
    team_name = channel["team_name"]
    pre = timedelta(minutes=int(channel.get("pre_minutes") or 0))
    post = timedelta(minutes=int(channel.get("post_minutes") or 0))
    dur = timedelta(minutes=int(channel.get("duration_minutes") or SPORT_DEFAULTS.get(sport, 180)))
    title_fmt = channel.get("title_format") or DEFAULT_TITLE.get(sport, FALLBACK_TITLE)
    desc_fmt = channel.get("desc_format") or ""
    off_title = channel.get("offline_title") or settings["offline_title"]
    off_desc = channel.get("offline_desc") if channel.get("offline_desc") is not None \
        else settings["offline_desc"]
    off_icon = channel.get("offline_logo") or settings.get("offline_logo") or channel.get("logo", "")
    chunk = max(1, min(24, int(settings.get("offline_chunk_hours") or 6)))

    sorted_games = sorted(games, key=lambda g: g["start"])
    def when(dt):
        return dt.astimezone(tz).strftime("%a %d %b %H:%M")

    def game_vars(g):
        mine_home = g["home"]["id"] == team_id
        opp = g["away"] if mine_home else g["home"]
        return dict(home=g["home"]["name"], away=g["away"]["name"], home_abbr=g["home"]["abbr"],
                    away_abbr=g["away"]["abbr"], team=team_name, opponent=opp["name"],
                    ha="vs" if mine_home else "at", competition=g["competition"],
                    venue=g["venue"], tv=g["tv"], sport=SPORT_NAMES.get(sport, sport)), opp

    local_now = now.astimezone(tz)
    win_start = local_now.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    win_end = now + timedelta(days=int(settings.get("days_ahead") or 14))

    slots = []
    for g in sorted_games:
        ko = _utc(g["start"])
        s, e = ko - pre, ko + dur + post
        if e <= win_start or s >= win_end:
            continue
        slots.append((s, e, g, ko))

    progs, cursor = [], win_start

    def offline(a, b):
        nxt = next((g for g in sorted_games if _utc(g["start"]) - pre >= b - timedelta(seconds=1)), None)
        if nxt:
            v, _ = game_vars(nxt)
            nxt_txt = f"{fmt(title_fmt, **v)} ({when(_utc(nxt['start']))})"
        else:
            nxt_txt = "TBC"
        desc = fmt(off_desc, team=team_name, next_game=nxt_txt)
        t = a
        while t < b:
            end = min(_next_boundary(t, tz, chunk), b)
            progs.append({"start": t, "end": end, "title": fmt(off_title, team=team_name),
                          "desc": desc, "icon": off_icon, "game": False, "category": []})
            t = end

    for s, e, g, ko in slots:
        s = max(s, cursor)
        if e <= s:
            continue
        if s > cursor:
            offline(cursor, s)
        v, opp = game_vars(g)
        if desc_fmt:
            desc = fmt(desc_fmt, **v)
        else:
            parts = [v["competition"], v["venue"], f"TV: {v['tv']}" if v["tv"] else ""]
            desc = " | ".join(p for p in parts if p)
            desc += f"\nKick-off/start: {when(ko)}"
        progs.append({"start": s, "end": e, "title": fmt(title_fmt, **v), "desc": desc,
                      "icon": opp.get("logo") or channel.get("logo", ""), "game": True,
                      "category": [SPORT_NAMES.get(sport, sport), v["competition"]],
                      "start_utc": ko})
        cursor = e
    if cursor < win_end:
        offline(cursor, win_end)
    return progs
