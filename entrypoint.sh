#!/bin/sh

# If PostgreSQL is running locally in docker-compose
if [ "$DB_HOST" = "db" ]; then
    echo "Waiting for PostgreSQL to start..."
    while ! python -c "import socket; s = socket.socket(); s.connect(('db', 5432)); s.close()" 2>/dev/null; do
        sleep 0.5
    done
    echo "PostgreSQL is ready!"
fi

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Seeding initial categories, regions and demo promotions..."
python manage.py seed_data 2>/dev/null || true

exec "$@"
