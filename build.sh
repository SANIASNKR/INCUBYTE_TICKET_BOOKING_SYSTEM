#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt

if command -v npm >/dev/null 2>&1; then
  cd frontend
  npm ci
  npm run build
  cd ..
fi

cd backend
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py seed_demo_events
