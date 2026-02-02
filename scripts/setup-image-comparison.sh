#!/bin/bash

echo "=========================================="
echo "Setting up Image Comparison Tool"
echo "=========================================="

# Build containers
echo "Building Docker containers..."
docker compose -f docker-compose.dev.yml build

# Start services
echo "Starting services..."
docker compose -f docker-compose.dev.yml up -d

# Wait for database to be ready
echo "Waiting for database..."
sleep 10

# Run migrations
echo "Running database migrations..."
docker compose -f docker-compose.dev.yml exec -T backend python manage.py migrate

# Initialize database with tools
echo "Initializing tools in database..."
docker compose -f docker-compose.dev.yml exec -T backend python init_db.py

# Check services
echo "=========================================="
echo "Checking services status..."
docker compose -f docker-compose.dev.yml ps

echo "=========================================="
echo "Setup complete! Services should be running at:"
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "=========================================="