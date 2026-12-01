#!/usr/bin/env sh
set -eu

envsubst '${API_KEY}' < /app/docker/nginx.conf.template > /tmp/nginx.conf

cd /app/backend
uv run gunicorn --workers 1 --threads 8 --timeout 180 -b 127.0.0.1:5001 'app:create_app()' &
GUNICORN_PID=$!

trap 'kill "$GUNICORN_PID" 2>/dev/null || true' EXIT INT TERM

exec nginx -c /tmp/nginx.conf -g 'daemon off;'
