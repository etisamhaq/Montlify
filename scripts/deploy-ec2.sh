#!/bin/bash

# AWS EC2 Deployment Script for AI Writing Platform
# This script automates the deployment process on EC2

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
APP_DIR="/home/ubuntu/ai-writing-platform"
BACKUP_DIR="/home/ubuntu/backups"
LOG_FILE="/var/log/ai-writing-deploy.log"

# Function to print colored output
print_status() {
    echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

print_error() {
    echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1"
}

# Function to check if running as ubuntu user
check_user() {
    if [ "$USER" != "ubuntu" ]; then
        print_error "This script must be run as ubuntu user"
        exit 1
    fi
}

# Function to create backup
create_backup() {
    print_status "Creating backup..."
    mkdir -p $BACKUP_DIR
    
    # Backup database
    if [ -f "$APP_DIR/.env" ]; then
        source $APP_DIR/.env
        if [ ! -z "$DATABASE_URL" ]; then
            timestamp=$(date +%Y%m%d_%H%M%S)
            docker-compose -f $APP_DIR/docker-compose.prod.yml exec -T backend \
                python manage.py dumpdata > $BACKUP_DIR/db_backup_$timestamp.json
            print_status "Database backed up to $BACKUP_DIR/db_backup_$timestamp.json"
        fi
    fi
    
    # Backup environment files
    cp $APP_DIR/.env $BACKUP_DIR/.env.backup_$(date +%Y%m%d_%H%M%S) 2>/dev/null || true
}

# Function to pull latest code
pull_latest_code() {
    print_status "Pulling latest code from repository..."
    cd $APP_DIR
    
    # Stash any local changes
    git stash
    
    # Pull latest changes
    git pull origin main
    
    if [ $? -eq 0 ]; then
        print_status "Code updated successfully"
    else
        print_error "Failed to pull latest code"
        exit 1
    fi
}

# Function to update dependencies
update_dependencies() {
    print_status "Updating dependencies..."
    
    cd $APP_DIR
    
    # Update backend dependencies if requirements.txt changed
    if git diff HEAD@{1} --name-only | grep -q "backend/requirements.txt"; then
        print_status "Updating backend dependencies..."
        docker-compose -f docker-compose.prod.yml build backend
    fi
    
    # Update frontend dependencies if package.json changed
    if git diff HEAD@{1} --name-only | grep -q "frontend/package.json"; then
        print_status "Updating frontend dependencies..."
        docker-compose -f docker-compose.prod.yml build frontend
    fi
}

# Function to run migrations
run_migrations() {
    print_status "Running database migrations..."
    cd $APP_DIR
    
    docker-compose -f docker-compose.prod.yml exec -T backend \
        python manage.py migrate --noinput
    
    if [ $? -eq 0 ]; then
        print_status "Migrations completed successfully"
    else
        print_error "Migration failed"
        exit 1
    fi
}

# Function to collect static files
collect_static() {
    print_status "Collecting static files..."
    cd $APP_DIR
    
    docker-compose -f docker-compose.prod.yml exec -T backend \
        python manage.py collectstatic --noinput
    
    if [ $? -eq 0 ]; then
        print_status "Static files collected successfully"
    else
        print_warning "Failed to collect static files"
    fi
}

# Function to restart services
restart_services() {
    print_status "Restarting services..."
    cd $APP_DIR
    
    # Restart Docker containers
    docker-compose -f docker-compose.prod.yml down
    docker-compose -f docker-compose.prod.yml up -d
    
    # Wait for services to be healthy
    sleep 10
    
    # Check if services are running
    if docker-compose -f docker-compose.prod.yml ps | grep -q "Up"; then
        print_status "Services restarted successfully"
    else
        print_error "Services failed to start"
        exit 1
    fi
    
    # Restart nginx
    sudo systemctl reload nginx
}

# Function to run health checks
health_check() {
    print_status "Running health checks..."
    
    # Check backend health
    response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/health/)
    if [ $response -eq 200 ]; then
        print_status "Backend health check passed"
    else
        print_error "Backend health check failed (HTTP $response)"
    fi
    
    # Check frontend health
    response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/)
    if [ $response -eq 200 ]; then
        print_status "Frontend health check passed"
    else
        print_error "Frontend health check failed (HTTP $response)"
    fi
    
    # Check Redis
    if redis-cli ping > /dev/null 2>&1; then
        print_status "Redis is running"
    else
        print_warning "Redis is not responding"
    fi
}

# Function to clean up old backups
cleanup_backups() {
    print_status "Cleaning up old backups..."
    find $BACKUP_DIR -name "*.json" -mtime +7 -delete
    find $BACKUP_DIR -name ".env.backup_*" -mtime +30 -delete
    print_status "Old backups cleaned up"
}

# Function to send deployment notification
send_notification() {
    status=$1
    message=$2
    
    # You can implement email or Slack notification here
    print_status "Deployment $status: $message"
    
    # Log to file
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Deployment $status: $message" >> $LOG_FILE
}

# Main deployment process
main() {
    print_status "Starting deployment process..."
    
    # Check user
    check_user
    
    # Create backup
    create_backup
    
    # Pull latest code
    pull_latest_code
    
    # Update dependencies
    update_dependencies
    
    # Run migrations
    run_migrations
    
    # Collect static files
    collect_static
    
    # Restart services
    restart_services
    
    # Run health checks
    health_check
    
    # Cleanup old backups
    cleanup_backups
    
    # Send success notification
    send_notification "SUCCESS" "Deployment completed successfully"
    
    print_status "Deployment completed successfully!"
}

# Run with error handling
{
    main
} || {
    print_error "Deployment failed!"
    send_notification "FAILED" "Deployment failed. Check logs at $LOG_FILE"
    exit 1
}