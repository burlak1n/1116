#!/bin/sh

# Wait for database to be ready
echo "Waiting for database to be ready..."
for i in 1 2 3 4 5 6 7 8 9 10; do
  if uv run python -c "import psycopg2; psycopg2.connect(host='${POSTGRES_HOST:-db}', user='${POSTGRES_USER}', password='${POSTGRES_PASSWORD}', dbname='${POSTGRES_DB}')" 2>/dev/null; then
    echo "Database is ready!"
    break
  fi
  echo "Attempt $i/10: Database not ready, waiting..."
  sleep 2
done

# Create and run migrations
uv run python manage.py makemigrations
uv run python manage.py migrate

# Collect static files
uv run python manage.py collectstatic --noinput

# Create a Django superuser if it doesn't exist
# uv run python manage.py shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.filter(username='$SUPERUSER_NAME').exists() or User.objects.create_superuser('$SUPERUSER_NAME', '$SUPERUSER_EMAIL', '$SUPERUSER_PASSWORD')"
uv run python create_postgres_data.py
echo "POSTGRES DATA UPLOADED SUCCESSFULLY"

# Execute the command specified in the Dockerfile's CMD
exec "$@"
