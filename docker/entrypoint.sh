#!/usr/bin/env bash
set -o errexit

if [ -z "$SECRET_KEY" ]; then
    SECRET_KEY="$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')"
    export SECRET_KEY
    echo "SECRET_KEY is not set: using a new random key for this run, so logins end when the container restarts."
fi

if [ "$#" -gt 0 ]; then
    exec "$@"
fi

python manage.py migrate --no-input
python manage.py load_sample_data
python manage.py load_sample_data --update
python manage.py rebuild_search

exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --access-logfile -
