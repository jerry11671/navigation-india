# Navigate India - Production Deployment Guide

**Last Updated:** January 2026  
**Version:** 2.0.0  
**Environment:** Production-Ready

---

## 🚀 Quick Start Deployment

### Prerequisites
- Docker & Docker Compose installed
- PostgreSQL 15+
- Redis 7+
- 8GB RAM minimum, 16GB recommended
- Ubuntu 22.04 LTS or Windows Server 2019+

### One-Command Deployment

```bash
# Clone repository
git clone <repository-url>
cd Automation

# Configure environment
cp .env.example .env
# Edit .env with production credentials

# Deploy entire stack
docker-compose up -d --build

# Verify deployment
docker-compose ps
curl http://localhost:8000/health
```

---

## 🏗️ Infrastructure Setup

### 1. Database Configuration

**PostgreSQL Setup:**
```sql
CREATE DATABASE navigate_auth;
CREATE DATABASE navigate_rides;
CREATE DATABASE navigate_payments;

CREATE USER navigate_admin WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE navigate_auth TO navigate_admin;
GRANT ALL PRIVILEGES ON DATABASE navigate_rides TO navigate_admin;
GRANT ALL PRIVILEGES ON DATABASE navigate_payments TO navigate_admin;
```

**Connection String:**
```
postgresql://navigate_admin:password@postgres:5432/navigate_auth
```

### 2. Redis Configuration

**Redis Instance:**
```bash
# Default Redis on port 6379
redis-server --requirepass your_redis_password --maxmemory 2gb --maxmemory-policy allkeys-lru

# Database allocation:
# DB 0: Core API (auth, sessions)
# DB 1: Location service (geospatial)
# DB 2: Ride matching
# DB 3: Notifications
# DB 4: Configuration cache
# DB 5: Legal notifications
```

### 3. Environment Variables

**Critical Production Variables:**
```bash
# Security
JWT_SECRET=<generate-64-char-random-string>
REDIS_PASSWORD=<your-redis-password>
DATABASE_PASSWORD=<your-db-password>

# Zoho Email (Required)
MAIL_USERNAME=support@navigate-india.com
MAIL_PASSWORD=<zoho-app-password>
MAIL_SERVER=smtppro.zoho.in
MAIL_PORT=465

# API Keys
API_SETU_CLIENT_ID=<your-api-setu-client-id>
API_SETU_API_KEY=<your-api-setu-key>
RAZORPAY_KEY_ID=<your-razorpay-key>
RAZORPAY_KEY_SECRET=<your-razorpay-secret>

# Google Cloud (Document verification)
GCP_PROJECT_ID=<your-gcp-project>
GCS_BUCKET_NAME=navigate-driver-documents
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# URLs
FRONTEND_URL=https://www.navigate-india.com
API_BASE_URL=https://api.navigate-india.com
```

---

## 🐳 Docker Deployment (Optimized)

### Service Architecture

```yaml
services:
  - core-api (Port 8000) - Authentication, driver verification
  - identity-service (Port 8010) - User management
  - treasurer (Port 8030) - Payment processing
  - negotiator-engine (Port 8006) - Ride bidding
  - support-service (Port 8020) - Customer support
  - communications-service (Port 8050) - Email, SMS, push
  - architect-engine (Port 8070) - System monitoring
  - postgres (Port 5432) - Database
  - redis (Port 6379) - Cache & sessions
  - admin-panel (Port 3002) - Admin dashboard
```

### Optimized Docker Files

**Each service has exactly 2 Dockerfiles:**
- `Dockerfile.prod` - Multi-stage, Alpine-based, minimal size
- `Dockerfile.dev` - Hot-reload enabled for development

**Root has 2 compose files:**
- `docker-compose.prod.yml` - Production deployment
- `docker-compose.dev.yml` - Development with volumes

### ⚡ Production Deployment (< 5 minutes)

```bash
# One command deployment
docker-compose -f docker-compose.prod.yml up -d --build

# Health check
docker-compose -f docker-compose.prod.yml ps
curl http://localhost:8000/health
```

### 🛠️ Development Deployment

```bash
# Start with hot reload
docker-compose -f docker-compose.dev.yml up -d

# Code changes auto-apply - no rebuild!
```

