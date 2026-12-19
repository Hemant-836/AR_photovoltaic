#!/usr/bin/env bash
# Render build script for the Django app.
set -o errexit
set -o pipefail
set -o nounset

python -m pip install --upgrade pip
pip install -r requirements.txt

# Required because STATICFILES storage is CompressedManifestStaticFilesStorage.
python manage.py collectstatic --noinput

# Apply migrations before gunicorn starts serving requests.
python manage.py migrate --noinput
