#!/bin/bash
# Deployment script

set -e

echo "Building Docker images..."
docker-compose -f infrastructure/docker-compose.prod.yml build

echo "Starting services..."
docker-compose -f infrastructure/docker-compose.prod.yml up -d

echo "Running migrations..."
docker-compose -f infrastructure/docker-compose.prod.yml exec backend alembic upgrade head

echo "Deployment completed"
