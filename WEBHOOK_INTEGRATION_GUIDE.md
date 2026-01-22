# 🔗 Production-Grade Webhook Integration Guide

## Overview

This guide covers the complete setup of webhook integrations for third-party services (MSG91, Twilio, Firebase, etc.) with production-ready configuration management via Admin Panel.

---

## 🏗️ Architecture

```
Third-Party Service (MSG91/Twilio)
         ↓ HTTPS POST
Public Domain (api.yourdomain.com)
         ↓
Nginx/Load Balancer
         ↓
communications-service:8040
         ↓
PostgreSQL (webhook_configs table)
Redis (event streaming)
```

---

## 📋 Prerequisites

1. **Public Domain/URL**: A publicly accessible domain (e.g., `api.yourdomain.com`)
2. **SSL Certificate**: HTTPS is required for production webhooks
3. **Admin Access**: Admin-3 or Admin-4 role in the Navigate platform
4. **Service Credentials**: API keys for services (MSG91_AUTHKEY, etc.)

---

## 🚀 Setup Instructions

### Step 1: Configure Environment Variables

Create/update your `.env` file:

```bash
# Required: Your public-facing URL
COMMS_PUBLIC_URL=https://api.yourdomain.com

# Optional: Third-party service credentials
MSG91_AUTHKEY=your_actual_msg91_authkey

# Admin Panel needs to know where communications-service is
REACT_APP_COMMS_SERVICE_BASE_URL=https://api.yourdomain.com
```

**Environment-Specific Examples:**

```bash
# Production (.env.prod)
COMMS_PUBLIC_URL=https://api.bharattaxi.com

# Staging (.env.staging)
COMMS_PUBLIC_URL=https://staging-api.bharattaxi.com

# Development with ngrok (.env.dev)
COMMS_PUBLIC_URL=https://abc123def.ngrok.io
```

---

### Step 2: Run Database Migration

```powershell
# Navigate to communications-service
cd communications-service

# Run migrations
docker-compose exec communications-service alembic upgrade head
```

This creates the `webhook_configs` table.

---

### Step 3: Start the Services

```powershell
# Start communications-service
docker-compose -f docker-compose.unified.yml up -d communications-service

# Verify it's running
curl https://api.yourdomain.com/health
```

Expected response:
```json
{
  "status": "healthy",
  "db": "up",
  "redis": "up"
}
```

---

### Step 4: Configure via Admin Panel

1. **Login to Admin Panel**
   - Navigate to: `http://localhost:3000/admin/login` (or your admin panel URL)
   - Login with Admin-3/Admin-4 credentials

2. **Access Webhook Manager**
   - Go to: `/admin/webhooks`
   - You'll see the Webhook Configuration Manager

3. **Create Webhook Configuration**
   - Click "➕ Add New Webhook"
   - Use Quick Presets (MSG91, Twilio, Firebase) or create custom
   - Fill in:
     - **Service Name**: `msg91` (lowercase, unique)
     - **Webhook Path**: `/webhooks/msg91/otp-status`
     - **Auth Type**: `none` (or `header`/`hmac` for secured webhooks)
     - **Active**: ✅ Checked
     - **Notes**: "MSG91 OTP Delivery Status Webhook"
   - Click "Create"

4. **Copy the Full Webhook URL**
   - The system automatically generates: `https://api.yourdomain.com/webhooks/msg91/otp-status`
   - Click the 📋 Copy button

---

### Step 5: Configure in MSG91 Dashboard

