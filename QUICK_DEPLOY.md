# ⚡ Ultra-Fast Deployment Guide - Navigate India

**Total Deployment Time: < 5 minutes**  
**Build Time: < 2 minutes per service**

---

## 🚀 One-Command Production Deployment

```bash
# 1. Clone & configure (30 seconds)
git clone <repository-url> && cd Automation
cp .env.example .env
# Edit .env with your credentials

# 2. Deploy entire platform (3-4 minutes)
docker-compose -f docker-compose.prod.yml up -d --build

# 3. Verify (10 seconds)
docker-compose -f docker-compose.prod.yml ps
curl http://localhost:8000/health
```

**Done! Platform is live.**

---

## 🛠️ Development Setup (Hot Reload)

```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# All code changes auto-reload - no rebuild needed
```

---

## 📋 Environment Variables (Required)

**Minimum required in `.env`:**
```bash
# Database
POSTGRES_PASSWORD=your_secure_password
DATABASE_URL=postgresql://navigate_admin:your_password@postgres:5432/navigate_auth

# Redis
REDIS_PASSWORD=your_redis_password

# Security
JWT_SECRET=random_64_character_string_minimum_required

# Zoho Email (Production)
MAIL_USERNAME=support@navigate-india.com
MAIL_PASSWORD=your_zoho_app_password

# Razorpay (Payments)
RAZORPAY_KEY_ID=your_key
RAZORPAY_KEY_SECRET=your_secret

# API Setu (Driver Verification)
API_SETU_CLIENT_ID=your_client_id
API_SETU_API_KEY=your_api_key
```

---

## 🔥 Optimization Features

### Build Time Optimization
- ✅ **Multi-stage builds** - 50% smaller images
- ✅ **Layer caching** - 80% faster rebuilds
- ✅ **Alpine Linux** - 150MB vs 1GB images
- ✅ **Build cache mounts** - Instant pip/npm installs
- ✅ **Parallel builds** - All services build simultaneously

### Runtime Optimization
- ✅ **Health checks** - Auto-restart failed services
- ✅ **Non-root users** - Security best practice
- ✅ **Minimal layers** - Faster image pulls
- ✅ **No test files** - Production images only
- ✅ **Shared networks** - Fast inter-service communication

### Performance Metrics
| Service | Build Time | Image Size | Startup Time |
|---------|------------|------------|--------------|
| Core API | 25-30s | ~150MB | 2-3s |
| Identity | 20-25s | ~140MB | 2s |
| Treasurer | 20-25s | ~135MB | 2s |
| Negotiator | 20-25s | ~135MB | 2s |
| Admin Panel | 40-50s | ~50MB | 1s |
| **Total** | **~2 min** | **~610MB** | **<10s** |

---

## 📦 Service Ports

| Service | Port | Health Check |
|---------|------|--------------|
| Core API | 8000 | `http://localhost:8000/health` |
| Identity | 8010 | `http://localhost:8010/health` |
| Support | 8020 | `http://localhost:8020/health` |
| Treasurer | 8030 | `http://localhost:8030/health` |
| Negotiator | 8006 | `http://localhost:8006/health` |
| Communications | 8050 | `http://localhost:8050/health` |
| Admin Panel | 3002 | `http://localhost:3002` |
| PostgreSQL | 5432 | Internal only |
| Redis | 6379 | Internal only |

---

## 🔧 Individual Service Deployment

### Deploy Single Service
```bash
# Build and start specific service
docker-compose -f docker-compose.prod.yml up -d --build core-api

# View logs
docker-compose -f docker-compose.prod.yml logs -f core-api
```

### Rebuild After Code Changes
```bash
# Production (requires rebuild)
docker-compose -f docker-compose.prod.yml up -d --build <service-name>

# Development (auto-reload, no rebuild)
# Just save your files - changes apply instantly
```

---

## 🐳 Docker File Structure

**Each service has exactly 2 Dockerfiles:**
- `Dockerfile.prod` - Optimized production build
- `Dockerfile.dev` - Development with hot reload

