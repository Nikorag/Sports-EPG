<p align="center">
  <img src="docs/assets/logo.png" alt="SportEPG logo" width="220" />
</p>

<h1 align="center">SportEPG</h1>

<p align="center">
  <b>A live XMLTV guide for your sports teams: one channel per team, showing their games and a "Channel Offline" slot in between.</b><br />
  Premier League, Championship and more, plus NFL, MLB, NBA and NHL. Pick your teams in a phone-friendly web UI, run it in Docker, point your IPTV app at one URL.
</p>

<p align="center">
  <a href="https://github.com/Nikorag/Sports-EPG/actions/workflows/test.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Nikorag/Sports-EPG/test.yml?branch=main&label=tests" /></a>
  <a href="https://github.com/Nikorag/Sports-EPG/actions/workflows/security.yml"><img alt="Security" src="https://img.shields.io/github/actions/workflow/status/Nikorag/Sports-EPG/security.yml?branch=main&label=security" /></a>
  <a href="https://github.com/Nikorag/Sports-EPG/actions/workflows/codeql.yml"><img alt="CodeQL" src="https://img.shields.io/github/actions/workflow/status/Nikorag/Sports-EPG/codeql.yml?branch=main&label=codeql" /></a>
  <a href="https://github.com/Nikorag/Sports-EPG/releases"><img alt="Release" src="https://img.shields.io/github/v/release/Nikorag/Sports-EPG?sort=semver&color=2563eb" /></a>
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-green" /></a>
  <a href="https://ko-fi.com/nikorag"><img alt="Support on Ko-fi" src="https://img.shields.io/badge/Ko--fi-support-ff5e5b?logo=ko-fi&logoColor=white" /></a>
  <a href="https://github.com/Nikorag/Sports-EPG/pkgs/container/sports-epg"><img alt="Docker image on GHCR" src="https://img.shields.io/badge/ghcr.io-sports--epg-2496ed?logo=docker&logoColor=white" /></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-%E2%89%A53.12-3776ab?logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" />
  <img alt="Format: XMLTV" src="https://img.shields.io/badge/format-XMLTV-lightgrey" />
</p>

---

## What it does

SportEPG is for people who run their own IPTV setup and want a **placeholder channel for a team** that actually tells you when the team is playing. Each team you choose becomes a channel in an XMLTV guide:

1. **Games appear as programmes.** "Brentford v Arsenal", with the competition, venue and TV channel in the description, and the opponent's badge as the programme icon.
2. **Everything else is "Channel Offline".** The gaps are filled automatically, so the guide never has holes. The offline description can tell you what is coming next: *"No game scheduled. Next: Tottenham Hotspur v Arsenal (Sun 06 Dec 16:30)"*.
3. **You control the timing.** Start the programme 15 minutes before kick-off, keep it on for 10 minutes after the expected end, override the game length, and choose the time zone per channel.
4. **It is always current.** The XML is built on every request from cached fixtures, and the fixtures refresh in the background on an interval you choose.

It runs entirely on your own hardware. There is no account and no API key: fixtures come from ESPN's public API, and nothing is sent anywhere except requests to ESPN for fixtures and team lists.

## Screenshots

<p align="center">
  <img src="docs/assets/screenshot-channels.png" alt="Channels: your guide URL, the refresh status, and one card per team showing the game on now or the next one" width="640" />
</p>

<p align="center">
  <img src="docs/assets/screenshot-guide.png" alt="Guide preview for the Kansas City Chiefs: Channel Offline blocks, then the game, then offline again" width="640" />
</p>

<p align="center">
  <img src="docs/assets/screenshot-mobile-channels.jpg" alt="Channels on a phone" width="240" />
  <img src="docs/assets/screenshot-mobile-editor.jpg" alt="Editing a channel on a phone: timing offsets with hints" width="240" />
  <img src="docs/assets/screenshot-mobile-settings.jpg" alt="Settings on a phone: auto-refresh switch and interval" width="240" />
</p>

<p align="center">
  <img src="docs/assets/screenshot-editor.png" alt="Channel editor: name, ID, time zone, logo, timing, text templates with placeholder chips, and extra competitions" width="480" />
</p>

## Features

