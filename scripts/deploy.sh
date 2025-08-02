#!/bin/bash

# AI Writing Platform Deployment Script
# This script handles the deployment process for production

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
DEPLOY_ENV=${1:-production}
COMPOSE_FILE="docker-compose.yml"
PROJECT_DIR="/opt/ai-writing-platform"

echo -e "${GREEN}Starting deployment for ${DEPLOY_ENV} environment...${NC}"

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"
for cmd in docker docker-compose git; do
    if command_exists "$cmd"; then
        echo -e "${GREEN}✓ $cmd is installed${NC}"
    else
        echo -e "${RED}✗ $cmd is not installed${NC}"
        exit 1
    fi
done

# Navigate to project directory
cd "$PROJECT_DIR"

# Pull latest changes
echo -e "${YELLOW}Pulling latest changes from git...${NC}"
git pull origin main

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
else
    echo -e "${RED}Error: .env file not found!${NC}"
    exit 1
fi

# Backup database before deployment
echo -e "${YELLOW}Backing up database...${NC}"
BACKUP_FILE="backup_$(date +%Y%m%d_%H%M%S).sql"
docker-compose exec -T db pg_dump -U $DATABASE_USER $DATABASE_NAME > "backups/$BACKUP_FILE"
echo -e "${GREEN}Database backed up to backups/$BACKUP_FILE${NC}"

# Build and pull images
echo -e "${YELLOW}Building and pulling Docker images...${NC}"
docker-compose -f $COMPOSE_FILE pull
docker-compose -f $COMPOSE_FILE build --no-cache

# Stop services (with zero downtime using rolling update)
echo -e "${YELLOW}Performing rolling update...${NC}"

# Update backend services
docker-compose -f $COMPOSE_FILE up -d --no-deps --scale backend=2 backend
sleep 10
docker-compose -f $COMPOSE_FILE up -d --no-deps backend

# Update frontend
docker-compose -f $COMPOSE_FILE up -d --no-deps frontend

# Update other services
docker-compose -f $COMPOSE_FILE up -d redis db celery celery-beat

# Run migrations
echo -e "${YELLOW}Running database migrations...${NC}"
docker-compose -f $COMPOSE_FILE exec -T backend python manage.py migrate

# Collect static files
echo -e "${YELLOW}Collecting static files...${NC}"
docker-compose -f $COMPOSE_FILE exec -T backend python manage.py collectstatic --noinput

# Initialize data if needed
echo -e "${YELLOW}Initializing data...${NC}"
docker-compose -f $COMPOSE_FILE exec -T backend python init_db.py

# Health check
echo -e "${YELLOW}Running health checks...${NC}"
sleep 5

# Check backend health
if curl -f http://localhost:8000/api/health/ > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Backend is healthy${NC}"
else
    echo -e "${RED}✗ Backend health check failed${NC}"
    exit 1
fi

# Check frontend health
if curl -f http://localhost/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Frontend is healthy${NC}"
else
    echo -e "${RED}✗ Frontend health check failed${NC}"
    exit 1
fi

# Clean up old images
echo -e "${YELLOW}Cleaning up old Docker images...${NC}"
docker image prune -f

# Show running services
echo -e "${YELLOW}Current service status:${NC}"
docker-compose -f $COMPOSE_FILE ps

echo -e "${GREEN}Deployment completed successfully!${NC}"

# Send notification (optional)
if command_exists "mail"; then
    echo "Deployment of AI Writing Platform completed at $(date)" | mail -s "Deployment Success" admin@yourdomain.com
fi