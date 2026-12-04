#!/bin/sh
set -e

# Apply migrations, load the demo data only when the database is empty,
# then serve with gunicorn.
python manage.py migrate --noinput
python manage.py seed_demo --if-empty

exec gunicorn RegistrAppDJ.wsgi:application --bind 0.0.0.0:8000 --workers 2
