#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" <<-EOSQL
    CREATE DATABASE navigate_fleet;
    CREATE DATABASE navigate_compliance;
    CREATE DATABASE navigate_support;
    CREATE DATABASE navigate_bids;
    
    GRANT ALL PRIVILEGES ON DATABASE navigate_fleet TO postgres;
    GRANT ALL PRIVILEGES ON DATABASE navigate_compliance TO postgres;
    GRANT ALL PRIVILEGES ON DATABASE navigate_support TO postgres;
    GRANT ALL PRIVILEGES ON DATABASE navigate_bids TO postgres;
EOSQL

echo "Databases created successfully"
