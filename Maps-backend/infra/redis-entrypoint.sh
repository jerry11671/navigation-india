#!/bin/sh
# Custom Redis entrypoint that sets up ACLs after Redis starts

set -e

# Function to setup ACLs
setup_acls() {
    echo "Setting up ACL users..."
    
    # Wait a bit more to ensure Redis is fully ready
    sleep 2
    
    # Create ACL users with their passwords and permissions
    # Matchmaker user - can read/write ride data, bids, GEO sets, and read multipliers
    redis-cli ACL SETUSER matchmaker on >matchmaker_psk_2024!secure ~ride:* ~bid:* ~geo:* ~global_multiplier ~location_multiplier:* +@read +@write +@keyspace +@geo +ping +info +select || true
    
    # Archivist user - can only READ and DELETE from archive_queue
    redis-cli ACL SETUSER archivist on >archivist_psk_2024!secure ~archive_queue:* +@read +del +ping +info +select || true
    
    # Treasurer user - can read/write financial data, payment queues, DLQ, and penalty processing
    redis-cli ACL SETUSER treasurer on >treasurer_psk_2024!secure ~payment_queue ~void_payment_queue ~penalty_queue ~DLQ_Refunds ~Financial_Retry_Queue ~order:* ~failed_invoice:* ~payment:* ~transaction:* ~idempotency:* +@read +@write +@keyspace +ping +info +select || true
    
    # Gateway user - needs access for rate limiting, global_multiplier, and pub/sub for Supervisor
    redis-cli ACL SETUSER gateway on >gateway_psk_2024!secure ~rate_limit:* ~global_multiplier ~critical_low_supply_events ~void_payment_queue ~rider_notifications ~cancellation_queue ~penalty_queue ~supervisor_alerts ~user_cancellation_flags ~idempotency:* +@read +@write +@pubsub +ping +info +select || true
    
    # Strategist user - needs access to global_multiplier, location_multiplier, and critical_low_supply_events
    redis-cli ACL SETUSER strategist on >gateway_psk_2024!secure ~global_multiplier ~location_multiplier:* ~critical_low_supply_events +@read +@write +ping +info +select || true
    
    # Disable default user
    redis-cli ACL SETUSER default off || true
    
    # Verify users were created
    echo "Verifying ACL users..."
    redis-cli ACL LIST || true
    
    echo "ACL users configured successfully."
}

# Start Redis in the background
redis-server /etc/redis/redis.conf &
REDIS_PID=$!

# Wait for Redis to be ready
echo "Waiting for Redis to be ready..."
for i in $(seq 1 30); do
    if redis-cli ping > /dev/null 2>&1; then
        echo "Redis is ready."
        break
    fi
    if [ $i -eq 30 ]; then
        echo "Redis failed to start within 30 seconds"
        exit 1
    fi
    sleep 1
done

# Setup ACLs
setup_acls

# Wait for Redis process (keeps container running)
wait $REDIS_PID

