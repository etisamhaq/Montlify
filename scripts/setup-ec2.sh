#!/bin/bash

# EC2 Initial Setup Script for AI Writing Platform
# Run this script on a fresh Ubuntu 22.04 EC2 instance

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration variables
REPO_URL="https://github.com/yourusername/ai-writing-platform.git"
APP_DIR="/home/ubuntu/ai-writing-platform"
DOMAIN="your-domain.com"
EMAIL="admin@your-domain.com"

print_status() {
    echo -e "${GREEN}[SETUP]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

# Function to check if running as root or with sudo
check_root() {
    if [ "$EUID" -ne 0 ]; then 
        print_error "Please run this script with sudo"
        exit 1
    fi
}

# Update system
update_system() {
    print_status "Updating system packages..."
    apt update && apt upgrade -y
    apt autoremove -y
}

# Install Python 3.11
install_python() {
    print_status "Installing Python 3.11..."
    apt install software-properties-common -y
    add-apt-repository ppa:deadsnakes/ppa -y
    apt update
    apt install python3.11 python3.11-venv python3.11-dev python3-pip -y
    
    # Set Python 3.11 as default
    update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1
    
    print_info "Python version: $(python3 --version)"
}

# Install Node.js
install_nodejs() {
    print_status "Installing Node.js 18..."
    curl -fsSL https://deb.nodesource.com/setup_18.x | bash -
    apt-get install -y nodejs
    
    print_info "Node.js version: $(node --version)"
    print_info "npm version: $(npm --version)"
}

# Install Docker
install_docker() {
    print_status "Installing Docker..."
    
    # Remove old versions
    apt-get remove docker docker-engine docker.io containerd runc 2>/dev/null || true
    
    # Install Docker
    apt-get update
    apt-get install -y \
        ca-certificates \
        curl \
        gnupg \
        lsb-release
    
    # Add Docker's official GPG key
    mkdir -p /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    
    # Set up repository
    echo \
        "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
        $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
    
    # Install Docker Engine
    apt-get update
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin docker-compose
    
    # Add ubuntu user to docker group
    usermod -aG docker ubuntu
    
    # Start and enable Docker
    systemctl start docker
    systemctl enable docker
    
    print_info "Docker version: $(docker --version)"
}

# Install essential packages
install_essentials() {
    print_status "Installing essential packages..."
    apt install -y \
        nginx \
        redis-server \
        supervisor \
        git \
        build-essential \
        postgresql-client \
        certbot \
        python3-certbot-nginx \
        htop \
        ncdu \
        net-tools \
        ufw \
        fail2ban
}

# Configure firewall
configure_firewall() {
    print_status "Configuring firewall..."
    
    ufw allow 22/tcp   # SSH
    ufw allow 80/tcp   # HTTP
    ufw allow 443/tcp  # HTTPS
    ufw allow 8000/tcp # Django dev server (temporary)
    
    # Enable firewall
    ufw --force enable
    
    print_info "Firewall configured and enabled"
}

# Configure Redis
configure_redis() {
    print_status "Configuring Redis..."
    
    # Backup original config
    cp /etc/redis/redis.conf /etc/redis/redis.conf.backup
    
    # Configure Redis
    cat >> /etc/redis/redis.conf << EOF

# Custom configuration for AI Writing Platform
maxmemory 256mb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
EOF
    
    # Restart Redis
    systemctl restart redis-server
    systemctl enable redis-server
    
    print_info "Redis configured and running"
}

# Setup application directory
setup_application() {
    print_status "Setting up application..."
    
    # Switch to ubuntu user for git operations
    su - ubuntu << EOF
        cd /home/ubuntu
        
        # Clone repository
        if [ ! -d "$APP_DIR" ]; then
            git clone $REPO_URL
        else
            cd $APP_DIR
            git pull origin main
        fi
EOF
    
    # Create necessary directories
    mkdir -p /var/log/ai-writing
    mkdir -p /home/ubuntu/backups
    
    # Set permissions
    chown -R ubuntu:ubuntu $APP_DIR
    chown -R ubuntu:ubuntu /var/log/ai-writing
    chown -R ubuntu:ubuntu /home/ubuntu/backups
    
    print_info "Application directory set up at $APP_DIR"
}

# Create environment file template
create_env_template() {
    print_status "Creating environment file template..."
    
    cat > $APP_DIR/.env.example << 'EOF'
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=your-domain.com,your-ec2-public-ip
CORS_ALLOWED_ORIGINS=https://your-domain.com

# Database (RDS PostgreSQL)
DATABASE_URL=postgresql://username:password@rds-endpoint:5432/dbname

# Redis (local)
REDIS_URL=redis://localhost:6379/0

# AI Services
GROQ_API_KEY=your-groq-api-key

# Payment Services
POLAR_ACCESS_TOKEN=your-polar-token
POLAR_WEBHOOK_SECRET=your-webhook-secret

# Email Services
SENDGRID_API_KEY=your-sendgrid-key
DEFAULT_FROM_EMAIL=noreply@your-domain.com

# Security
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True

# Frontend
REACT_APP_API_URL=https://your-domain.com/api
REACT_APP_GOOGLE_ANALYTICS_ID=your-ga-id
EOF
    
    chown ubuntu:ubuntu $APP_DIR/.env.example
    
    print_warning "Remember to copy .env.example to .env and fill in your actual values"
}

# Create docker-compose.prod.yml
create_docker_compose() {
    print_status "Creating production Docker Compose file..."
    
    cat > $APP_DIR/docker-compose.prod.yml << 'EOF'
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: ai-writing-backend
    environment:
      - DJANGO_SETTINGS_MODULE=core.settings
    env_file:
      - .env
    volumes:
      - ./backend:/app
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    ports:
      - "8000:8000"
    depends_on:
      - redis
    restart: unless-stopped
    command: gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 3

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      args:
        - REACT_APP_API_URL=${REACT_APP_API_URL}
    container_name: ai-writing-frontend
    env_file:
      - .env
    ports:
      - "3000:3000"
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    container_name: ai-writing-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

  celery:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: ai-writing-celery
    env_file:
      - .env
    volumes:
      - ./backend:/app
    depends_on:
      - redis
    restart: unless-stopped
    command: celery -A core worker -l info

  celery-beat:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: ai-writing-celery-beat
    env_file:
      - .env
    volumes:
      - ./backend:/app
    depends_on:
      - redis
    restart: unless-stopped
    command: celery -A core beat -l info

volumes:
  static_volume:
  media_volume:
  redis_data:
EOF
    
    chown ubuntu:ubuntu $APP_DIR/docker-compose.prod.yml
}

# Configure Nginx
configure_nginx() {
    print_status "Configuring Nginx..."
    
    # Create Nginx configuration
    cat > /etc/nginx/sites-available/ai-writing-platform << EOF
upstream backend {
    server localhost:8000;
}

upstream frontend {
    server localhost:3000;
}

server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;
    
    location / {
        return 301 https://\$server_name\$request_uri;
    }
}

server {
    listen 443 ssl http2;
    server_name $DOMAIN www.$DOMAIN;
    
    # SSL certificates will be added by certbot
    
    client_max_body_size 10M;
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    
    # Frontend
    location / {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
    
    # Backend API
    location /api {
        proxy_pass http://backend;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
    
    # Django Admin
    location /admin {
        proxy_pass http://backend;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
    
    # Static files
    location /static {
        alias $APP_DIR/backend/staticfiles;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    # Media files
    location /media {
        alias $APP_DIR/backend/media;
        expires 7d;
        add_header Cache-Control "public";
    }
}
EOF
    
    # Enable site
    ln -sf /etc/nginx/sites-available/ai-writing-platform /etc/nginx/sites-enabled/
    
    # Remove default site
    rm -f /etc/nginx/sites-enabled/default
    
    # Test configuration
    nginx -t
    
    # Reload Nginx
    systemctl reload nginx
    
    print_info "Nginx configured"
}

# Configure fail2ban
configure_fail2ban() {
    print_status "Configuring fail2ban..."
    
    # Create jail configuration
    cat > /etc/fail2ban/jail.local << 'EOF'
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log

[nginx-http-auth]
enabled = true
filter = nginx-http-auth
port = http,https
logpath = /var/log/nginx/error.log

[nginx-noscript]
enabled = true
port = http,https
filter = nginx-noscript
logpath = /var/log/nginx/access.log
maxretry = 6

[nginx-badbots]
enabled = true
port = http,https
filter = nginx-badbots
logpath = /var/log/nginx/access.log
maxretry = 2

[nginx-noproxy]
enabled = true
port = http,https
filter = nginx-noproxy
logpath = /var/log/nginx/error.log
maxretry = 2
EOF
    
    # Restart fail2ban
    systemctl restart fail2ban
    systemctl enable fail2ban
    
    print_info "fail2ban configured"
}

# Create systemd service for auto-start
create_systemd_service() {
    print_status "Creating systemd service..."
    
    cat > /etc/systemd/system/ai-writing-platform.service << 'EOF'
[Unit]
Description=AI Writing Platform Docker Compose
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/ai-writing-platform
ExecStart=/usr/bin/docker-compose -f docker-compose.prod.yml up -d
ExecStop=/usr/bin/docker-compose -f docker-compose.prod.yml down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF
    
    systemctl daemon-reload
    systemctl enable ai-writing-platform
    
    print_info "Systemd service created"
}

# Create backup script
create_backup_script() {
    print_status "Creating backup script..."
    
    cat > /home/ubuntu/backup.sh << 'EOF'
#!/bin/bash

# Backup script for AI Writing Platform

BACKUP_DIR="/home/ubuntu/backups"
DATE=$(date +%Y%m%d_%H%M%S)
APP_DIR="/home/ubuntu/ai-writing-platform"

# Create backup directory
mkdir -p $BACKUP_DIR

# Backup database
cd $APP_DIR
docker-compose -f docker-compose.prod.yml exec -T backend \
    python manage.py dumpdata > $BACKUP_DIR/db_backup_$DATE.json

# Backup media files
tar -czf $BACKUP_DIR/media_backup_$DATE.tar.gz $APP_DIR/backend/media/

# Keep only last 7 days of backups
find $BACKUP_DIR -name "*.json" -mtime +7 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "Backup completed: $DATE"
EOF
    
    chmod +x /home/ubuntu/backup.sh
    chown ubuntu:ubuntu /home/ubuntu/backup.sh
    
    # Add to crontab
    (crontab -u ubuntu -l 2>/dev/null; echo "0 2 * * * /home/ubuntu/backup.sh") | crontab -u ubuntu -
    
    print_info "Backup script created and scheduled"
}

# Create monitoring script
create_monitoring_script() {
    print_status "Creating monitoring script..."
    
    cat > /home/ubuntu/monitor.sh << 'EOF'
#!/bin/bash

# Simple monitoring script

check_service() {
    service=$1
    if docker ps | grep -q $service; then
        echo "✓ $service is running"
    else
        echo "✗ $service is NOT running"
        # Restart service
        cd /home/ubuntu/ai-writing-platform
        docker-compose -f docker-compose.prod.yml restart $service
    fi
}

echo "=== AI Writing Platform Status ==="
echo "Date: $(date)"
echo ""

# Check Docker services
check_service "ai-writing-backend"
check_service "ai-writing-frontend"
check_service "ai-writing-redis"
check_service "ai-writing-celery"

echo ""
echo "=== System Resources ==="
echo "Memory: $(free -h | grep Mem | awk '{print $3 " / " $2}')"
echo "Disk: $(df -h / | tail -1 | awk '{print $3 " / " $2 " (" $5 ")"}')"
echo "Load: $(uptime | awk -F'load average:' '{print $2}')"

echo ""
echo "=== Recent Errors ==="
docker-compose -f /home/ubuntu/ai-writing-platform/docker-compose.prod.yml logs --tail 10 backend 2>&1 | grep ERROR || echo "No recent errors"
EOF
    
    chmod +x /home/ubuntu/monitor.sh
    chown ubuntu:ubuntu /home/ubuntu/monitor.sh
    
    print_info "Monitoring script created"
}

# Main setup function
main() {
    print_status "Starting EC2 setup for AI Writing Platform..."
    
    check_root
    update_system
    install_python
    install_nodejs
    install_docker
    install_essentials
    configure_firewall
    configure_redis
    setup_application
    create_env_template
    create_docker_compose
    configure_nginx
    configure_fail2ban
    create_systemd_service
    create_backup_script
    create_monitoring_script
    
    print_status "Setup completed successfully!"
    print_info "Next steps:"
    print_info "1. Copy .env.example to .env and fill in your values"
    print_info "2. Run: cd $APP_DIR && sudo docker-compose -f docker-compose.prod.yml up -d"
    print_info "3. Run: sudo docker-compose -f docker-compose.prod.yml exec backend python manage.py migrate"
    print_info "4. Run: sudo docker-compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser"
    print_info "5. Run: sudo docker-compose -f docker-compose.prod.yml exec backend python init_db.py"
    print_info "6. Configure SSL: sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN"
    print_info "7. Test your application at http://your-ec2-ip:8000"
    
    print_warning "Remember to:"
    print_warning "- Set up your RDS database"
    print_warning "- Configure your domain DNS"
    print_warning "- Update security group rules"
    print_warning "- Set up CloudWatch monitoring"
}

# Run main function
main