1. Login to [MSG91 Control Panel](https://control.msg91.com/)
2. Navigate to: **Settings** → **Widgets** → **NavigateOTP**
3. Find the **Webhook (deprecated)** section
4. Paste the URL: `https://api.yourdomain.com/webhooks/msg91/otp-status`
5. Method: **POST**
6. Headers: Leave empty (or add `X-MSG91-Signature` if provided)
7. Click **Save**

---

## 🧪 Testing Your Webhook

### Test 1: Health Check

```bash
curl https://api.yourdomain.com/webhooks/msg91/health
```

Expected:
```json
{
  "status": "healthy",
  "webhook": "msg91_otp_status",
  "service": "communications-service"
}
```

### Test 2: Simulate Webhook Call

```bash
curl -X POST https://api.yourdomain.com/webhooks/msg91/otp-status \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "test123",
    "mobile": "+919876543210",
    "status": "delivered",
    "delivery_time": "2026-01-20T18:00:00Z"
  }'
```

Expected:
```json
{
  "ok": true,
  "message": "OTP status received: delivered"
}
```

### Test 3: Check Redis Event Stream

```bash
docker-compose exec titanium-redis redis-cli
> XREAD COUNT 10 STREAMS comms:msg91:otp_events 0
```

You should see your test event stored.

---

## 🔧 Development with ngrok

For local development without a public domain:

1. **Install ngrok**: [https://ngrok.com/download](https://ngrok.com/download)

2. **Start ngrok tunnel**:
   ```bash
   ngrok http 8040
   ```

3. **Copy the HTTPS URL** (e.g., `https://abc123.ngrok.io`)

4. **Update .env**:
   ```bash
   COMMS_PUBLIC_URL=https://abc123.ngrok.io
   ```

5. **Restart communications-service**:
   ```bash
   docker-compose restart communications-service
   ```

6. **Use the ngrok URL in MSG91 webhook config**

---

## 🔐 Production Security Best Practices

### 1. Enable Webhook Signature Verification

For MSG91 with signature verification:

```json
{
  "service_name": "msg91",
  "webhook_path": "/webhooks/msg91/otp-status",
  "auth_type": "hmac",
  "auth_config": {
    "header_name": "X-MSG91-Signature",
    "secret": "your_webhook_secret",
    "algorithm": "sha256"
  }
}
```

### 2. Rate Limiting

Communications-service automatically rate-limits webhook endpoints. Configure in `config.py`:

```python
WEBHOOK_RATE_LIMIT = 100  # requests per minute
```

### 3. IP Whitelisting

Add MSG91 IP ranges to your firewall/nginx:

```nginx
location /webhooks/ {
    allow 13.233.193.0/24;    # MSG91 IP range (example)
    deny all;
    proxy_pass http://communications-service:8040;
}
```

### 4. SSL/TLS Enforcement

Ensure your nginx/load balancer enforces HTTPS:

```nginx
server {
    listen 80;
    server_name api.yourdomain.com;
    return 301 https://$server_name$request_uri;
}
```

---

## 📊 Monitoring & Observability

### View Webhook Events in Admin Panel

The Webhook Manager shows:
- ✅ Active webhooks with full URLs
- 📋 Copy-to-clipboard functionality
- 🔴/🟢 Status indicators
- 📝 Configuration history

### Check Redis for Event History

```bash
# Count of events in last hour
redis-cli XLEN comms:msg91:otp_events

# Read last 100 events
redis-cli XREAD COUNT 100 STREAMS comms:msg91:otp_events 0
```

### Check Postgres for Configurations

```sql
SELECT 
    service_name, 
    webhook_path, 
    is_active, 
    created_at 
FROM webhook_configs 
ORDER BY created_at DESC;
```

---

## 🔄 Multi-Service Configuration

### Example: Adding Twilio

1. **Create in Admin Panel**:
   - Service Name: `twilio`
   - Path: `/webhooks/twilio/status`
   - Auth Type: `basic`
   - Auth Config:
     ```json
     {
       "username": "your_twilio_account_sid",
       "password": "your_twilio_auth_token"
     }
     ```

2. **Configure in Twilio**:
   - Go to Twilio Console → Phone Numbers
   - Set Status Callback URL: `https://api.yourdomain.com/webhooks/twilio/status`
   - Method: POST

### Example: Adding Firebase

1. **Create in Admin Panel**:
   - Service Name: `firebase`
   - Path: `/webhooks/firebase/events`
   - Auth Type: `header`
   - Auth Config:
     ```json
     {
       "header_name": "Authorization",
       "header_value": "Bearer YOUR_FCM_SERVER_KEY"
     }
     ```

---

## 🐛 Troubleshooting

### Issue: Webhook URL shows "https://your-domain.com"

**Solution**: Set `COMMS_PUBLIC_URL` in your `.env` file and restart:

```bash
export COMMS_PUBLIC_URL=https://api.yourdomain.com
docker-compose restart communications-service
```

### Issue: 403 Forbidden when accessing admin endpoints

**Solution**: Ensure your JWT token has `role: admin` or `role: admin_3`:

```bash
# Check your token
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://api.yourdomain.com/admin/webhooks/system-config
```

### Issue: MSG91 webhook not firing

**Checklist**:
1. ✅ Is the URL publicly accessible? Test with `curl` from external network
2. ✅ Is SSL certificate valid? Use [SSL Labs](https://www.ssllabs.com/ssltest/)
3. ✅ Is webhook marked as "Active" in admin panel?
4. ✅ Check MSG91 webhook logs in their dashboard
5. ✅ Check communications-service logs: `docker-compose logs -f communications-service`

### Issue: Redis connection refused

**Solution**: Check Redis is running and accessible:

```bash
docker-compose ps titanium-redis
docker-compose exec titanium-redis redis-cli ping
```

---

## 📚 API Reference

### Admin Endpoints (Require Admin-3/Admin-4)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/webhooks/system-config` | GET | Get system configuration |
| `/admin/webhooks/configs` | GET | List all webhooks |
| `/admin/webhooks/configs` | POST | Create webhook |
| `/admin/webhooks/configs/{service}` | GET | Get specific webhook |
| `/admin/webhooks/configs/{service}` | PATCH | Update webhook |
| `/admin/webhooks/configs/{service}` | DELETE | Delete webhook |

### Public Webhook Endpoints (No Auth)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/webhooks/msg91/otp-status` | POST | MSG91 OTP delivery status |
| `/webhooks/msg91/health` | GET | Health check |
| `/webhooks/twilio/status` | POST | Twilio message status |
| `/webhooks/firebase/events` | POST | Firebase events |

---

## 🚀 Deployment Checklist

- [ ] Set `COMMS_PUBLIC_URL` to production domain
- [ ] Run database migrations (`alembic upgrade head`)
- [ ] Configure SSL certificate on load balancer
- [ ] Set up firewall rules (IP whitelisting if needed)
- [ ] Create webhook configs via admin panel
- [ ] Copy webhook URLs and configure in third-party dashboards
- [ ] Test webhook delivery with real events
- [ ] Monitor Redis event streams
- [ ] Set up alerts for webhook failures
- [ ] Document webhook secrets in password manager

---

## 📞 Support

For issues or questions:
1. Check communications-service logs: `docker-compose logs -f communications-service`
2. Verify configuration in Admin Panel: `/admin/webhooks`
3. Test webhook manually with `curl`
4. Check Redis event stream for delivery confirmation

---

**Last Updated**: 2026-01-20  
**Version**: 1.0.0  
**Maintainer**: Navigate Platform Team