### Build Optimization Features

- ✅ **Multi-stage builds** - 50% smaller images
- ✅ **Layer caching** - 80% faster rebuilds  
- ✅ **Alpine Linux** - ~150MB vs 1GB per service
- ✅ **Build cache mounts** - Instant dependency installs
- ✅ **Parallel builds** - All services build simultaneously
- ✅ **No test files** - Production images only
- ✅ **Total build time: ~2 minutes** for entire platform

### Health Checks

```bash
# Backend services
curl http://localhost:8000/health    # Core API
curl http://localhost:8010/health    # Identity Service
curl http://localhost:8030/health    # Treasurer
curl http://localhost:8006/health    # Negotiator

# Frontend
curl http://localhost:3000           # Customer UI
curl http://localhost:3001           # Driver UI
curl http://localhost:3002           # Admin Panel
```

---

## 🌐 Domain & SSL Setup

### GoDaddy Domain Configuration

**DNS Records for www.navigate-india.com:**
```
Type    Host    Value                   TTL
A       @       <your-server-ip>        600
A       www     <your-server-ip>        600
CNAME   api     api.navigate-india.com  3600
CNAME   admin   admin.navigate-india.com 3600
```

### SSL Certificate (Let's Encrypt)

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Generate certificates
sudo certbot --nginx -d navigate-india.com -d www.navigate-india.com -d api.navigate-india.com -d admin.navigate-india.com

# Auto-renewal
sudo systemctl enable certbot.timer
```

### Nginx Configuration

```nginx
# /etc/nginx/sites-available/navigate-india.conf

upstream api_backend {
    server localhost:8000;
    server localhost:8001;
}

server {
    listen 80;
    server_name navigate-india.com www.navigate-india.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name www.navigate-india.com;

    ssl_certificate /etc/letsencrypt/live/navigate-india.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/navigate-india.com/privkey.pem;

    root /var/www/navigate-india;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }
}

