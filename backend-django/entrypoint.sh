#!/bin/sh
set -eu
python manage.py ensure_schema
python manage.py migrate --noinput
exec python manage.py runserver 0.0.0.0:8000 --noreload
