# Security policy

## Reporting a vulnerability

Please report security problems **privately** through
[GitHub's private vulnerability reporting](https://github.com/Nikorag/Sports-EPG/security/advisories/new)
rather than a public issue. Include what you found, how to reproduce it and the impact you see.

This is a personal project run in spare time, so there is no formal SLA, but reports are taken seriously
and I'll aim to acknowledge one within a week.

## Scope and threat model

SportEPG is designed to run **on a trusted network** (your home LAN, or behind a reverse proxy you
control).

- **There is no authentication.** Anyone who can reach the port can read and change the configuration,
  trigger refreshes and upload logos. Don't expose it directly to the internet; put it behind a reverse
  proxy with authentication, a VPN or a firewall.
- It only makes outbound requests to ESPN's public API. It never fetches a URL you supply (logo URLs are
  written into the XML for your IPTV app to fetch, not fetched by SportEPG).
- Uploaded logos are limited to common image types and 5 MB, saved under generated names, and served with
  a `sandbox` Content-Security-Policy and `nosniff`, so an uploaded SVG cannot run script in the app's origin.
- User-supplied title and description templates are filled in by plain `{placeholder}` substitution, never
  `str.format`, so they cannot reach Python attributes or objects.
- The container starts as root only to fix ownership of `/data`, then drops to `PUID:PGID` (default 1000)
  before running the app.

Automated checks (dependency audit, static analysis, secret scanning, CodeQL and container scanning) run
in CI; see the [README](README.md#tests-and-ci).
