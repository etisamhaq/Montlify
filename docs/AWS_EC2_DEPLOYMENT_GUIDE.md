# AWS EC2 Deployment Guide for AI Writing Platform

## Prerequisites
- AWS Account with billing enabled
- Domain name (optional but recommended)
- SSL certificate (Let's Encrypt recommended)
- Local machine with AWS CLI installed

## Step 1: Launch EC2 Instance

### 1.1 Choose Instance Type
1. Log into AWS Console → EC2 → Launch Instance
2. Name: `ai-writing-platform-prod`
3. Choose Ubuntu Server 22.04 LTS (HVM), SSD Volume Type
4. Instance type: 
   - Minimum: `t3.medium` (2 vCPU, 4 GB RAM)
   - Recommended: `t3.large` (2 vCPU, 8 GB RAM)
   - For production: `t3.xlarge` or higher

### 1.2 Configure Instance Details
- Network: Default VPC
- Subnet: Choose any available
- Auto-assign Public IP: Enable
- Storage: 30 GB gp3 (minimum)

### 1.3 Configure Security Group
Create new security group with rules:
```
- SSH (22): Your IP only
- HTTP (80): 0.0.0.0/0
- HTTPS (443): 0.0.0.0/0
- Custom TCP (8000): Your IP (for testing)
- PostgreSQL (5432): Security group ID only (if using RDS)
```

### 1.4 Create/Select Key Pair
- Create new key pair
- Download `.pem` file and save securely
- chmod 400 your-key.pem

## Step 2: Set Up RDS PostgreSQL (Recommended)

### 2.1 Create RDS Instance
1. Navigate to RDS → Create database
2. Choose PostgreSQL
3. Template: Free tier or Production
4. Settings:
   - DB instance identifier: `ai-writing-platform-db`
   - Master username: `postgres`
   - Master password: (generate secure password)
5. Instance configuration:
   - Burstable classes: `db.t3.micro` (free tier) or `db.t3.small`
6. Storage: 20 GB gp2
7. Connectivity:
   - VPC: Same as EC2
   - Public access: No
   - VPC security group: Create new
   - Database port: 5432
8. Database name: `aiwritingplatform`

### 2.2 Configure Security Group
Add inbound rule:
- Type: PostgreSQL
- Source: EC2 security group ID

## Step 3: Connect to EC2 Instance

```bash
ssh -i your-key.pem ubuntu@your-ec2-public-ip
```

## Step 4: Initial Server Setup

### 4.1 Update System
```bash
sudo apt update && sudo apt upgrade -y
```

### 4.2 Install Required Software
```bash
# Install Python 3.11
sudo apt install software-properties-common -y
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-dev -y

# Install Node.js 18
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# Install essential packages
sudo apt install -y \
    nginx \
    redis-server \
    supervisor \
    git \
    build-essential \
    postgresql-client \
    certbot \
    python3-certbot-nginx

# Install Docker and Docker Compose
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu
sudo apt install docker-compose -y
```

### 4.3 Configure Firewall
```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp  # Remove after testing
sudo ufw enable
```

## Step 5: Clone and Configure Application

### 5.1 Clone Repository
```bash
cd /home/ubuntu
git clone https://github.com/yourusername/ai-writing-platform.git
cd ai-writing-platform
```

### 5.2 Set Up Environment Variables
```bash
# Create production environment file
cat > .env.production << EOF
# Django Settings
SECRET_KEY=$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')
DEBUG=False
ALLOWED_HOSTS=your-domain.com,your-ec2-public-ip
CORS_ALLOWED_ORIGINS=https://your-domain.com

# Database (RDS)
DATABASE_URL=postgresql://postgres:your-password@your-rds-endpoint:5432/aiwritingplatform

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
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True

# Frontend
REACT_APP_API_URL=https://your-domain.com/api
REACT_APP_GOOGLE_ANALYTICS_ID=your-ga-id
EOF
```

## Step 6: Deploy with Docker (Recommended Method)

### 6.1 Build and Run Containers
```bash
# Copy production env
cp .env.production .env

# Build and start services
sudo docker-compose -f docker-compose.prod.yml build
sudo docker-compose -f docker-compose.prod.yml up -d

# Run migrations
sudo docker-compose -f docker-compose.prod.yml exec backend python manage.py migrate

# Create superuser
sudo docker-compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser

# Initialize tools
sudo docker-compose -f docker-compose.prod.yml exec backend python init_db.py

# Collect static files
sudo docker-compose -f docker-compose.prod.yml exec backend python manage.py collectstatic --noinput
```

## Step 7: Configure Nginx

### 7.1 Create Nginx Configuration
```bash
sudo nano /etc/nginx/sites-available/ai-writing-platform
```

Add configuration:
```nginx
upstream backend {
    server localhost:8000;
}

server {
    listen 80;
    server_name your-domain.com www.your-domain.com;
    
    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com www.your-domain.com;
    
    # SSL certificates (will be added by certbot)
    # ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    # ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    
    client_max_body_size 10M;
    
    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
    
    # Backend API
    location /api {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Django Admin
    location /admin {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Static files
    location /static {
        alias /home/ubuntu/ai-writing-platform/backend/staticfiles;
    }
    
    # Media files
    location /media {
        alias /home/ubuntu/ai-writing-platform/backend/media;
    }
}
```

### 7.2 Enable Site
```bash
sudo ln -s /etc/nginx/sites-available/ai-writing-platform /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

## Step 8: Set Up SSL with Let's Encrypt

```bash
sudo certbot --nginx -d your-domain.com -d www.your-domain.com
```

Follow prompts to:
- Enter email
- Agree to terms
- Choose redirect option (recommended)

## Step 9: Configure Systemd Services (Alternative to Docker)

If not using Docker, create systemd services:

### 9.1 Backend Service
```bash
sudo nano /etc/systemd/system/ai-writing-backend.service
```

```ini
[Unit]
Description=AI Writing Platform Backend
After=network.target

[Service]
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/ai-writing-platform/backend
Environment="PATH=/home/ubuntu/ai-writing-platform/backend/venv/bin"
ExecStart=/home/ubuntu/ai-writing-platform/backend/venv/bin/gunicorn \
    --workers 3 \
    --bind 0.0.0.0:8000 \
    --error-logfile /var/log/ai-writing/gunicorn-error.log \
    --access-logfile /var/log/ai-writing/gunicorn-access.log \
    core.wsgi:application

Restart=always

[Install]
WantedBy=multi-user.target
```

### 9.2 Frontend Service
```bash
sudo nano /etc/systemd/system/ai-writing-frontend.service
```

```ini
[Unit]
Description=AI Writing Platform Frontend
After=network.target

[Service]
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/ai-writing-platform/frontend
Environment="NODE_ENV=production"
Environment="PORT=3000"
ExecStart=/usr/bin/npm start
Restart=always

[Install]
WantedBy=multi-user.target
```

### 9.3 Celery Service
```bash
sudo nano /etc/systemd/system/ai-writing-celery.service
```

```ini
[Unit]
Description=AI Writing Platform Celery
After=network.target

[Service]
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/ai-writing-platform/backend
Environment="PATH=/home/ubuntu/ai-writing-platform/backend/venv/bin"
ExecStart=/home/ubuntu/ai-writing-platform/backend/venv/bin/celery \
    -A core worker \
    --loglevel=info \
    --logfile=/var/log/ai-writing/celery.log

Restart=always

[Install]
WantedBy=multi-user.target
```

### 9.4 Enable Services
```bash
sudo systemctl daemon-reload
sudo systemctl enable ai-writing-backend
sudo systemctl enable ai-writing-frontend
sudo systemctl enable ai-writing-celery
sudo systemctl start ai-writing-backend
sudo systemctl start ai-writing-frontend
sudo systemctl start ai-writing-celery
```

## Step 10: Set Up Monitoring

### 10.1 Install Monitoring Tools
```bash
# Install htop for system monitoring
sudo apt install htop -y

# Install netdata for comprehensive monitoring
bash <(curl -Ss https://my-netdata.io/kickstart.sh)
```

### 10.2 Configure CloudWatch (Optional)
```bash
# Install CloudWatch agent
wget https://s3.amazonaws.com/amazoncloudwatch-agent/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
sudo dpkg -i amazon-cloudwatch-agent.deb
```

## Step 11: Set Up Backups

### 11.1 Database Backups
Create backup script:
```bash
nano /home/ubuntu/backup-db.sh
```

```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/ubuntu/backups"
mkdir -p $BACKUP_DIR

# Backup database
PGPASSWORD=your-password pg_dump \
    -h your-rds-endpoint \
    -U postgres \
    -d aiwritingplatform \
    > $BACKUP_DIR/db_backup_$DATE.sql

# Keep only last 7 days of backups
find $BACKUP_DIR -name "db_backup_*.sql" -mtime +7 -delete

# Optional: Upload to S3
# aws s3 cp $BACKUP_DIR/db_backup_$DATE.sql s3://your-backup-bucket/
```

### 11.2 Schedule Backups
```bash
chmod +x /home/ubuntu/backup-db.sh
crontab -e
```

Add:
```
0 2 * * * /home/ubuntu/backup-db.sh
```

## Step 12: Performance Optimization

### 12.1 Configure Redis for Caching
```bash
sudo nano /etc/redis/redis.conf
```

Update:
```
maxmemory 256mb
maxmemory-policy allkeys-lru
```

### 12.2 Enable Gzip in Nginx
Already configured in nginx config above.

### 12.3 Set Up CDN (Optional)
Configure CloudFront for static assets:
1. Create CloudFront distribution
2. Point origin to your EC2 instance
3. Configure behaviors for /static and /media

## Step 13: Security Hardening

### 13.1 Configure Fail2ban
```bash
sudo apt install fail2ban -y
sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

### 13.2 Regular Updates
```bash
# Create update script
nano /home/ubuntu/update-system.sh
```

```bash
#!/bin/bash
sudo apt update
sudo apt upgrade -y
sudo apt autoremove -y
```

### 13.3 Set Up AWS Security
- Enable AWS CloudTrail
- Configure AWS Config
- Set up AWS GuardDuty
- Enable VPC Flow Logs

## Step 14: Domain Configuration

### 14.1 Route 53 Setup (if using AWS)
1. Create hosted zone for your domain
2. Add A record pointing to EC2 Elastic IP
3. Add CNAME for www subdomain

### 14.2 External DNS
Update your domain registrar's nameservers to point to:
- Your EC2 Elastic IP (A record)
- www CNAME to your domain

## Step 15: Post-Deployment Checklist

- [ ] Test all API endpoints
- [ ] Verify payment integration
- [ ] Test email sending
- [ ] Check SSL certificate
- [ ] Verify database connections
- [ ] Test file uploads
- [ ] Monitor error logs
- [ ] Set up alerting
- [ ] Document API keys securely
- [ ] Create deployment rollback plan

## Maintenance Commands

### View Logs
```bash
# Docker logs
sudo docker-compose -f docker-compose.prod.yml logs -f

# Nginx logs
sudo tail -f /var/log/nginx/error.log

# System logs
sudo journalctl -u ai-writing-backend -f
```

### Update Application
```bash
cd /home/ubuntu/ai-writing-platform
git pull origin main
sudo docker-compose -f docker-compose.prod.yml build
sudo docker-compose -f docker-compose.prod.yml down
sudo docker-compose -f docker-compose.prod.yml up -d
sudo docker-compose -f docker-compose.prod.yml exec backend python manage.py migrate
```

### Monitor Resources
```bash
# Check disk usage
df -h

# Check memory
free -m

# Check processes
htop

# Check Docker
sudo docker ps
sudo docker stats
```

## Troubleshooting

### Common Issues

1. **502 Bad Gateway**
   - Check if backend is running: `sudo docker ps`
   - Check nginx config: `sudo nginx -t`
   - Check logs: `sudo docker-compose logs backend`

2. **Database Connection Failed**
   - Verify RDS security group
   - Check DATABASE_URL in .env
   - Test connection: `psql -h your-rds-endpoint -U postgres -d aiwritingplatform`

3. **Static Files Not Loading**
   - Run collectstatic: `sudo docker-compose exec backend python manage.py collectstatic`
   - Check nginx static files path
   - Verify file permissions

4. **SSL Certificate Issues**
   - Renew certificate: `sudo certbot renew`
   - Check certificate status: `sudo certbot certificates`

## Cost Optimization

### Estimated Monthly Costs
- EC2 t3.medium: ~$30
- RDS db.t3.micro: ~$15
- EBS Storage (30GB): ~$3
- Data Transfer: ~$10
- Total: ~$58/month

### Cost Saving Tips
1. Use Reserved Instances for 1-3 year commitments (up to 72% savings)
2. Use Spot Instances for development/testing
3. Set up auto-scaling for traffic spikes
4. Use S3 for static file hosting
5. Implement CloudFront CDN for global distribution

## Support and Monitoring

### Set Up Alerts
1. CloudWatch Alarms for:
   - CPU usage > 80%
   - Memory usage > 90%
   - Disk usage > 80%
   - HTTP 5xx errors
   - Database connections

2. Application Monitoring:
   - Sentry for error tracking
   - Google Analytics for user metrics
   - Custom dashboards for business metrics

### Regular Maintenance
- Weekly: Review logs and metrics
- Monthly: Update dependencies and OS packages
- Quarterly: Review and optimize costs
- Annually: Renew domain and SSL certificates