- **Soccer, American football, baseball, basketball and ice hockey.** Ten soccer leagues (all four English divisions, Scotland, Spain, Germany, Italy, France and MLS), the NFL, MLB, NBA and NHL. See [Supported leagues](#supported-leagues).
- **Cups and European games.** For a soccer team, tick FA Cup, EFL Cup, Champions League, Europa League or Conference League and those games join the same channel. US playoffs are included automatically and labelled "Playoffs".
- **No gaps, ever.** Every moment from local midnight today to the end of the guide window belongs to exactly one programme. Overlapping games are clamped so programmes never overlap.
- **Per-channel timing.** Minutes to start early, minutes to stay on after, game length (with sensible per-sport defaults) and time zone.
- **Templates for titles and descriptions.** Use `{home}`, `{away}`, `{team}`, `{opponent}`, `{competition}` and more, with a live example under the field and tap-to-insert chips on a phone.
- **Customisable "Channel Offline".** Global title, description and logo, with per-channel overrides. The description can include `{next_game}`.
- **Logos your way.** Paste a URL or upload an image, for the channel and for the offline slot. Team badges come from ESPN by default.
- **Auto-refresh with a configurable interval.** Turn it on or off and choose anything from every 15 minutes to every 7 days. The UI shows when it last ran and when it will next run.
- **A web UI that works on a phone.** Large touch targets, a bottom action bar, collapsible sections with hints, a guide preview for each channel and a "next game" line on every card.
- **Docker first.** A ready-made multi-arch image on GHCR, one `docker compose up -d`, a small image, a health check, and a volume for your settings. The container fixes its own data-folder permissions.
- **Safe by construction.** Tested, scanned in CI, and hardened where user input meets the system. See [Security](#security).

## Supported leagues

| Group | Leagues |
|---|---|
| Soccer | English Premier League, Championship, League One, League Two, National League, Scottish Premiership, Spanish La Liga, German Bundesliga, Italian Serie A, French Ligue 1, MLS |
| Soccer cups (add per team) | FA Cup, EFL Cup, Champions League, Europa League, Conference League |
| American football | NFL (regular season and playoffs) |
| Baseball | MLB (regular season and playoffs) |
| Basketball | NBA (regular season and playoffs) |
| Ice hockey | NHL (regular season and playoffs) |

Adding another league is usually one line in [`app/espn.py`](app/espn.py). See [CONTRIBUTING.md](CONTRIBUTING.md).

## Requirements

- **Docker** with the Compose plugin. The image runs on amd64 (PCs, most servers) and arm64 (Raspberry Pi 4/5, Apple silicon, ARM servers). Python 3.12+ if you would rather run it directly.
- Somewhere on your network to run it. It is tiny: it idles at a few tens of MB of RAM.
- An IPTV or EPG application that can read an **XMLTV URL**, and stream entries whose `tvg-id` you can match to the channel IDs SportEPG generates. See [Using the guide](#using-the-guide-in-your-iptv-software).

## Install

SportEPG is published as a multi-arch (amd64 and arm64) image on the GitHub Container Registry: **`ghcr.io/nikorag/sports-epg`**. You don't need to clone the repository or build anything.

### Docker Compose (recommended)

Save this as `docker-compose.yml` in an empty folder (or copy [`docker-compose.yml`](docker-compose.yml) from this repo):

```yaml
services:
  sports-xmltv:
    image: ghcr.io/nikorag/sports-epg:latest
    container_name: sports-xmltv
    restart: unless-stopped
    ports:
      - "8080:8080"
    environment:
      - PUID=1000   # data files are owned by this user/group
      - PGID=1000
    volumes:
      - ./data:/data
```

Then start it:

```sh
docker compose up -d
```

Open **http://localhost:8080**. Add a team, tap **Save**, and your guide is at `http://<host>:8080/xmltv.xml`.

If port 8080 is already in use, change the left-hand number in `ports` (for example `"8097:8080"`). If you use the compose file from this repo, set `HOST_PORT=8097` instead.

### Docker run

```sh
docker run -d --name sportepg --restart unless-stopped \
  -p 8080:8080 -v "$PWD/data:/data" -e PUID=$(id -u) -e PGID=$(id -g) \
  ghcr.io/nikorag/sports-epg:latest
```

### Image tags

| Tag | Meaning |
|---|---|
| `latest` | The newest stable release |
| `1.2.0` | That exact release. Pin this if you want upgrades to be deliberate |
| `1.2` | The newest `1.2.x` release |
| `1` | The newest `1.x.y` release |

Releases are cut by pushing a `v*.*.*` tag; see [Releases](#releases). With the compose file from this repo you can pin a version with `SPORTEPG_VERSION=1.2.0 docker compose up -d`.

### Build from source

To run your own changes, build the image from a checkout instead:

```sh
git clone https://github.com/Nikorag/Sports-EPG.git
cd Sports-EPG
docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build
```

### Environment variables

| Variable | Default | What it does |
|---|---|---|
| `PUID`, `PGID` | `1000` | User and group that own the files in `/data`. The container starts as root only to fix ownership of `/data`, then drops to this user. Set them to `$(id -u)` and `$(id -g)` if your login is not 1000 |
| `HOST_PORT` | `8080` | The port published on your host (the compose file in this repo only) |
| `SPORTEPG_VERSION` | `latest` | The image tag to run (the compose file in this repo only) |
| `PORT` | `8080` | The port the app listens on inside the container |
| `DATA_DIR` | `/data` | Where config, the fixture cache and uploaded logos are stored |
| `TZ` | `Europe/London` | Container clock. Guide times use the time zone you set in the UI, not this |

### Update

```sh
docker compose pull
docker compose up -d
```

Your teams and settings live in `./data` and are kept.

### Backups

Everything you configured is in `./data/config.json`; uploaded logos are in `./data/logos/`. The `./data/cache/` folder only holds downloaded fixtures and is safe to delete.

## First run

1. Open the UI. The **Channels** tab is empty.
2. Tap **Add team**, choose a league, and tap a team. Repeat for each team you want.
3. Tap a card's **Edit** to set the channel ID, logo, timing and text. Open **Guide** to preview the result.
4. Tap **Save**. Fixtures for newly added teams are downloaded straight away.
5. Copy the **guide URL** from the top of the Channels tab into your IPTV software.

## Using the guide in your IPTV software

Point any application that accepts an XMLTV source at:

| URL | What it returns |
|---|---|
| `http://<host>:8080/xmltv.xml` | Every enabled channel |
| `http://<host>:8080/xmltv/<channel-id>.xml` | One channel (works for disabled ones too) |

The **channel ID** is what ties the guide to a stream. Each team's default ID looks like `arsenal.eng.1`. In your playlist, give the stream for that team the same `tvg-id`:

```m3u
#EXTINF:-1 tvg-id="arsenal.eng.1" tvg-name="Arsenal" tvg-logo="https://a.espncdn.com/i/teamlogos/soccer/500/359.png",Arsenal
http://your-placeholder-stream/arsenal
```

Or go the other way and change the channel ID in SportEPG to whatever your playlist already uses. If your IPTV software reaches SportEPG at a different address than your browser does (for example a Docker network name), set the **Public base URL** in Settings so uploaded logos get working links.

## Configuration

Everything is in the web UI. **Settings** holds the global options; each channel's **Edit** holds the per-channel ones. Blank per-channel fields fall back to the global value or the default.

### Global settings

| Section | Setting | Default | |
|---|---|---|---|
| Auto-refresh | Refresh fixtures automatically | On | Re-downloads fixtures in the background. Turn off to refresh only at start-up and when you press **Refresh** |
| | Refresh every | 6 hours | 15 minutes to 7 days. Saving restarts the timer |
| Guide | Default time zone | Europe/London | Used for the XML timestamps, offline block boundaries and "next game" text |
| | Days of guide | 14 | How far ahead to generate (1 to 120). The guide ends at the next local midnight after that |
| | Language code | `en` | Written on titles and descriptions in the XML |
| Offline defaults | Title | `Channel Offline` | Supports `{team}` |
| | Description | `No game scheduled. Next: {next_game}` | Supports `{team}` and `{next_game}` |
| | Logo | blank | Blank means the team's own logo |
| | Split offline time into blocks of | 6 hours | 1 to 24. Blocks end on wall-clock multiples, so 6 gives 00:00, 06:00, 12:00, 18:00 |
| Advanced | Public base URL | blank | Used for the guide URL shown in the UI and to make uploaded-logo links absolute |

### Per-channel settings

| Setting | Default | |
|---|---|---|
| Channel name | team name | The channel's display name |
| Channel ID | `team.league` | Letters, digits, `.`, `_` and `-`. Must be unique, and should match your playlist's `tvg-id` |
| Enabled | On | Disabled channels are left out of `/xmltv.xml` |
| Time zone | global | Per-channel override |
| Channel logo | team badge | URL or upload |
| Start early (minutes) | 0 | Show the game this long before kick-off, for example 15 for a pre-match build-up. 0 to 720 |
| Stay on after (minutes) | 0 | Extra time after the expected end, in case the game overruns. 0 to 720 |
| Game length (minutes) | by sport | Blank uses the sport default below. 1 to 1440 |
| Programme title | `{home} v {away}` for soccer, `{away} at {home}` for US sports | Template |
| Description | competition, venue, TV and kick-off time | Template. Blank means the automatic description |
| Offline title, description, logo | global | Per-channel overrides |
| Extra competitions | none | Soccer only: FA Cup, EFL Cup, Champions, Europa and Conference League |

Default game lengths, used when a channel has no override:

| Sport | Length |
|---|---|
| Soccer | 120 min |
| NFL | 200 min |
| MLB | 190 min |
| NBA | 150 min |
| NHL | 150 min |

ESPN does not publish a scheduled end time for upcoming games, so these are estimates picked to cover a typical game. Use **Stay on after** to pad a channel that tends to overrun (extra time, long baseball games).

### Template placeholders

| Where | Placeholders |
|---|---|
| Game title and description | `{home}` `{away}` `{team}` `{opponent}` `{ha}` (`vs` or `at`, from the team's point of view) `{competition}` `{venue}` `{tv}` `{home_abbr}` `{away_abbr}` `{sport}` |
| Offline title and description | `{team}` `{next_game}` |

Unknown placeholders become empty text. Placeholders are plain substitution: nothing in a template is ever evaluated.

## How the guide is built

For each channel, SportEPG builds a timeline from local midnight today to the end of the guide window:

1. Take the team's cached games and turn each into a slot: **start** = kick-off minus *Start early*, **end** = kick-off plus the game length plus *Stay on after*.
2. Sort the slots. If a slot would start before the previous one ends, its start is moved to the previous end, so programmes never overlap. A slot that ends up empty is dropped.
3. Fill every gap with "Channel Offline", cut into blocks at wall-clock boundaries in the channel's time zone. This stays correct across daylight saving changes.
4. Each offline block carries a `{next_game}` string for the game that follows it, or `TBC` if no further game is known.

Postponed, cancelled and suspended games are skipped, as are games ESPN has not given a confirmed time. Because the timeline is rebuilt on every request, nothing is stale between fixture refreshes.

### Example output

```xml
<channel id="arsenal.eng.1">
  <display-name lang="en">Arsenal</display-name>
  <icon src="https://a.espncdn.com/i/teamlogos/soccer/500/359.png" />
</channel>
<programme start="20261206120000 +0000" stop="20261206161500 +0000" channel="arsenal.eng.1">
  <title lang="en">Channel Offline</title>
  <desc lang="en">No game scheduled. Next: Tottenham Hotspur v Arsenal (Sun 06 Dec 16:30)</desc>
  <category lang="en">Sports</category>
  <icon src="https://a.espncdn.com/i/teamlogos/soccer/500/359.png" />
</programme>
<programme start="20261206161500 +0000" stop="20261206184000 +0000" channel="arsenal.eng.1">
  <title lang="en">Tottenham Hotspur v Arsenal</title>
  <desc lang="en">English Premier League | Tottenham Hotspur Stadium
Kick-off/start: Sun 06 Dec 16:30</desc>
  <category lang="en">Sports</category>
  <category lang="en">Soccer</category>
  <category lang="en">English Premier League</category>
  <icon src="https://a.espncdn.com/i/teamlogos/soccer/500/367.png" />
</programme>
```

This channel uses *Start early* 15 and *Stay on after* 10, so the 16:30 kick-off starts at 16:15 and the 120-minute default plus padding ends at 18:40.

## HTTP endpoints

The web UI is a thin client over these. They are handy for scripting.

| Method and path | What it does |
|---|---|
| `GET /xmltv.xml` | The guide for every enabled channel |
| `GET /xmltv/{channel_id}.xml` | The guide for one channel |
| `GET /api/config` | Current settings and channels |
| `PUT /api/config` | Replace settings and channels. Validated; new teams are fetched immediately |
| `GET /api/meta` | Leagues, cup competitions, default game lengths and time zones |
| `GET /api/teams?league=eng.1` | Teams in a league, with logos |
| `POST /api/refresh` | Refresh fixtures now and restart the auto-refresh timer |
| `GET /api/status` | Last and next refresh times, whether a refresh is running, and any errors |
| `GET /api/preview/{channel_id}` | Upcoming programmes for a channel, as JSON |
| `GET /api/summary` | The game on now or next, per channel |
| `POST /api/logo?name=crest.png` | Upload an image (raw request body, 5 MB max). Returns its URL |
| `GET /logos/...` | Uploaded logos |

## Data source and limits

Fixtures and team lists come from **ESPN's public site API** (`site.api.espn.com`). It needs no key, but it is unofficial and undocumented, so it can change or disappear without notice. If ESPN is unreachable during a refresh, SportEPG keeps serving the fixtures it already has.

- Fixtures are only as good as ESPN's data. Kick-off times can move, and TV broadcaster information is often missing.
- Some competitions only publish fixtures a round or two ahead, so the guide may show "Channel Offline" for a cup tie until it is drawn.
- Out of season, a channel shows "Channel Offline" with the next season's first game as `{next_game}` if ESPN has published it, otherwise `TBC`.

## Privacy

SportEPG only talks to ESPN, to fetch team lists and fixtures. It sends no personal data, no analytics and no telemetry. Your settings are stored in `./data` on your own machine. The web UI loads no external scripts, fonts or trackers; team badges are loaded from ESPN's image host by your browser.

## Security

SportEPG is meant for a trusted network. **It has no login**, so anyone who can reach the port can change your configuration. Keep it on your LAN, or put it behind a reverse proxy with authentication, a VPN or a firewall. See [SECURITY.md](SECURITY.md) for how to report a problem.

Where user input meets the system, it is handled conservatively:

- **Templates** are filled in by plain `{placeholder}` substitution, never `str.format`, so a template can't read Python attributes or call anything.
- **Logo uploads** accept only common image types up to 5 MB, are saved under generated filenames (no path from the client is ever used), and are served with `Content-Security-Policy: sandbox` and `nosniff`, so an uploaded SVG can't run script on the app's origin.
- **Channel IDs** are restricted to letters, digits, `.`, `_` and `-`, and checked for uniqueness.
- **Settings** are validated with bounds (for example, refresh interval and days of guide) and bad input is rejected.
- **XML output** is generated with a real XML serialiser, so titles containing `&`, `<` or quotes can't break the document.
- **The container** drops from root to `PUID:PGID` before running the app, sends `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` and a same-origin referrer policy, and has a health check.
- **SportEPG never fetches a URL you give it.** Logo URLs are written into the XML for your IPTV app to fetch.

These are verified by tests (see [Tests and CI](#tests-and-ci)).

## Troubleshooting

| Symptom | Try |
|---|---|
| `PermissionError: ... '/data/logos'` on start-up | You are on an old image. Run `docker compose pull && docker compose up -d`; the container now fixes ownership of `/data` itself |
| The guide is empty in my IPTV app | Check the channel ID matches the stream's `tvg-id` exactly (it is case-sensitive), and that the XMLTV URL is reachable from the app, not just from your browser |
| Logos don't show in my IPTV app | Set **Public base URL** in Settings to the address the app uses to reach SportEPG |
| A team shows no upcoming games | Press **Refresh fixtures**. Out of season, or between cup rounds, ESPN may not have published fixtures yet |
| Times are an hour out | Check the time zone on the channel and in Settings. Times follow the zone you set, with daylight saving applied |
| Port 8080 already in use | Change the host port in `ports` (for example `"8097:8080"`) |
| The UI says "Error: Channel ids must be unique..." | Two channels share an ID, or an ID has a space or other unsupported character |
| Need logs | `docker compose logs -f` |

## Development

```sh
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
DATA_DIR=./data uvicorn app.main:app --reload --port 8080
```

| Path | |
|---|---|
| `app/espn.py` | ESPN client: league list, team lists, fixtures, event normalising, disk cache |
| `app/schedule.py` | Builds the gap-free programme list for a channel |
| `app/xmltv.py` | Renders programmes as XMLTV |
| `app/main.py` | FastAPI app: config and validation, API, XMLTV endpoints, background refresher, logo upload |
| `app/static/` | The web UI: one `index.html`, vanilla JavaScript, no build step |
| `tests/` | pytest suite. ESPN is always mocked |
| `entrypoint.sh` | Fixes `/data` ownership, then drops privileges and starts the server |

### Tests and CI

The suite has 70+ tests and runs in about a second, with no network access. It covers:

- **Scheduling:** gap-free timelines, offsets, game-length defaults and overrides, overlapping games, DST and time-zone edges, offline block alignment, `{next_game}` text, template substitution and its safety.
- **ESPN parsing:** postponed and cancelled games, unconfirmed times, playoffs, broadcasters, soccer vs US season fetching, cup merging, cache fallback when the API fails.
- **XMLTV output:** well-formed XML, time-zone offsets, escaping, absolute logo URLs.
- **API:** config round-trips and validation, ID and bounds checks, 404s, logo upload and sandboxed serving, security headers.
- **Auto-refresh:** the on/off switch, the interval timer restarting on changes, and one failing team not stopping the rest.

| Workflow | When | What |
|---|---|---|
| [**Tests**](.github/workflows/test.yml) | Every pull request and push to `main` (and as the gate for releases) | `ruff`, `pytest` with coverage (85% minimum) on Python 3.12 and 3.13, then builds the Docker image and smoke-tests it against a root-owned data folder |
| [**Release**](.github/workflows/release.yml) | Pushing a tag like `v1.2.0` | Runs the tests, builds the amd64 and arm64 image, pushes it to GHCR and creates a GitHub release |
| [**Security**](.github/workflows/security.yml) | Every pull request, push to `main` and weekly | `pip-audit` (any known vulnerability fails), `bandit`, dependency review of anything a PR adds, a `gitleaks` secret scan, and a Trivy scan of the built image (high and critical) |
| [**CodeQL**](.github/workflows/codeql.yml) | Every pull request, push to `main` and weekly | GitHub code scanning for Python, JavaScript and the workflows themselves |
| [**Dependabot**](.github/dependabot.yml) | Weekly | Proposes updates for pip, Docker and GitHub Actions |

### Releases

Pushing a tag like `v1.2.0` runs the [**Release**](.github/workflows/release.yml) workflow. It first runs the full test workflow, then builds a multi-arch image, pushes it to `ghcr.io/nikorag/sports-epg` as `1.2.0`, `1.2`, `1` and `latest` (pre-release tags such as `v1.2.0-rc1` skip `latest`), and creates a GitHub release with generated notes.

```sh
git tag v1.2.0 && git push origin v1.2.0
```

The first time a package is published to GHCR it is private. Make it public once under *Package settings, Change visibility*, so `docker pull` works without logging in.

Locally:

```sh
ruff check .
pytest --cov
bandit -r app -c pyproject.toml
pip-audit -r requirements.txt
```

## AI usage disclosure

SportEPG was written with AI (Claude, via Claude Code). It is directed, reviewed and accepted by its maintainer, who decides what gets built and what ships. The AI writes most of the code; a person owns the design and the result.

Checks are in place to keep quality up and to catch regressions and security flaws:

- The [Tests](#tests-and-ci) workflow runs the linter, the full pytest suite and a Docker smoke test on every pull request and push to `main`.
- Behaviour is pinned by unit tests that run with no network, so regressions show up as failing tests. Scheduling edge cases (daylight saving, overlaps, offsets) each have a test.
- The [Security](#tests-and-ci) workflow audits dependencies, runs static analysis, scans for secrets and scans the container image. CodeQL analyses the code alongside it, and Dependabot proposes updates. Running these tools during development found and fixed out-of-date dependencies with known vulnerabilities.
- User input is handled conservatively (see [Security](#security)), and there is a test for each rule.
- The web UI was checked in a real browser at phone and desktop widths.

None of this makes the software flawless. SportEPG is a personal tool, made public in case it is useful to others, and provided as is. If you find a bug or a security problem, please [open an issue](https://github.com/Nikorag/Sports-EPG/issues/new/choose), or report a vulnerability [privately](SECURITY.md).

## Contributing

Bug reports, ideas and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first; it covers setup, the project layout and the pull request checklist. Use the [issue templates](https://github.com/Nikorag/Sports-EPG/issues/new/choose) for bugs and feature requests.

## Support

SportEPG is free and built in spare time. If it is useful to you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/nikorag). Never expected, always appreciated.

## Licence

[MIT](LICENSE)

Game data and team badges are provided by ESPN and belong to ESPN and the respective leagues and clubs. SportEPG is not affiliated with or endorsed by ESPN or any league or club.
