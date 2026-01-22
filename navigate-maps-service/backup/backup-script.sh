#!/bin/bash
# Automated Backup Script for Navigate Maps
# Runs daily via cron: 0 2 * * * /path/to/backup-script.sh

set -e

BACKUP_DIR="/backups/navigate-maps"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=30

# Create backup directory
mkdir -p $BACKUP_DIR

echo "[$(date)] Starting backup..."

# 1. Backup PostgreSQL
echo "Backing up PostgreSQL..."
docker exec navigate-postgres pg_dump -U user navigate > $BACKUP_DIR/postgres_$DATE.sql
gzip $BACKUP_DIR/postgres_$DATE.sql

# 2. Backup Redis (RDB snapshot)
echo "Backing up Redis..."
docker exec navigate-redis redis-cli BGSAVE
sleep 5
docker cp navigate-redis:/data/dump.rdb $BACKUP_DIR/redis_$DATE.rdb
gzip $BACKUP_DIR/redis_$DATE.rdb

# 3. Backup Revenue Data (Critical)
echo "Backing up revenue data..."
docker exec navigate-postgres pg_dump -U user -t platform_fees -t daily_revenue_summary navigate > $BACKUP_DIR/revenue_$DATE.sql
gzip $BACKUP_DIR/revenue_$DATE.sql

# 4. Backup Configuration Files
echo "Backing up configs..."
tar -czf $BACKUP_DIR/configs_$DATE.tar.gz \
  /path/to/navigate-maps-service/deployment/*.yml \
  /path/to/navigate-maps-service/monitoring/*.yml \
  /path/to/navigate-maps-service/nginx/*.conf

# 5. Backup API Keys
echo "Backing up API keys..."
docker exec navigate-redis redis-cli --scan --pattern "apikey:*" | \
  xargs docker exec -i navigate-redis redis-cli DUMP > $BACKUP_DIR/apikeys_$DATE.dump

# 6. Upload to Cloud Storage (GCS/S3)
echo "Uploading to cloud storage..."
# Google Cloud Storage
gsutil -m cp $BACKUP_DIR/*_$DATE.* gs://navigate-backups/daily/

# AWS S3 (alternative)
# aws s3 sync $BACKUP_DIR s3://navigate-backups/daily/

# 7. Cleanup old backups (keep last 30 days)
echo "Cleaning up old backups..."
find $BACKUP_DIR -name "*.gz" -mtime +$RETENTION_DAYS -delete
find $BACKUP_DIR -name "*.dump" -mtime +$RETENTION_DAYS -delete

# 8. Verify backup integrity
echo "Verifying backup integrity..."
if [ -f "$BACKUP_DIR/postgres_$DATE.sql.gz" ]; then
    SIZE=$(stat -f%z "$BACKUP_DIR/postgres_$DATE.sql.gz" 2>/dev/null || stat -c%s "$BACKUP_DIR/postgres_$DATE.sql.gz")
    if [ $SIZE -gt 1000 ]; then
        echo "✅ Backup successful: ${SIZE} bytes"
        
        # Update Prometheus metric
        echo "last_successful_backup_timestamp $(date +%s)" | curl --data-binary @- http://localhost:9091/metrics/job/backup
    else
        echo "❌ Backup file too small, may be corrupted"
        exit 1
    fi
else
    echo "❌ Backup file not found"
    exit 1
fi

# 9. Send notification
curl -X POST https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage \
  -d chat_id=$TELEGRAM_CHAT_ID \
  -d text="✅ Navigate Maps backup completed successfully at $(date)"

echo "[$(date)] Backup complete!"
