import asyncio
import re
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import available_timezones

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import espn, schedule, xmltv

DATA_DIR = espn.DATA_DIR
CONFIG_PATH = DATA_DIR / "config.json"
LOGO_DIR = DATA_DIR / "logos"
STATIC = Path(__file__).parent / "static"
lock = asyncio.Lock()
status = {"last_refresh": None, "next_refresh": None, "refreshing": False, "errors": []}
wake = asyncio.Event()   # set to make the refresher re-read settings / restart its timer


class Settings(BaseModel):
    timezone: str = "Europe/London"
    language: str = "en"
    auto_refresh: bool = True
    refresh_hours: float = Field(6, ge=0.25, le=168)
    days_ahead: int = Field(14, ge=1, le=120)
    offline_title: str = "Channel Offline"
    offline_desc: str = "No game scheduled. Next: {next_game}"
    offline_logo: str = ""
    offline_chunk_hours: int = Field(6, ge=1, le=24)
    base_url: str = ""


class Channel(BaseModel):
    id: str
    name: str
    sport: str
    league: str
    team_id: str
    team_name: str
    logo: str = ""
    enabled: bool = True
    pre_minutes: int = Field(0, ge=0, le=720)
    post_minutes: int = Field(0, ge=0, le=720)
    duration_minutes: int | None = Field(None, ge=1, le=1440)
    timezone: str | None = None
    title_format: str | None = None
    desc_format: str | None = None
    offline_title: str | None = None
    offline_desc: str | None = None
    offline_logo: str | None = None
    extra_comps: list[str] = []


class Config(BaseModel):
    settings: Settings = Settings()
    channels: list[Channel] = []


def load_config() -> Config:
    try:
        return Config.model_validate_json(CONFIG_PATH.read_text())
    except (OSError, ValueError):
        return Config()


def save_config(cfg: Config):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_PATH.with_suffix(".tmp")
    tmp.write_text(cfg.model_dump_json(indent=2))
    tmp.replace(CONFIG_PATH)


async def refresh_all(only: Channel | None = None):
    cfg = load_config()
    chans = [only] if only else [c for c in cfg.channels if c.enabled]
    jobs = {}
    for c in chans:   # one fetch per distinct team; merge cup selections
        k = (c.league, c.team_id)
        jobs.setdefault(k, set()).update(c.extra_comps)
    status["refreshing"], status["errors"] = True, []
    try:
        for (lg, tid), comps in jobs.items():
            try:
                await espn.refresh_team(lg, tid, sorted(comps))
            except Exception as e:  # keep going; report in /api/status
                status["errors"].append(f"{lg}/{tid}: {e}")
        status["last_refresh"] = datetime.now(UTC).isoformat()
    finally:
        status["refreshing"] = False


async def refresher():
    first = True
    while True:
        st = load_config().settings
        if not first:
            status["next_refresh"] = None
            if st.auto_refresh:
                delay = st.refresh_hours * 3600
                status["next_refresh"] = datetime.fromtimestamp(time.time() + delay, UTC).isoformat()
                try:
                    await asyncio.wait_for(wake.wait(), delay)
                except TimeoutError:
                    pass
                else:               # settings changed or manual refresh: restart the timer
                    wake.clear()
                    continue
            else:
                await wake.wait()
                wake.clear()
                continue
        first = False
        try:
            async with lock:
                await refresh_all()
        except Exception as e:
            status["errors"].append(str(e))


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(refresher())
    yield
    task.cancel()


app = FastAPI(title="SportEPG", lifespan=lifespan)
LOGO_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/logos", StaticFiles(directory=LOGO_DIR), name="logos")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    if request.url.path.startswith("/logos/"):
        # uploaded images (incl. SVG) must never be able to run script on our origin
        resp.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    return resp


def make_abs(request: Request, cfg: Config):
    base = (cfg.settings.base_url or str(request.base_url)).rstrip("/")
    return lambda u: u if re.match(r"^https?://", u) else f"{base}/{u.lstrip('/')}"


async def programmes_for(cfg: Config, chans: list[Channel]):
    now = datetime.now(UTC)
    out = {}
    s = cfg.settings.model_dump()
    for c in chans:
        entry = espn.cached_team(c.league, c.team_id)
        if entry is None:   # first request before the background refresh got to it
            entry = await espn.refresh_team(c.league, c.team_id, c.extra_comps)
        out[c.id] = schedule.build(c.model_dump(), s, entry["games"], now)
    return out


