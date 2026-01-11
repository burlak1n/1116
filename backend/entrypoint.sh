#!/bin/sh

# Wait for a short period to ensure that the database is ready
sleep 5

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
