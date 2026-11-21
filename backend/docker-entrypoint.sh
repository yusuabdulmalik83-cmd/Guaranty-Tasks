#!/bin/sh
set -e

echo "Waiting for database..."
python << 'PYEOF'
import os
import sys
import time

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", os.environ.get("DJANGO_SETTINGS_MODULE", "config.settings.prod"))
django.setup()

from django.db import connection

max_attempts = 30
for attempt in range(1, max_attempts + 1):
    try:
        connection.ensure_connection()
        print("Database is available.")
        sys.exit(0)
    except Exception as exc:
        print(f"Database not ready (attempt {attempt}/{max_attempts}): {exc}")
        time.sleep(2)

print("Database never became available — exiting.")
sys.exit(1)
PYEOF

# Only the process that actually serves HTTP should run migrations/collectstatic
# — running them from every celery worker/beat container too would race
# harmlessly (migrations are safe to run concurrently in Django) but is
# wasted work. Controlled by a simple env var each service sets in compose.
if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    echo "Running migrations..."
    python manage.py migrate --noinput

    echo "Collecting static files..."
    python manage.py collectstatic --noinput
fi

echo "Starting: $*"
exec "$@"