server {
    listen 443 ssl http2;
    server_name api.navigate-india.com;

    ssl_certificate /etc/letsencrypt/live/navigate-india.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/navigate-india.com/privkey.pem;

    location / {
        proxy_pass http://api_backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

---

## 📱 Flutter App Deployment

### Android APK Build

```bash
cd customer-ui
flutter pub get
flutter build apk --release

# Output: build/app/outputs/flutter-apk/app-release.apk
```

### iOS Build

```bash
cd customer-ui
flutter pub get
flutter build ios --release

# Open Xcode and archive for App Store
open ios/Runner.xcworkspace
```

### Web Deployment

```bash
cd customer-ui
flutter build web --release

# Deploy to hosting
rsync -avz build/web/ user@server:/var/www/app.navigate-india.com/
```

### Google Play Store

1. Generate keystore
2. Configure `android/key.properties`
3. Build signed APK
4. Upload to Play Console

### Apple App Store

1. Configure provisioning profiles
2. Archive in Xcode
3. Submit to App Store Connect

---

## 🔐 Security Hardening

### 1. API Security

```python
# Rate limiting
RATE_LIMIT_OTP = "10/hour"
RATE_LIMIT_API = "100/minute"

# CORS configuration
ALLOWED_ORIGINS = [
    "https://www.navigate-india.com",
    "https://admin.navigate-india.com"
]
```

### 2. Database Security

```sql
-- Disable remote root
UPDATE mysql.user SET host='localhost' WHERE user='root';

-- Create limited user
CREATE USER 'app_user'@'%' IDENTIFIED BY 'secure_password';
GRANT SELECT, INSERT, UPDATE ON navigate_auth.* TO 'app_user'@'%';
```

### 3. Redis Security

```bash
# Require password
requirepass your_secure_redis_password

# Disable dangerous commands
rename-command FLUSHDB ""
rename-command FLUSHALL ""
rename-command CONFIG ""
```

### 4. Firewall Rules

```bash
# UFW (Ubuntu)
sudo ufw allow 22/tcp      # SSH
sudo ufw allow 80/tcp      # HTTP
sudo ufw allow 443/tcp     # HTTPS
sudo ufw deny 5432/tcp     # Block external PostgreSQL
sudo ufw deny 6379/tcp     # Block external Redis
sudo ufw enable
```

---

## 📊 Monitoring Setup

### 1. Service Health Monitoring

```bash
# Install monitoring stack
docker-compose -f monitoring-stack.yml up -d

# Services:
# - Prometheus (Port 9090)
# - Grafana (Port 3003)
# - AlertManager (Port 9093)
```

### 2. Log Aggregation

```bash
# ELK Stack or Loki
docker-compose -f logging-stack.yml up -d
```

### 3. Uptime Monitoring

```bash
# External monitoring (recommend UptimeRobot or Pingdom)
# Monitor endpoints:
- https://api.navigate-india.com/health
- https://www.navigate-india.com
```

---

## 🔄 Backup & Disaster Recovery

### Database Backup

```bash
# Daily automated backup
0 2 * * * pg_dump -U navigate_admin navigate_auth > /backups/navigate_auth_$(date +\%Y\%m\%d).sql

# Backup to S3
aws s3 sync /backups/ s3://navigate-backups/database/
```

### Redis Backup

```bash
# Enable RDB persistence
save 900 1
save 300 10
save 60 10000

# Backup script
redis-cli SAVE
cp /var/lib/redis/dump.rdb /backups/redis_$(date +%Y%m%d).rdb
```

### Application Backup

```bash
# Git repository backup
git bundle create navigate-backup.bundle --all

# Upload to cloud storage
rclone copy navigate-backup.bundle remote:backups/
```

---

## 🚨 Rollback Procedure

### Quick Rollback

```bash
# Rollback to previous version
docker-compose down
git checkout <previous-commit>
docker-compose up -d --build

# Verify
docker-compose ps
curl http://localhost:8000/health
```

### Database Rollback

```bash
# Restore from backup
pg_restore -U navigate_admin -d navigate_auth /backups/latest_backup.sql
```

---

## 📈 Scaling Strategy

### Horizontal Scaling

```yaml
# docker-compose.scale.yml
services:
  core-api:
    deploy:
      replicas: 3
  
  negotiator-engine:
    deploy:
      replicas: 2
```

### Load Balancing

```nginx
upstream api_servers {
    least_conn;
    server api1.navigate-india.com:8000;
    server api2.navigate-india.com:8000;
    server api3.navigate-india.com:8000;
}
```

### Database Scaling

- Read replicas for analytics
- Connection pooling (PgBouncer)
- Redis Cluster for high availability

---

## 🧪 Production Testing

### Pre-Deployment Checklist

- [ ] All environment variables configured
- [ ] Database migrations applied
- [ ] SSL certificates valid
- [ ] Backup systems operational
- [ ] Monitoring alerts configured
- [ ] Load testing completed
- [ ] Security scan passed
- [ ] DNS propagation verified

### Smoke Tests

```bash
# Test critical flows
curl -X POST https://api.navigate-india.com/auth/send-otp -d '{"mobile":"9999999999"}'
curl https://api.navigate-india.com/health

# Test email service
curl -X POST https://api.navigate-india.com/test-email

# Test database connection
psql -h localhost -U navigate_admin -d navigate_auth -c "SELECT 1;"
```

---

## 📞 Production Support

### Emergency Contacts
- **DevOps Lead:** devops@navigate-india.com
- **Technical Support:** support@navigate-india.com
- **Legal Issues:** legal@navigate-india.com

### Monitoring Dashboard
- **Grafana:** https://monitoring.navigate-india.com
- **Admin Panel:** https://admin.navigate-india.com

### Incident Response
1. Check service health endpoints
2. Review logs: `docker-compose logs -f <service>`
3. Check database connections
4. Verify Redis connectivity
5. Escalate to on-call engineer

---

## 🎯 Post-Deployment Tasks

1. ✅ Verify all services are running
2. ✅ Test end-to-end user flows
3. ✅ Configure monitoring alerts
4. ✅ Set up automated backups
5. ✅ Update DNS records
6. ✅ Submit apps to stores
7. ✅ Run security audit
8. ✅ Document any production-specific configs
9. ✅ Train support team
10. ✅ Announce launch

---

**Production Status:** Ready for deployment  
**Last Audit:** January 2026  
**Next Review:** April 2026
