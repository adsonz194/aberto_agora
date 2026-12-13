-- Database initialization script for Aberto Agora
-- Run as postgres superuser

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";
CREATE EXTENSION IF NOT EXISTS "btree_gist";

-- Create database (if not exists)
-- SELECT 'CREATE DATABASE aberto_agora' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'aberto_agora')\gexec

-- Create user (if not exists)
-- DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_user WHERE usename = 'appuser') THEN CREATE USER appuser WITH PASSWORD 'secure_password'; END IF; END $$;

-- Grant privileges
-- GRANT ALL PRIVILEGES ON DATABASE aberto_agora TO appuser;

-- Set timezone
ALTER DATABASE aberto_agora SET timezone TO 'America/Bahia';

-- Performance settings
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET effective_io_concurrency = 200;
ALTER SYSTEM SET work_mem = '4MB';
ALTER SYSTEM SET min_wal_size = '1GB';
ALTER SYSTEM SET max_wal_size = '4GB';

-- Reload configuration
SELECT pg_reload_conf();