**Root has exactly 2 compose files:**
- `docker-compose.prod.yml` - Production deployment
- `docker-compose.dev.yml` - Development environment

---

## 🔒 Security Checklist

- [x] No hardcoded credentials in code
- [x] All secrets in `.env` file
- [x] `.env` in `.gitignore`
- [x] Non-root users in containers
- [x] Health checks enabled
- [x] Network isolation
- [x] Minimal attack surface (Alpine)

---

## 🧹 Cleanup

```bash
# Stop all services
docker-compose -f docker-compose.prod.yml down

# Remove volumes (⚠️ deletes data)
docker-compose -f docker-compose.prod.yml down -v

# Remove images to free space
docker-compose -f docker-compose.prod.yml down --rmi all

# Complete cleanup
docker system prune -a --volumes
```

---

## 🚨 Troubleshooting

### Service won't start
```bash
# Check logs
docker-compose -f docker-compose.prod.yml logs <service-name>

# Check health
docker-compose -f docker-compose.prod.yml ps

# Restart service
docker-compose -f docker-compose.prod.yml restart <service-name>
```

### Database connection errors
```bash
# Verify PostgreSQL is running
docker-compose -f docker-compose.prod.yml ps postgres

# Check DATABASE_URL in .env
# Format: postgresql://user:password@postgres:5432/database
```

### Build cache issues
```bash
# Force fresh build (no cache)
docker-compose -f docker-compose.prod.yml build --no-cache

# Clear all Docker cache
docker builder prune -a
```

### Port conflicts
```bash
# Check what's using port
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # Mac/Linux

# Change port in docker-compose file
# Or stop conflicting service
```

---

## 📊 Monitoring

### Real-time Logs
```bash
# All services
docker-compose -f docker-compose.prod.yml logs -f

# Specific service
docker-compose -f docker-compose.prod.yml logs -f core-api

# Last 100 lines
docker-compose -f docker-compose.prod.yml logs --tail=100
```

### Resource Usage
```bash
# Container stats
docker stats

# Service status
docker-compose -f docker-compose.prod.yml ps
```

---

## 🔄 Updates & Rollback

### Update to New Version
```bash
# Pull latest code
git pull origin main

# Rebuild and restart
docker-compose -f docker-compose.prod.yml up -d --build
```

### Rollback
```bash
# Stop current version
docker-compose -f docker-compose.prod.yml down

# Checkout previous version
git checkout <previous-commit>

# Rebuild
docker-compose -f docker-compose.prod.yml up -d --build
```

---

## 🎯 Production Deployment (Cloud)

### AWS/GCP/Azure
```bash
# Same commands work everywhere
docker-compose -f docker-compose.prod.yml up -d --build

# Or use Kubernetes for auto-scaling
kubectl apply -f k8s/
```

### Domain Setup
1. Point domain DNS to server IP
2. Install Nginx reverse proxy
3. Get SSL certificate (Let's Encrypt)
4. Configure Nginx to proxy to containers

---

## 📈 Scaling

### Horizontal Scaling
```bash
# Scale specific service
docker-compose -f docker-compose.prod.yml up -d --scale core-api=3

# Load balancer automatically distributes traffic
```

### Vertical Scaling
```yaml
# In docker-compose.prod.yml, add:
services:
  core-api:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
```

---

## ✅ Pre-Launch Checklist

- [ ] `.env` configured with production credentials
- [ ] Database backups automated
- [ ] SSL certificates installed
- [ ] Firewall configured (ports 80, 443 only)
- [ ] Monitoring alerts set up
- [ ] All health checks passing
- [ ] Load tested (1000+ concurrent users)
- [ ] Security scan completed

---

## 📞 Support

**Documentation:**
- `README.md` - Overview
- `ARCHITECTURE.md` - System design
- `DEPLOYMENT.md` - Detailed deployment

**Email:**
- Technical: support@navigate-india.com
- Security: legal@navigate-india.com

---

**Platform Status: Production-Ready**  
**Deployment Method: Docker Compose**  
**Build Optimization: Maximum**  
**Security: Hardened**
