-- ============================================================
--  JobBridge Database Schema
--  Engine: MySQL 8.0+
-- ============================================================

CREATE DATABASE IF NOT EXISTS jobbridge CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE jobbridge;

-- ─────────────────────────────────────────
--  1. USERS  (authentication layer)
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    role            ENUM('employer', 'employee', 'admin') NOT NULL,
    is_active       BOOLEAN DEFAULT TRUE,
    email_verified  BOOLEAN DEFAULT FALSE,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_email (email),
    INDEX idx_role  (role)
);

-- ─────────────────────────────────────────
--  2. EMPLOYER PROFILES
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS employer_profiles (
    id                  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id             INT UNSIGNED NOT NULL UNIQUE,
    company_name        VARCHAR(255) NOT NULL,
    industry            VARCHAR(100),
    company_size        ENUM('1-10','11-50','51-200','201-500','500+'),
    description         TEXT,
    website             VARCHAR(255),
    location            VARCHAR(255),
    logo_url            VARCHAR(500),
    verification_status ENUM('pending','verified','rejected','unverified') DEFAULT 'unverified',
    verified_at         DATETIME,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_industry          (industry),
    INDEX idx_verification_status (verification_status)
);

-- ─────────────────────────────────────────
--  3. EMPLOYEE PROFILES
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS employee_profiles (
    id                  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id             INT UNSIGNED NOT NULL UNIQUE,
    full_name           VARCHAR(255) NOT NULL,
    title               VARCHAR(150),
    bio                 TEXT,
    location            VARCHAR(255),
    phone               VARCHAR(30),
    linkedin_url        VARCHAR(500),
    portfolio_url       VARCHAR(500),
    avatar_url          VARCHAR(500),
    resume_url          VARCHAR(500),
    years_experience    TINYINT UNSIGNED DEFAULT 0,
    availability        ENUM('immediately','within_1_month','not_looking') DEFAULT 'immediately',
    verification_status ENUM('pending','verified','rejected','unverified') DEFAULT 'unverified',
    verified_at         DATETIME,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_availability       (availability),
    INDEX idx_verification_status (verification_status)
);

-- ─────────────────────────────────────────
--  4. SKILLS  (normalised tag table)
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS skills (
    id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name  VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS employee_skills (
    employee_id INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    PRIMARY KEY (employee_id, skill_id),
    FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id)    REFERENCES skills(id)            ON DELETE CASCADE
);

-- ─────────────────────────────────────────
--  5. JOBS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS jobs (
    id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    employer_id     INT UNSIGNED NOT NULL,
    title           VARCHAR(255) NOT NULL,
    description     TEXT NOT NULL,
    requirements    TEXT,
    benefits        TEXT,
    location        VARCHAR(255),
    job_type        ENUM('full_time','part_time','contract','internship','remote') DEFAULT 'full_time',
    salary_min      DECIMAL(12,2),
    salary_max      DECIMAL(12,2),
    salary_currency VARCHAR(10) DEFAULT 'USD',
    experience_level ENUM('entry','mid','senior','lead','executive') DEFAULT 'mid',
    status          ENUM('draft','open','closed','filled') DEFAULT 'open',
    deadline        DATE,
    views           INT UNSIGNED DEFAULT 0,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (employer_id) REFERENCES employer_profiles(id) ON DELETE CASCADE,
    INDEX idx_status         (status),
    INDEX idx_job_type       (job_type),
    INDEX idx_experience_level (experience_level),
    FULLTEXT idx_search (title, description, requirements)
);

CREATE TABLE IF NOT EXISTS job_skills (
    job_id   INT UNSIGNED NOT NULL,
    skill_id INT UNSIGNED NOT NULL,
    PRIMARY KEY (job_id, skill_id),
    FOREIGN KEY (job_id)   REFERENCES jobs(id)   ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────
--  6. APPLICATIONS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS applications (
    id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    job_id          INT UNSIGNED NOT NULL,
    employee_id     INT UNSIGNED NOT NULL,
    cover_letter    TEXT,
    resume_snapshot VARCHAR(500),           -- URL snapshot of resume at time of apply
    status          ENUM('submitted','under_review','shortlisted','interview','offered','hired','rejected','withdrawn') DEFAULT 'submitted',
    employer_notes  TEXT,
    applied_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_application (job_id, employee_id),  -- one application per job
    FOREIGN KEY (job_id)      REFERENCES jobs(id)             ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE,
    INDEX idx_status      (status),
    INDEX idx_applied_at  (applied_at)
);

-- ─────────────────────────────────────────
--  7. VERIFICATION REQUESTS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS verification_requests (
    id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id         INT UNSIGNED NOT NULL,
    document_type   ENUM('national_id','passport','business_reg','tax_cert','degree','work_permit') NOT NULL,
    document_url    VARCHAR(500) NOT NULL,
    status          ENUM('pending','approved','rejected') DEFAULT 'pending',
    admin_notes     TEXT,
    submitted_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at     DATETIME,
    reviewed_by     INT UNSIGNED,
    FOREIGN KEY (user_id)     REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (reviewed_by) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_status       (status),
    INDEX idx_submitted_at (submitted_at)
);

-- ─────────────────────────────────────────
--  8. NOTIFICATIONS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS notifications (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id     INT UNSIGNED NOT NULL,
    type        VARCHAR(60) NOT NULL,        -- e.g. 'application_status', 'new_match'
    title       VARCHAR(255) NOT NULL,
    body        TEXT,
    is_read     BOOLEAN DEFAULT FALSE,
    reference_id INT UNSIGNED,              -- optional FK to relevant record
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_read (user_id, is_read)
);

-- ─────────────────────────────────────────
--  9. REFRESH TOKENS  (JWT rotation)
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS refresh_tokens (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id     INT UNSIGNED NOT NULL,
    token_hash  VARCHAR(255) NOT NULL UNIQUE,
    expires_at  DATETIME NOT NULL,
    revoked     BOOLEAN DEFAULT FALSE,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_token_hash (token_hash),
    INDEX idx_expires_at (expires_at)
);

-- ─────────────────────────────────────────
--  SEED: default admin account
-- ─────────────────────────────────────────
INSERT IGNORE INTO users (email, password_hash, role, is_active, email_verified)
VALUES ('admin@jobbridge.io',
        '$2b$12$placeholder_admin_hash_change_on_deploy',
        'admin', TRUE, TRUE);
