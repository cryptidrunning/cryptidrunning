#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -x ".venv/bin/garmin-web" ]; then
    exec .venv/bin/garmin-web --host 127.0.0.1 --port 8080
else
    exec garmin-web --host 127.0.0.1 --port 8080
fi
