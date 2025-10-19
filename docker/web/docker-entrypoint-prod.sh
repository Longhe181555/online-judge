#!/bin/bash
set -euo pipefail

echo "Waiting for database (using Django DB connect) ..."
# Use a short Python snippet to test DB connectivity using Django DB settings.
export DJANGO_SETTINGS_MODULE=dmoj.settings
PYTHON="$(which python)"
${PYTHON} - <<'PY'
import os
import time
import sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dmoj.settings')
try:
  # Ensure pymysql is available and installed as MySQLdb shim early so
  # Django's DB backend imports succeed even without the compiled mysqlclient.
  try:
    import pymysql
    pymysql.install_as_MySQLdb()
  except Exception as shim_e:
    # Log the shim failure but continue; if mysqlclient is available it may be used instead.
    print('pymysql shim not installed or failed:', shim_e, file=sys.stderr)

  import django
  django.setup()
  from django.db import connections
  from django.db.utils import OperationalError
except Exception as e:
  print('Failed to import Django:', e, file=sys.stderr)
  sys.exit(1)

max_tries = 30
for i in range(max_tries):
  try:
    conn = connections['default']
    c = conn.cursor()
    c.execute('SELECT 1')
    print('Database is up')
    break
  except OperationalError as e:
    print('Database is unavailable - sleeping', file=sys.stderr)
    time.sleep(2)
else:
  print('Database did not become available after {} attempts'.format(max_tries), file=sys.stderr)
  sys.exit(1)
PY

python manage.py migrate --noinput
python manage.py collectstatic --noinput || true

# Start gunicorn with an access log
exec gunicorn dmoj.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 3 \
  --worker-class sync \
  --access-logfile '-' \
  --timeout 120
