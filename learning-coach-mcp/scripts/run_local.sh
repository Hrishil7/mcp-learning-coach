#!/bin/bash
# Convenience script to run locally with dummy env
export $(cat .env.example | grep -v '#' | awk '/=/ {print $1}')
# Override with local safe defaults for demo
export DATABASE_URL=postgresql://user:pass@localhost:5432/learning_coach
export OFFLINE_MODE=true

echo "Starting local server in OFFLINE mode..."
docker-compose up --build
