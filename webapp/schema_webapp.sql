-- =====================================================================
-- SCHEMA WEB APP : User Tables & Recommendation Tracking
-- Companion DDL for the job_intelligent_dw Data Warehouse
-- These tables integrate with the existing Star Schema for Power BI
-- =====================================================================

-- 1. APPLICATION USERS
-- Stores authenticated users with their profile information
CREATE TABLE IF NOT EXISTS app_users (
    user_id SERIAL PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone_number VARCHAR(30),
    password_hash VARCHAR(255) NOT NULL,
    degree_level VARCHAR(30) CHECK (degree_level IN (
        'Bac', 'Bac+2', 'Bac+3', 'Bac+5', 'Doctorat', 'Autre'
    )),
    field_of_study VARCHAR(150),
    years_of_experience INT DEFAULT 0,
    preferred_city VARCHAR(100),
    bio TEXT,
    profile_completed BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP
);

-- Index for fast email lookups during authentication
CREATE INDEX IF NOT EXISTS idx_app_users_email ON app_users (email);

-- 2. USER SKILLS (Bridge to dim_skill)
-- Links user profiles directly to the master skills list in the DW
-- This enables Power BI to join user competencies against job requirements
CREATE TABLE IF NOT EXISTS user_skills (
    user_id INT NOT NULL REFERENCES app_users (user_id) ON DELETE CASCADE,
    skill_id INT NOT NULL REFERENCES dim_skill (skill_id) ON DELETE CASCADE,
    proficiency_level VARCHAR(30) DEFAULT 'intermediate'
        CHECK (proficiency_level IN ('beginner', 'intermediate', 'advanced', 'expert')),
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, skill_id)
);

-- Index for recommendation engine joins
CREATE INDEX IF NOT EXISTS idx_user_skills_skill ON user_skills (skill_id);
CREATE INDEX IF NOT EXISTS idx_user_skills_user ON user_skills (user_id);

-- 3. USER RECOMMENDATIONS (Fact Table for Tracking)
-- Historical log of every recommendation served — vital for Power BI analytics
-- Links users to job postings with a calculated match score
CREATE TABLE IF NOT EXISTS user_recommendations (
    recommendation_id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES app_users (user_id) ON DELETE CASCADE,
    posting_id INT NOT NULL REFERENCES fact_job_postings (posting_id) ON DELETE CASCADE,
    match_score DECIMAL(5, 2) NOT NULL CHECK (match_score >= 0 AND match_score <= 100),
    skill_match_count INT DEFAULT 0,
    total_job_skills INT DEFAULT 0,
    degree_match BOOLEAN DEFAULT FALSE,
    location_match BOOLEAN DEFAULT FALSE,
    is_saved_by_user BOOLEAN DEFAULT FALSE,
    is_applied BOOLEAN DEFAULT FALSE,
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    saved_at TIMESTAMP,
    applied_at TIMESTAMP
);

-- Indexes for Power BI analytical queries
CREATE INDEX IF NOT EXISTS idx_recommendations_user ON user_recommendations (user_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_posting ON user_recommendations (posting_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_score ON user_recommendations (match_score DESC);
CREATE INDEX IF NOT EXISTS idx_recommendations_date ON user_recommendations (calculated_at);

-- Prevent duplicate recommendations for the same user+posting pair per day
CREATE UNIQUE INDEX IF NOT EXISTS idx_recommendations_unique_daily 
    ON user_recommendations (user_id, posting_id, (calculated_at::date));

-- 4. USER SESSIONS (for analytics tracking)
CREATE TABLE IF NOT EXISTS user_sessions (
    session_id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES app_users (user_id) ON DELETE CASCADE,
    login_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    logout_at TIMESTAMP,
    ip_address VARCHAR(45),
    user_agent TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_date ON user_sessions (login_at);

-- =====================================================================
-- VIEWS FOR POWER BI (Pre-computed joins for dashboarding)
-- =====================================================================

-- View: User skill distribution analysis
CREATE OR REPLACE VIEW vw_user_skill_analysis AS
SELECT 
    au.user_id,
    au.full_name,
    au.degree_level,
    au.preferred_city,
    ds.skill_name,
    ds.skill_category,
    us.proficiency_level,
    au.created_at AS user_registered_at
FROM app_users au
JOIN user_skills us ON au.user_id = us.user_id
JOIN dim_skill ds ON us.skill_id = ds.skill_id
WHERE au.is_active = TRUE;

-- View: Recommendation performance metrics
CREATE OR REPLACE VIEW vw_recommendation_metrics AS
SELECT 
    ur.recommendation_id,
    au.full_name,
    au.degree_level,
    dj.job_title,
    dc.company_name,
    dl.city_name,
    dso.source_name,
    ur.match_score,
    ur.skill_match_count,
    ur.total_job_skills,
    ur.degree_match,
    ur.location_match,
    ur.is_saved_by_user,
    ur.is_applied,
    ur.calculated_at,
    fp.job_link
FROM user_recommendations ur
JOIN app_users au ON ur.user_id = au.user_id
JOIN fact_job_postings fp ON ur.posting_id = fp.posting_id
JOIN dim_jobs dj ON fp.job_id = dj.job_id
JOIN dim_company dc ON fp.company_id = dc.company_id
JOIN dim_location dl ON fp.location_id = dl.location_id
JOIN dim_source dso ON fp.source_id = dso.source_id;

-- View: Skills demand vs supply gap
CREATE OR REPLACE VIEW vw_skill_gap_analysis AS
SELECT 
    ds.skill_id,
    ds.skill_name,
    COUNT(DISTINCT bfs.posting_id) AS jobs_requiring_skill,
    COUNT(DISTINCT us.user_id) AS users_with_skill,
    CASE 
        WHEN COUNT(DISTINCT us.user_id) = 0 THEN 'High Demand - No Supply'
        WHEN COUNT(DISTINCT bfs.posting_id)::float / NULLIF(COUNT(DISTINCT us.user_id), 0) > 3 THEN 'High Demand'
        WHEN COUNT(DISTINCT bfs.posting_id)::float / NULLIF(COUNT(DISTINCT us.user_id), 0) > 1 THEN 'Moderate Demand'
        ELSE 'Balanced'
    END AS demand_status
FROM dim_skill ds
LEFT JOIN bridge_fact_skill bfs ON ds.skill_id = bfs.skill_id
LEFT JOIN user_skills us ON ds.skill_id = us.skill_id
GROUP BY ds.skill_id, ds.skill_name;
