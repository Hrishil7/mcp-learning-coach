#!/bin/bash
set -e

# Wait for DB?
# We assume DB is up or handled by caller/docker-compose.

echo "Running migrations..."
cd $(dirname "$0")/..

# Ensure Alembic config points to correct DB
# Alembic env.py reads DATABASE_URL.

alembic upgrade head

echo "Migrations complete."
