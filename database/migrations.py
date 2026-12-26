"""Safe, idempotent SQLite migrations for CareerScope platform tables.

Never modifies or drops existing job-market tables (`companies`, `locations`,
`skills`, `jobs`, `job_skills`) or the `job_records` view.
"""
from contextlib import closing
from pathlib import Path
import sqlite3
from config import DB

# Tables blocked from user-editable read-only SQL Analytics.
PRIVATE_PLATFORM_TABLES = (
    'users',
    'user_sessions',
    'user_profiles',
    'resumes',
    'saved_jobs',
    'analysis_history',
    'user_activity_logs',
    'audit_logs',
    'app_error_logs',
    'dataset_import_history',
    'staged_job_imports',
)

PLATFORM_SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    must_change_password INTEGER NOT NULL DEFAULT 0 CHECK (must_change_password IN (0, 1)),
    created_at TEXT NOT NULL,
    last_login_at TEXT,
    login_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_sessions (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    last_seen_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
    full_name TEXT NOT NULL DEFAULT '',
    education TEXT NOT NULL DEFAULT 'Bachelor',
    degree TEXT NOT NULL DEFAULT '',
    graduation_year INTEGER NOT NULL DEFAULT 2025,
    experience_level TEXT NOT NULL DEFAULT 'Entry',
    experience_years REAL NOT NULL DEFAULT 1.0 CHECK (experience_years >= 0),
    expected_salary INTEGER NOT NULL DEFAULT 600000 CHECK (expected_salary >= 0),
    skills_json TEXT NOT NULL DEFAULT '[]',
    preferred_roles_json TEXT NOT NULL DEFAULT '[]',
    preferred_locations_json TEXT NOT NULL DEFAULT '[]',
    preferred_modes_json TEXT NOT NULL DEFAULT '[]',
    employment_type TEXT NOT NULL DEFAULT 'Full-time',
    completion_pct REAL NOT NULL DEFAULT 0.0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS resumes (
    resume_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    education_text TEXT NOT NULL DEFAULT '',
    experience_text TEXT NOT NULL DEFAULT '',
    projects_text TEXT NOT NULL DEFAULT '',
    certifications_text TEXT NOT NULL DEFAULT '',
    skills_json TEXT NOT NULL DEFAULT '[]',
    uploaded_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS saved_jobs (
    saved_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    job_key TEXT NOT NULL,
    job_id TEXT,
    job_title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    salary_display TEXT NOT NULL DEFAULT 'Not available',
    source_label TEXT NOT NULL DEFAULT 'Unverified',
    application_url TEXT,
    posting_date TEXT,
    notes TEXT NOT NULL DEFAULT '',
    saved_at TEXT NOT NULL,
    UNIQUE(user_id, job_key)
);

CREATE TABLE IF NOT EXISTS analysis_history (
    analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    analysis_type TEXT NOT NULL CHECK (analysis_type IN ('job_match', 'skill_gap', 'readiness')),
    target_role TEXT NOT NULL DEFAULT '',
    summary_json TEXT NOT NULL DEFAULT '{}',
    score REAL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_activity_logs (
    activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    event_type TEXT NOT NULL,
    feature_name TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_user_id INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    target_type TEXT NOT NULL DEFAULT '',
    target_id TEXT NOT NULL DEFAULT '',
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS app_error_logs (
    error_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    page_name TEXT NOT NULL,
    error_type TEXT NOT NULL,
    error_message TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dataset_import_history (
    import_id INTEGER PRIMARY KEY AUTOINCREMENT,
    uploaded_by INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    total_rows INTEGER NOT NULL,
    valid_rows INTEGER NOT NULL,
    missing_cells INTEGER NOT NULL,
    duplicate_rows INTEGER NOT NULL,
    invalid_rows INTEGER NOT NULL,
    completeness_pct REAL NOT NULL,
    action_taken TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS staged_job_imports (
    stage_id INTEGER PRIMARY KEY AUTOINCREMENT,
    import_id INTEGER NOT NULL REFERENCES dataset_import_history(import_id) ON DELETE CASCADE,
    job_id TEXT NOT NULL,
    company TEXT,
    job_title TEXT,
    description TEXT,
    industry TEXT,
    location TEXT,
    city TEXT,
    state TEXT,
    country TEXT,
    min_salary REAL,
    max_salary REAL,
    currency TEXT,
    experience REAL,
    education TEXT,
    skills TEXT,
    employment_type TEXT,
    work_mode TEXT,
    posting_date TEXT,
    application_url TEXT,
    source TEXT,
    source_label TEXT NOT NULL DEFAULT 'Unverified',
    status TEXT,
    staged_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_token ON user_sessions(token_hash);
CREATE INDEX IF NOT EXISTS idx_resumes_user ON resumes(user_id);
CREATE INDEX IF NOT EXISTS idx_saved_jobs_user ON saved_jobs(user_id);
CREATE INDEX IF NOT EXISTS idx_analysis_history_user ON analysis_history(user_id);
CREATE INDEX IF NOT EXISTS idx_analysis_history_created ON analysis_history(created_at);
CREATE INDEX IF NOT EXISTS idx_activity_user ON user_activity_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_activity_event ON user_activity_logs(event_type);
CREATE INDEX IF NOT EXISTS idx_activity_created ON user_activity_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_errors_created ON app_error_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_staged_import ON staged_job_imports(import_id);
"""


def ensure_platform_schema(path: Path = DB) -> None:
    """Create missing platform tables safely without altering job_records."""
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as con, con:
        con.executescript(PLATFORM_SCHEMA_SQL)
