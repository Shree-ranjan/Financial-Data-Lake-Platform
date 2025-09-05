-- Initialize PostgreSQL database for the financial data lake platform

-- Create database if not exists
SELECT 'CREATE DATABASE financial_data_lake'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'financial_data_lake');

-- Create database for Airflow
SELECT 'CREATE DATABASE airflow'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'airflow');

-- Connect to financial_data_lake database
\c financial_data_lake;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS raw_data;
CREATE SCHEMA IF NOT EXISTS curated_data;
CREATE SCHEMA IF NOT EXISTS analytics_data;
CREATE SCHEMA IF NOT EXISTS metadata;

-- Create metadata tables
CREATE TABLE IF NOT EXISTS metadata.data_catalog (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    file_path VARCHAR(500) NOT NULL,
    zone VARCHAR(50) NOT NULL,
    data_type VARCHAR(100),
    symbol VARCHAR(20),
    provider VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    file_size_bytes BIGINT,
    record_count INTEGER,
    data_hash VARCHAR(64),
    metadata JSONB
);

CREATE TABLE IF NOT EXISTS metadata.ingestion_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    correlation_id VARCHAR(50),
    source_type VARCHAR(50),
    source_name VARCHAR(100),
    status VARCHAR(20),
    records_processed INTEGER,
    error_message TEXT,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    metadata JSONB
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_data_catalog_zone ON metadata.data_catalog(zone);
CREATE INDEX IF NOT EXISTS idx_data_catalog_symbol ON metadata.data_catalog(symbol);
CREATE INDEX IF NOT EXISTS idx_data_catalog_data_type ON metadata.data_catalog(data_type);
CREATE INDEX IF NOT EXISTS idx_data_catalog_created_at ON metadata.data_catalog(created_at);

CREATE INDEX IF NOT EXISTS idx_ingestion_logs_correlation_id ON metadata.ingestion_logs(correlation_id);
CREATE INDEX IF NOT EXISTS idx_ingestion_logs_status ON metadata.ingestion_logs(status);
CREATE INDEX IF NOT EXISTS idx_ingestion_logs_started_at ON metadata.ingestion_logs(started_at);

-- Create users and permissions
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_user WHERE username = 'data_lake_user') THEN
        CREATE USER data_lake_user WITH PASSWORD 'data_lake_pass';
    END IF;
END
$$;

GRANT USAGE ON SCHEMA metadata TO data_lake_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA metadata TO data_lake_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA metadata TO data_lake_user;