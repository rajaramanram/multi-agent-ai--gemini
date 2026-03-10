#!/bin/bash
# Health check script

set -e

echo "Checking backend..."
curl -f http://localhost:8000/health || exit 1

echo "Checking frontend..."
curl -f http://localhost:3000/health || exit 1

echo "All services are healthy"
