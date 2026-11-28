#!/bin/sh

if [ "$DB_HOST" = "db" ]; then
    echo "Waiting for PostgreSQL to start..."
    while ! python -c "import socket; s = socket.socket(); s.connect(('db', 5432)); s.close()" 2>/dev/null; do
        sleep 0.5
    done
    echo "PostgreSQL is ready!"
fi

exec "$@"