def xml_response(cfg, chans, progs, request):
    body = xmltv.render([c.model_dump() for c in chans], progs, cfg.settings.model_dump(),
                        make_abs(request, cfg))
    return Response(body, media_type="application/xml")


# ------------------------------------------------------------------ XMLTV

@app.get("/xmltv.xml")
async def xmltv_all(request: Request):
    cfg = load_config()
    chans = [c for c in cfg.channels if c.enabled]
    return xml_response(cfg, chans, await programmes_for(cfg, chans), request)


@app.get("/xmltv/{channel_id}.xml")
async def xmltv_one(channel_id: str, request: Request):
    cfg = load_config()
    chans = [c for c in cfg.channels if c.id == channel_id]
    if not chans:
        raise HTTPException(404, "unknown channel")
    return xml_response(cfg, chans, await programmes_for(cfg, chans), request)


# ------------------------------------------------------------------ API

@app.get("/api/config")
def get_config():
    return load_config()


@app.put("/api/config")
async def put_config(cfg: Config):
    ids = [c.id for c in cfg.channels]
    if len(ids) != len(set(ids)) or any(not re.match(r"^[\w.\-]+$", i) for i in ids):
        raise HTTPException(400, "Channel ids must be unique and contain only letters, digits, . _ -")
    old = {(c.league, c.team_id, tuple(c.extra_comps)) for c in load_config().channels}
    save_config(cfg)
    new = [c for c in cfg.channels if c.enabled and (c.league, c.team_id, tuple(c.extra_comps)) not in old]
    for c in new:     # fetch fixtures for newly added teams straight away
        await espn.refresh_team(c.league, c.team_id, c.extra_comps)
    wake.set()
    return {"ok": True}


@app.get("/api/meta")
def meta():
    return {"leagues": espn.LEAGUES, "cups": espn.SOCCER_CUPS, "sport_defaults": espn.SPORT_DEFAULTS,
            "timezones": sorted(available_timezones())}


@app.get("/api/teams")
async def teams(league: str):
    if league not in espn.LEAGUE_BY_KEY:
        raise HTTPException(404, "unknown league")
    return await espn.get_teams(league)


@app.post("/api/refresh")
async def refresh():
    async with lock:
        await refresh_all()
    wake.set()
    return status


@app.get("/api/status")
def get_status():
    return status


@app.get("/api/preview/{channel_id}")
async def preview(channel_id: str, request: Request):
    cfg = load_config()
    chans = [c for c in cfg.channels if c.id == channel_id]
    if not chans:
        raise HTTPException(404)
    progs = (await programmes_for(cfg, chans))[channel_id]
    tz = schedule.get_tz(chans[0].timezone, cfg.settings.timezone)
    now = datetime.now(UTC)
    return [{"start": p["start"].astimezone(tz).strftime("%a %d %b %H:%M"),
             "end": p["end"].astimezone(tz).strftime("%a %d %b %H:%M"),
             "title": p["title"], "desc": p["desc"], "game": p["game"],
             "live": p["start"] <= now < p["end"]}
            for p in progs if p["end"] > now][:60]


@app.get("/api/summary")
async def summary():
    """Per channel: the game on now or the next one (for the channel cards)."""
    cfg = load_config()
    chans = [c for c in cfg.channels if c.enabled]
    progs = await programmes_for(cfg, chans)
    now = datetime.now(UTC)
    out = {}
    for c in chans:
        tz = schedule.get_tz(c.timezone, cfg.settings.timezone)
        g = next((p for p in progs[c.id] if p["game"] and p["end"] > now), None)
        if g:
            out[c.id] = {"live": g["start"] <= now, "title": g["title"],
                         "when": g["start_utc"].astimezone(tz).strftime("%a %d %b %H:%M")}
    return out


@app.post("/api/logo")
async def upload_logo(request: Request, name: str):
    ext = Path(name).suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"):
        raise HTTPException(400, "unsupported image type")
    data = await request.body()
    if not data or len(data) > 5_000_000:
        raise HTTPException(400, "empty or too large (5MB max)")
    fname = f"{int(time.time())}-{re.sub(r'[^A-Za-z0-9_-]', '', Path(name).stem)[:40]}{ext}"
    (LOGO_DIR / fname).write_bytes(data)
    return {"url": f"/logos/{fname}"}


@app.get("/favicon.png", include_in_schema=False)
def favicon():
    return FileResponse(STATIC / "favicon.png")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")
