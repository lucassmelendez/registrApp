#!/bin/sh
set -e

# Apply migrations, load the demo data only when the database is empty,
# then serve with gunicorn.
python manage.py migrate --noinput
python manage.py seed_demo --if-empty

# Optional admin account (only when both variables are set). An existing
# account is left untouched: change its password from the admin itself.
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  python manage.py createsuperuser --noinput \
    || echo "createsuperuser skipped (the account may already exist)"
fi

exec gunicorn RegistrAppDJ.wsgi:application --bind 0.0.0.0:8000 --workers 2
