"""Makefile for project automation."""

.PHONY: help install dev test lint format clean build deploy

help:
	@echo "Available commands:"
	@echo "  make install      - Install dependencies"
	@echo "  make dev          - Start development environment"
	@echo "  make test         - Run tests"
	@echo "  make lint         - Run linters"
	@echo "  make format       - Format code"
	@echo "  make clean        - Clean up generated files"
	@echo "  make build        - Build Docker images"
	@echo "  make deploy       - Deploy to production"

install:
	@echo "Installing dependencies..."
	cd backend && pip install -r requirements-dev.txt
	cd ../frontend && npm install

dev:
	@echo "Starting development environment..."
	docker-compose up

test:
	@echo "Running tests..."
	cd backend && pytest
	cd ../frontend && npm test

lint:
	@echo "Running linters..."
	cd backend && flake8 . && mypy .
	cd ../frontend && npm run lint

format:
	@echo "Formatting code..."
	cd backend && black . && isort .
	cd ../frontend && npm run format

clean:
	@echo "Cleaning up..."
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	cd frontend && rm -rf node_modules dist

build:
	@echo "Building Docker images..."
	docker-compose build

deploy:
	@echo "Deploying to production..."
	./scripts/deploy.sh
