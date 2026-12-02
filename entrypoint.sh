#!/bin/sh
# Make /data writable for PUID:PGID (default 1000), then drop root and start the app.
PUID=${PUID:-1000}; PGID=${PGID:-1000}
mkdir -p /data
chown -R "$PUID:$PGID" /data 2>/dev/null || true
exec setpriv --reuid="$PUID" --regid="$PGID" --clear-groups \
  uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8080}"
