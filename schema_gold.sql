-- ==========================================
-- SCHEMA GOLD : DATA WAREHOUSE (PostgreSQL)
-- ==========================================

-- 4.6 DIMENSION : dim_skill
CREATE TABLE IF NOT EXISTS dim_skill (
    skill_id SERIAL PRIMARY KEY,
    skill_name VARCHAR(100) UNIQUE NOT NULL,
    skill_category VARCHAR(50),
    skill_level VARCHAR(50)
);

-- 4.5 DIMENSION : dim_date
CREATE TABLE IF NOT EXISTS dim_date (
    date_id INT PRIMARY KEY,
    full_date DATE UNIQUE NOT NULL,
    year INT,
    month INT,
    day INT,
    quarter INT,
    week INT,
    day_of_week INT,
    day_of_week_name VARCHAR(10),
    is_weekend BOOLEAN
);

-- 4.4 DIMENSION : dim_source
CREATE TABLE IF NOT EXISTS dim_source (
    source_id SERIAL PRIMARY KEY,
    source_name VARCHAR(100) UNIQUE NOT NULL,
    source_url VARCHAR(255),
    source_type VARCHAR(50),
    country_code VARCHAR(10)
);

-- 4.3 DIMENSION : dim_location
CREATE TABLE IF NOT EXISTS dim_location (
    location_id SERIAL PRIMARY KEY,
    city_name VARCHAR(100) UNIQUE NOT NULL,
    city_code VARCHAR(10),
    region VARCHAR(100),
    country VARCHAR(100),
    latitude DECIMAL(10,8),
    longitude DECIMAL(11,8)
);

-- 4.2 DIMENSION : dim_company
CREATE TABLE IF NOT EXISTS dim_company (
    company_id SERIAL PRIMARY KEY,
    company_name VARCHAR(255) UNIQUE NOT NULL,
    company_domain VARCHAR(100),
    company_size VARCHAR(50),
    industry VARCHAR(100),
    headquarters_city VARCHAR(100),
    website VARCHAR(255),
    valid_from_date DATE,
    valid_to_date DATE,
    is_current BOOLEAN
);

-- 4.1 DIMENSION : dim_jobs
CREATE TABLE IF NOT EXISTS dim_jobs (
    job_id SERIAL PRIMARY KEY,
    job_hash VARCHAR(255) UNIQUE NOT NULL,
    job_title VARCHAR(255),
    job_description TEXT,
    job_category VARCHAR(100),
    job_level VARCHAR(50),
    employment_type VARCHAR(50),
    remote_work BOOLEAN,
    valid_from_date DATE,
    valid_to_date DATE,
    is_current BOOLEAN
);

-- 5.1 TABLE DE FAITS : fact_job_postings
CREATE TABLE IF NOT EXISTS fact_job_postings (
    posting_id SERIAL PRIMARY KEY,
    dedup_key VARCHAR(255) UNIQUE NOT NULL,
    job_id INT REFERENCES dim_jobs (job_id),
    company_id INT REFERENCES dim_company (company_id),
    location_id INT REFERENCES dim_location (location_id),
    source_id INT REFERENCES dim_source (source_id),
    date_posted_id INT REFERENCES dim_date (date_id),
    date_scraped_id INT REFERENCES dim_date (date_id),
    job_link VARCHAR(500),
    salary_min DECIMAL(10,2),
    salary_max DECIMAL(10,2),
    salary_currency VARCHAR(3),
    view_count INT,
    application_count INT,
    is_active BOOLEAN,
    days_posted INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- TABLE DE LIAISON (Bridge) pour les compétences
CREATE TABLE IF NOT EXISTS bridge_fact_skill (
    posting_id INT REFERENCES fact_job_postings (posting_id),
    skill_id INT REFERENCES dim_skill (skill_id),
    PRIMARY KEY (posting_id, skill_id)
);