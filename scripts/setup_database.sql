-- LK Site Factory - Database Schema
-- Run this in your Supabase SQL Editor

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis";

-- ============================================================
-- Table: batches
-- ============================================================
CREATE TABLE IF NOT EXISTS batches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    target_count INTEGER NOT NULL DEFAULT 0,
    completed_count INTEGER NOT NULL DEFAULT 0,
    failed_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- Table: businesses
-- ============================================================
CREATE TABLE IF NOT EXISTS businesses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Raw scraper output
    google_maps_data JSONB,

    -- Extracted fields
    business_name TEXT,
    address TEXT,
    city TEXT,
    state TEXT,
    phone TEXT,
    website TEXT,
    category TEXT,
    google_rating NUMERIC(2, 1),
    review_count INTEGER DEFAULT 0,

    -- Geolocation
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    coordinates GEOGRAPHY(POINT, 4326),

    -- Enrichment pipeline
    enrichment_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (enrichment_status IN ('pending', 'processing', 'completed', 'failed')),
    enrichment_started_at TIMESTAMPTZ,
    enrichment_completed_at TIMESTAMPTZ,
    enriched_data JSONB,

    -- Computed flags (updated by enrichment service)
    has_cnpj BOOLEAN DEFAULT FALSE,
    has_existing_website BOOLEAN DEFAULT FALSE,
    existing_website_quality_score INTEGER DEFAULT 0,

    -- Batch reference
    batch_id UUID REFERENCES batches(id),

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- Table: enrichment_logs
-- ============================================================
CREATE TABLE IF NOT EXISTS enrichment_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    business_id UUID REFERENCES businesses(id) ON DELETE CASCADE,
    step TEXT NOT NULL,
    status TEXT NOT NULL,
    details JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- Indexes
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_businesses_enrichment_status
    ON businesses(enrichment_status);

CREATE INDEX IF NOT EXISTS idx_businesses_batch_id
    ON businesses(batch_id);

CREATE INDEX IF NOT EXISTS idx_businesses_category
    ON businesses(category);

CREATE INDEX IF NOT EXISTS idx_businesses_city
    ON businesses(city);

CREATE INDEX IF NOT EXISTS idx_businesses_coordinates
    ON businesses USING GIST(coordinates);

CREATE INDEX IF NOT EXISTS idx_enrichment_logs_business_id
    ON enrichment_logs(business_id);

-- ============================================================
-- Auto-update updated_at trigger
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trigger_businesses_updated_at
    BEFORE UPDATE ON businesses
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE OR REPLACE TRIGGER trigger_batches_updated_at
    BEFORE UPDATE ON batches
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================
-- Row Level Security (optional, adjust as needed)
-- ============================================================
ALTER TABLE businesses ENABLE ROW LEVEL SECURITY;
ALTER TABLE batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE enrichment_logs ENABLE ROW LEVEL SECURITY;

-- Allow full access via service_role key
CREATE POLICY "Service role full access on businesses"
    ON businesses FOR ALL
    USING (true)
    WITH CHECK (true);

CREATE POLICY "Service role full access on batches"
    ON batches FOR ALL
    USING (true)
    WITH CHECK (true);

CREATE POLICY "Service role full access on enrichment_logs"
    ON enrichment_logs FOR ALL
    USING (true)
    WITH CHECK (true);
