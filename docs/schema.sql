-- FounderReach AI — Reference PostgreSQL Schema (11 Normalized Tables)
-- Matches the SQLAlchemy + Alembic models implemented in Phase 2+.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Enum types
DO $$ BEGIN
    CREATE TYPE email_verification_status_enum AS ENUM (
        'publicly_listed',
        'independently_verified',
        'unverified_candidate',
        'unavailable'
    );
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE outreach_status_enum AS ENUM (
        'Draft',
        'Approved',
        'Test Sent',
        'Replied',
        'Follow-up',
        'Closed'
    );
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- 1. users
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. user_profiles
CREATE TABLE IF NOT EXISTS user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    headline VARCHAR(255),
    summary TEXT,
    education JSONB NOT NULL DEFAULT '[]'::jsonb,
    experience JSONB NOT NULL DEFAULT '[]'::jsonb,
    interests JSONB NOT NULL DEFAULT '[]'::jsonb,
    preferred_roles JSONB NOT NULL DEFAULT '[]'::jsonb,
    preferred_industries JSONB NOT NULL DEFAULT '[]'::jsonb,
    preferred_locations JSONB NOT NULL DEFAULT '[]'::jsonb,
    matching_weights JSONB NOT NULL DEFAULT '{"skills": 35, "role": 25, "industry": 15, "location": 10, "company": 10, "interests": 5}'::jsonb,
    is_approved BOOLEAN NOT NULL DEFAULT FALSE,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. profile_skills
CREATE TABLE IF NOT EXISTS profile_skills (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id UUID NOT NULL REFERENCES user_profiles(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    normalized_name VARCHAR(100) NOT NULL,
    proficiency VARCHAR(50),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_profile_skill UNIQUE (profile_id, normalized_name)
);
CREATE INDEX IF NOT EXISTS ix_profile_skills_profile_id ON profile_skills(profile_id);

-- 4. profile_projects
CREATE TABLE IF NOT EXISTS profile_projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id UUID NOT NULL REFERENCES user_profiles(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    tech_stack JSONB NOT NULL DEFAULT '[]'::jsonb,
    url VARCHAR(500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_profile_projects_profile_id ON profile_projects(profile_id);

-- 5. startups
CREATE TABLE IF NOT EXISTS startups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) NOT NULL,
    normalized_name VARCHAR(200) NOT NULL UNIQUE,
    website VARCHAR(500) NOT NULL,
    website_domain VARCHAR(255) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    industry VARCHAR(120) NOT NULL,
    location VARCHAR(120) NOT NULL,
    product_info TEXT NOT NULL DEFAULT '',
    stage VARCHAR(80),
    tech_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    target_roles JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_url VARCHAR(500) NOT NULL,
    verified_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_startups_industry ON startups(industry);
CREATE INDEX IF NOT EXISTS ix_startups_location ON startups(location);
CREATE INDEX IF NOT EXISTS ix_startups_stage ON startups(stage);

-- 6. founders
CREATE TABLE IF NOT EXISTS founders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    startup_id UUID NOT NULL REFERENCES startups(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    normalized_name VARCHAR(200) NOT NULL,
    designation VARCHAR(150) NOT NULL,
    bio TEXT NOT NULL DEFAULT '',
    public_profile_url VARCHAR(500),
    public_email VARCHAR(255),
    email_source VARCHAR(500),
    email_verification_status email_verification_status_enum NOT NULL DEFAULT 'unavailable',
    last_verified_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_founder_per_startup UNIQUE (startup_id, normalized_name)
);
CREATE INDEX IF NOT EXISTS ix_founders_startup_id ON founders(startup_id);
CREATE INDEX IF NOT EXISTS ix_founders_email_status ON founders(email_verification_status);

-- 7. founder_sources
CREATE TABLE IF NOT EXISTS founder_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    founder_id UUID NOT NULL REFERENCES founders(id) ON DELETE CASCADE,
    source_type VARCHAR(80) NOT NULL,
    source_url VARCHAR(500) NOT NULL,
    evidence_note TEXT NOT NULL DEFAULT '',
    verified_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_founder_source_url UNIQUE (founder_id, source_url)
);
CREATE INDEX IF NOT EXISTS ix_founder_sources_founder_id ON founder_sources(founder_id);

-- 8. matches
CREATE TABLE IF NOT EXISTS matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    startup_id UUID NOT NULL REFERENCES startups(id) ON DELETE CASCADE,
    founder_id UUID NOT NULL REFERENCES founders(id) ON DELETE CASCADE,
    overall_score NUMERIC(5, 2) NOT NULL CHECK (overall_score >= 0 AND overall_score <= 100),
    component_scores JSONB NOT NULL DEFAULT '{}'::jsonb,
    matching_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    matching_projects JSONB NOT NULL DEFAULT '[]'::jsonb,
    missing_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    matching_role VARCHAR(150),
    explanation TEXT NOT NULL,
    is_saved BOOLEAN NOT NULL DEFAULT FALSE,
    saved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_match_user_founder UNIQUE (user_id, founder_id)
);
CREATE INDEX IF NOT EXISTS ix_matches_user_score ON matches(user_id, overall_score DESC);
CREATE INDEX IF NOT EXISTS ix_matches_user_saved ON matches(user_id, is_saved);

-- 9. email_drafts
CREATE TABLE IF NOT EXISTS email_drafts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    founder_id UUID NOT NULL REFERENCES founders(id) ON DELETE CASCADE,
    match_id UUID REFERENCES matches(id) ON DELETE SET NULL,
    subject VARCHAR(300) NOT NULL,
    body TEXT NOT NULL,
    personalization_explanation TEXT NOT NULL DEFAULT '',
    generation_mode VARCHAR(50) NOT NULL DEFAULT 'template_fallback',
    status VARCHAR(30) NOT NULL DEFAULT 'draft',
    test_sent_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_email_drafts_user_founder ON email_drafts(user_id, founder_id);
CREATE INDEX IF NOT EXISTS ix_email_drafts_status ON email_drafts(user_id, status);

-- 10. outreach
CREATE TABLE IF NOT EXISTS outreach (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    founder_id UUID NOT NULL REFERENCES founders(id) ON DELETE CASCADE,
    latest_draft_id UUID REFERENCES email_drafts(id) ON DELETE SET NULL,
    status outreach_status_enum NOT NULL DEFAULT 'Draft',
    notes TEXT NOT NULL DEFAULT '',
    follow_up_date DATE,
    last_action_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_outreach_user_founder UNIQUE (user_id, founder_id)
);
CREATE INDEX IF NOT EXISTS ix_outreach_user_status ON outreach(user_id, status);
CREATE INDEX IF NOT EXISTS ix_outreach_follow_up ON outreach(user_id, follow_up_date);

-- 11. activities
CREATE TABLE IF NOT EXISTS activities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    outreach_id UUID NOT NULL REFERENCES outreach(id) ON DELETE CASCADE,
    founder_id UUID NOT NULL REFERENCES founders(id) ON DELETE CASCADE,
    action_type VARCHAR(80) NOT NULL,
    summary TEXT NOT NULL,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_activities_outreach_created ON activities(outreach_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_activities_user_created ON activities(user_id, created_at DESC);
