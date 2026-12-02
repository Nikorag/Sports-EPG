# Sports XMLTV

Generates a **dynamic XMLTV guide** with one channel per team you pick. Each channel lists that team's
games (with optional lead-in/lead-out offsets) and fills every gap with a **"Channel Offline"** programme.
Fixtures come from ESPN's public API (no key needed).

**Sports:** Premier League, Championship, League One/Two, Scottish Premiership, La Liga, Bundesliga,
Serie A, Ligue 1, MLS (+ FA Cup, EFL Cup, Champions/Europa/Conference League per team), NFL, MLB, NBA, NHL
(playoffs included).

## Run

```bash
docker compose up -d --build        # GUI on http://localhost:8080
# port taken? HOST_PORT=8097 docker compose up -d
```

Open the GUI, **Add team**, tweak settings, **Save**. Point your IPTV / EPG software at:

- `http://<host>:8080/xmltv.xml` — all enabled channels
- `http://<host>:8080/xmltv/<channel-id>.xml` — a single channel

The XML is generated on every request from cached fixtures (refreshed every N hours, or press
*Refresh fixtures*), so offline blocks and "next game" text are always current.

## Options

Global (GUI → *Global settings*): default time zone, refresh interval, days of guide, offline title /
description / logo, offline block length, public base URL.
Per channel: name, XMLTV id, logo (URL or upload), time zone, minutes before kick-off / after the expected
end, game length, title & description templates, offline overrides, extra soccer competitions.

Templates — game: `{home} {away} {team} {opponent} {ha} {competition} {venue} {tv}`;
offline: `{team} {next_game}`.

Match your channel IDs to your IPTV channels' `tvg-id` so the guide attaches to the right stream.
Config lives in `./data/config.json`. There is no authentication — keep it on your LAN.
