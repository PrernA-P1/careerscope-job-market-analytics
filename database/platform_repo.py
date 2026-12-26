"""Parameterized SQLite repository for CareerScope platform tables.

All personal-data operations enforce user_id scoping. Safe public queries
never select or return password hashes.
"""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from typing import Any
from config import DB, ROOT
from database.migrations import ensure_platform_schema
from auth.security import utc_now_iso

USER_UPLOADS_DIR = ROOT / 'user_uploads'
SAFE_USER_COLS = 'user_id, username, role, is_active, must_change_password, created_at, last_login_at, login_count, updated_at'


def _connect(path: Path = DB) -> sqlite3.Connection:
    db_path = Path(path)
    ensure_platform_schema(db_path)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys = ON')
    return con


def _dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _loads(value: str | None, fallback: Any) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return fallback


def compute_profile_completion(profile: dict[str, Any]) -> float:
    checks = [
        bool(str(profile.get('name', '')).strip()),
        bool(str(profile.get('education', '')).strip()),
        bool(str(profile.get('degree', '')).strip()),
        bool(profile.get('graduation_year')),
        bool(str(profile.get('level', '')).strip()),
        profile.get('experience') is not None,
        bool(profile.get('skills')),
        bool(profile.get('roles')),
        bool(profile.get('locations')),
        bool(profile.get('modes')),
        bool(profile.get('salary', 0) > 0),
        bool(str(profile.get('employment', '')).strip()),
    ]
    return round(100.0 * sum(checks) / len(checks), 1)


def default_user_profile() -> dict[str, Any]:
    return {
        'name': '',
        'education': 'Bachelor',
        'degree': '',
        'graduation_year': 2025,
        'level': 'Entry',
        'experience': 1.0,
        'skills': ['Python', 'SQL', 'Excel'],
        'roles': ['Data Analyst'],
        'locations': ['Bengaluru'],
        'modes': ['Hybrid'],
        'salary': 600000,
        'employment': 'Full-time',
    }


# ---------------------------------------------------------------------------
# Users & sessions
# ---------------------------------------------------------------------------

def create_user(username: str, password_hash: str, role: str = 'user',
                must_change_password: int = 0, path: Path = DB) -> dict[str, Any]:
    now = utc_now_iso()
    prof = default_user_profile()
    with closing(_connect(path)) as con, con:
        cur = con.execute(
            """INSERT INTO users (username, password_hash, role, is_active, must_change_password, created_at, login_count, updated_at)
               VALUES (?, ?, ?, 1, ?, ?, 0, ?)""",
            (username, password_hash, role, int(bool(must_change_password)), now, now),
        )
        user_id = cur.lastrowid
        con.execute(
            """INSERT INTO user_profiles
               (user_id, full_name, education, degree, graduation_year, experience_level,
                experience_years, expected_salary, skills_json, preferred_roles_json,
                preferred_locations_json, preferred_modes_json, employment_type, completion_pct, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, prof['name'], prof['education'], prof['degree'], prof['graduation_year'],
             prof['level'], prof['experience'], prof['salary'], _dumps(prof['skills']),
             _dumps(prof['roles']), _dumps(prof['locations']), _dumps(prof['modes']),
             prof['employment'], compute_profile_completion(prof), now),
        )
        row = con.execute(f'SELECT {SAFE_USER_COLS} FROM users WHERE user_id = ?', (user_id,)).fetchone()
        return dict(row)


def get_user_for_auth(username: str, path: Path = DB) -> dict[str, Any] | None:
    """Internal helper for auth_service only; includes password_hash."""
    with closing(_connect(path)) as con:
        row = con.execute(
            """SELECT user_id, username, password_hash, role, is_active, must_change_password,
                      created_at, last_login_at, login_count, updated_at
               FROM users WHERE username = ? COLLATE NOCASE""",
            (username,),
        ).fetchone()
        return dict(row) if row else None


def get_user_safe(user_id: int, path: Path = DB) -> dict[str, Any] | None:
    with closing(_connect(path)) as con:
        row = con.execute(f'SELECT {SAFE_USER_COLS} FROM users WHERE user_id = ?', (user_id,)).fetchone()
        return dict(row) if row else None


def list_users_safe(path: Path = DB) -> list[dict[str, Any]]:
    with closing(_connect(path)) as con:
        rows = con.execute(f'SELECT {SAFE_USER_COLS} FROM users ORDER BY created_at DESC, user_id DESC').fetchall()
        return [dict(r) for r in rows]


def record_login_success(user_id: int, token_hash: str, expires_at: str, path: Path = DB) -> None:
    now = utc_now_iso()
    with closing(_connect(path)) as con, con:
        con.execute(
            """UPDATE users
               SET last_login_at = ?, login_count = login_count + 1, updated_at = ?
               WHERE user_id = ?""",
            (now, now, user_id),
        )
        con.execute(
            """INSERT INTO user_sessions (user_id, token_hash, created_at, expires_at, last_seen_at)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, token_hash, now, expires_at, now),
        )


def get_session_with_user(token_hash: str, path: Path = DB) -> dict[str, Any] | None:
    with closing(_connect(path)) as con:
        row = con.execute(
            """SELECT s.session_id, s.expires_at, s.revoked_at,
                      u.user_id, u.username, u.role, u.is_active, u.must_change_password,
                      u.created_at, u.last_login_at, u.login_count, u.updated_at
               FROM user_sessions s
               JOIN users u ON u.user_id = s.user_id
               WHERE s.token_hash = ?""",
            (token_hash,),
        ).fetchone()
        return dict(row) if row else None


def touch_session(session_id: int, path: Path = DB) -> None:
    with closing(_connect(path)) as con, con:
        con.execute('UPDATE user_sessions SET last_seen_at = ? WHERE session_id = ?', (utc_now_iso(), session_id))


def revoke_session_by_hash(token_hash: str, path: Path = DB) -> None:
    with closing(_connect(path)) as con, con:
        con.execute('UPDATE user_sessions SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL',
                    (utc_now_iso(), token_hash))


def revoke_user_sessions(user_id: int, keep_token_hash: str | None = None, path: Path = DB) -> None:
    now = utc_now_iso()
    with closing(_connect(path)) as con, con:
        if keep_token_hash:
            con.execute(
                'UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND token_hash != ? AND revoked_at IS NULL',
                (now, user_id, keep_token_hash),
            )
        else:
            con.execute(
                'UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL',
                (now, user_id),
            )


def update_user_password(user_id: int, password_hash: str, must_change_password: int = 0, path: Path = DB) -> None:
    with closing(_connect(path)) as con, con:
        con.execute(
            'UPDATE users SET password_hash = ?, must_change_password = ?, updated_at = ? WHERE user_id = ?',
            (password_hash, int(bool(must_change_password)), utc_now_iso(), user_id),
        )


def set_user_active(user_id: int, is_active: bool, path: Path = DB) -> None:
    with closing(_connect(path)) as con, con:
        con.execute('UPDATE users SET is_active = ?, updated_at = ? WHERE user_id = ?',
                    (1 if is_active else 0, utc_now_iso(), user_id))


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------

def get_profile(user_id: int, path: Path = DB) -> dict[str, Any]:
    with closing(_connect(path)) as con:
        row = con.execute('SELECT * FROM user_profiles WHERE user_id = ?', (user_id,)).fetchone()
    if not row:
        return default_user_profile()
    return {
        'name': row['full_name'],
        'education': row['education'],
        'degree': row['degree'],
        'graduation_year': int(row['graduation_year']),
        'level': row['experience_level'],
        'experience': float(row['experience_years']),
        'salary': int(row['expected_salary']),
        'skills': _loads(row['skills_json'], []),
        'roles': _loads(row['preferred_roles_json'], []),
        'locations': _loads(row['preferred_locations_json'], []),
        'modes': _loads(row['preferred_modes_json'], []),
        'employment': row['employment_type'],
        'completion_pct': float(row['completion_pct']),
        'updated_at': row['updated_at'],
    }


def save_profile(user_id: int, profile: dict[str, Any], path: Path = DB) -> dict[str, Any]:
    now = utc_now_iso()
    cleaned = {
        'name': str(profile.get('name', '')).strip(),
        'education': str(profile.get('education', 'Bachelor')),
        'degree': str(profile.get('degree', '')).strip(),
        'graduation_year': int(profile.get('graduation_year', 2025)),
        'level': str(profile.get('level', 'Entry')),
        'experience': max(0.0, float(profile.get('experience', 0.0))),
        'salary': max(0, int(profile.get('salary', 0))),
        'skills': sorted({str(s).strip() for s in profile.get('skills', []) if str(s).strip()}),
        'roles': sorted({str(s).strip() for s in profile.get('roles', []) if str(s).strip()}),
        'locations': sorted({str(s).strip() for s in profile.get('locations', []) if str(s).strip()}),
        'modes': sorted({str(s).strip() for s in profile.get('modes', []) if str(s).strip()}),
        'employment': str(profile.get('employment', 'Full-time')),
    }
    completion = compute_profile_completion(cleaned)
    with closing(_connect(path)) as con, con:
        con.execute(
            """INSERT INTO user_profiles
               (user_id, full_name, education, degree, graduation_year, experience_level,
                experience_years, expected_salary, skills_json, preferred_roles_json,
                preferred_locations_json, preferred_modes_json, employment_type, completion_pct, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET
                full_name=excluded.full_name, education=excluded.education, degree=excluded.degree,
                graduation_year=excluded.graduation_year, experience_level=excluded.experience_level,
                experience_years=excluded.experience_years, expected_salary=excluded.expected_salary,
                skills_json=excluded.skills_json, preferred_roles_json=excluded.preferred_roles_json,
                preferred_locations_json=excluded.preferred_locations_json,
                preferred_modes_json=excluded.preferred_modes_json,
                employment_type=excluded.employment_type, completion_pct=excluded.completion_pct,
                updated_at=excluded.updated_at""",
            (user_id, cleaned['name'], cleaned['education'], cleaned['degree'], cleaned['graduation_year'],
             cleaned['level'], cleaned['experience'], cleaned['salary'], _dumps(cleaned['skills']),
             _dumps(cleaned['roles']), _dumps(cleaned['locations']), _dumps(cleaned['modes']),
             cleaned['employment'], completion, now),
        )
    return {**cleaned, 'completion_pct': completion, 'updated_at': now}


# ---------------------------------------------------------------------------
# Resumes (strictly scoped by user_id)
# ---------------------------------------------------------------------------

def save_resume_record(user_id: int, original_filename: str, stored_filename: str, file_type: str,
                       file_size_bytes: int, parsed: dict[str, Any], path: Path = DB) -> dict[str, Any]:
    now = utc_now_iso()
    with closing(_connect(path)) as con, con:
        cur = con.execute(
            """INSERT INTO resumes
               (user_id, original_filename, stored_filename, file_type, file_size_bytes,
                education_text, experience_text, projects_text, certifications_text,
                skills_json, uploaded_at, updated_at, is_active)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
            (user_id, original_filename[:200], stored_filename, file_type, int(file_size_bytes),
             str(parsed.get('education', '')), str(parsed.get('experience', '')),
             str(parsed.get('projects', '')), str(parsed.get('certifications', '')),
             _dumps(sorted({str(s).strip() for s in parsed.get('skills', []) if str(s).strip()})),
             now, now),
        )
        row = con.execute('SELECT * FROM resumes WHERE resume_id = ? AND user_id = ?', (cur.lastrowid, user_id)).fetchone()
        return _resume_row_to_dict(row)


def _resume_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        'resume_id': row['resume_id'],
        'user_id': row['user_id'],
        'original_filename': row['original_filename'],
        'stored_filename': row['stored_filename'],
        'file_type': row['file_type'],
        'file_size_bytes': row['file_size_bytes'],
        'education': row['education_text'],
        'experience': row['experience_text'],
        'projects': row['projects_text'],
        'certifications': row['certifications_text'],
        'skills': _loads(row['skills_json'], []),
        'uploaded_at': row['uploaded_at'],
        'updated_at': row['updated_at'],
        'is_active': bool(row['is_active']),
    }


def list_user_resumes(user_id: int, path: Path = DB) -> list[dict[str, Any]]:
    with closing(_connect(path)) as con:
        rows = con.execute(
            'SELECT * FROM resumes WHERE user_id = ? AND is_active = 1 ORDER BY uploaded_at DESC, resume_id DESC',
            (user_id,),
        ).fetchall()
    return [_resume_row_to_dict(r) for r in rows]


def get_user_resume(user_id: int, resume_id: int, path: Path = DB) -> dict[str, Any] | None:
    with closing(_connect(path)) as con:
        row = con.execute(
            'SELECT * FROM resumes WHERE resume_id = ? AND user_id = ? AND is_active = 1',
            (resume_id, user_id),
        ).fetchone()
    return _resume_row_to_dict(row) if row else None


def update_resume_fields(user_id: int, resume_id: int, education: str, experience: str,
                         projects: str, certifications: str, skills: list[str], path: Path = DB) -> bool:
    with closing(_connect(path)) as con, con:
        cur = con.execute(
            """UPDATE resumes
               SET education_text = ?, experience_text = ?, projects_text = ?,
                   certifications_text = ?, skills_json = ?, updated_at = ?
               WHERE resume_id = ? AND user_id = ? AND is_active = 1""",
            (education, experience, projects, certifications,
             _dumps(sorted({str(s).strip() for s in skills if str(s).strip()})),
             utc_now_iso(), resume_id, user_id),
        )
        return cur.rowcount > 0


def delete_user_resume(user_id: int, resume_id: int, uploads_dir: Path = USER_UPLOADS_DIR, path: Path = DB) -> bool:
    with closing(_connect(path)) as con, con:
        row = con.execute(
            'SELECT stored_filename FROM resumes WHERE resume_id = ? AND user_id = ? AND is_active = 1',
            (resume_id, user_id),
        ).fetchone()
        if not row:
            return False
        con.execute('UPDATE resumes SET is_active = 0, updated_at = ? WHERE resume_id = ? AND user_id = ?',
                    (utc_now_iso(), resume_id, user_id))
    # Best-effort safe removal of stored file if present.
    target_dir = (uploads_dir / f'user_{user_id}').resolve()
    target_file = (target_dir / row['stored_filename']).resolve()
    if str(target_file).startswith(str(target_dir)) and target_file.is_file():
        try:
            target_file.unlink()
        except OSError:
            pass
    return True


# ---------------------------------------------------------------------------
# Saved jobs (strictly scoped by user_id)
# ---------------------------------------------------------------------------

def save_job_for_user(user_id: int, job_key: str, job_title: str, company: str, location: str = '',
                      salary_display: str = 'Not available', source_label: str = 'Unverified',
                      job_id: str | None = None, application_url: str | None = None,
                      posting_date: str | None = None, notes: str = '', path: Path = DB) -> bool:
    with closing(_connect(path)) as con, con:
        cur = con.execute(
            """INSERT OR IGNORE INTO saved_jobs
               (user_id, job_key, job_id, job_title, company, location, salary_display,
                source_label, application_url, posting_date, notes, saved_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, job_key, job_id, job_title, company, location, salary_display,
             source_label, application_url, posting_date, notes, utc_now_iso()),
        )
        return cur.rowcount > 0


def list_saved_jobs(user_id: int, path: Path = DB) -> list[dict[str, Any]]:
    with closing(_connect(path)) as con:
        rows = con.execute(
            'SELECT * FROM saved_jobs WHERE user_id = ? ORDER BY saved_at DESC, saved_id DESC',
            (user_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def remove_saved_job(user_id: int, saved_id: int, path: Path = DB) -> bool:
    with closing(_connect(path)) as con, con:
        cur = con.execute('DELETE FROM saved_jobs WHERE saved_id = ? AND user_id = ?', (saved_id, user_id))
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Analysis history (strictly scoped by user_id)
# ---------------------------------------------------------------------------

def add_analysis_history(user_id: int, analysis_type: str, target_role: str,
                         summary: dict[str, Any], score: float | None = None, path: Path = DB) -> int:
    with closing(_connect(path)) as con, con:
        cur = con.execute(
            """INSERT INTO analysis_history (user_id, analysis_type, target_role, summary_json, score, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, analysis_type, target_role, _dumps(summary), score, utc_now_iso()),
        )
        return int(cur.lastrowid)


def list_analysis_history(user_id: int, analysis_type: str | None = None, path: Path = DB) -> list[dict[str, Any]]:
    with closing(_connect(path)) as con:
        if analysis_type:
            rows = con.execute(
                """SELECT * FROM analysis_history
                   WHERE user_id = ? AND analysis_type = ?
                   ORDER BY created_at DESC, analysis_id DESC""",
                (user_id, analysis_type),
            ).fetchall()
        else:
            rows = con.execute(
                'SELECT * FROM analysis_history WHERE user_id = ? ORDER BY created_at DESC, analysis_id DESC',
                (user_id,),
            ).fetchall()
    result = []
    for r in rows:
        item = dict(r)
        item['summary'] = _loads(item.pop('summary_json'), {})
        result.append(item)
    return result


# ---------------------------------------------------------------------------
# Activity, Audit & Error logs
# ---------------------------------------------------------------------------

def insert_activity_log(user_id: int | None, event_type: str, feature_name: str,
                        metadata: dict[str, Any] | None = None, path: Path = DB) -> None:
    with closing(_connect(path)) as con, con:
        con.execute(
            """INSERT INTO user_activity_logs (user_id, event_type, feature_name, metadata_json, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, event_type, feature_name, _dumps(metadata or {}), utc_now_iso()),
        )


def insert_audit_log(actor_user_id: int | None, action: str, target_type: str = '',
                     target_id: str = '', details: dict[str, Any] | None = None, path: Path = DB) -> None:
    with closing(_connect(path)) as con, con:
        con.execute(
            """INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, details_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (actor_user_id, action, target_type, str(target_id), _dumps(details or {}), utc_now_iso()),
        )


def insert_error_log(user_id: int | None, page_name: str, error_type: str,
                     error_message: str, path: Path = DB) -> None:
    with closing(_connect(path)) as con, con:
        con.execute(
            """INSERT INTO app_error_logs (user_id, page_name, error_type, error_message, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, page_name[:120], error_type[:120], error_message[:500], utc_now_iso()),
        )


# ---------------------------------------------------------------------------
# Dataset import history & staging
# ---------------------------------------------------------------------------

def record_dataset_import(uploaded_by: int | None, filename: str, file_type: str, total_rows: int,
                          valid_rows: int, missing_cells: int, duplicate_rows: int, invalid_rows: int,
                          completeness_pct: float, action_taken: str, notes: str = '',
                          path: Path = DB) -> int:
    with closing(_connect(path)) as con, con:
        cur = con.execute(
            """INSERT INTO dataset_import_history
               (uploaded_by, filename, file_type, total_rows, valid_rows, missing_cells,
                duplicate_rows, invalid_rows, completeness_pct, action_taken, notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (uploaded_by, filename[:200], file_type, int(total_rows), int(valid_rows),
             int(missing_cells), int(duplicate_rows), int(invalid_rows),
             float(completeness_pct), action_taken, notes[:500], utc_now_iso()),
        )
        return int(cur.lastrowid)


def stage_imported_jobs(import_id: int, rows: list[dict[str, Any]], path: Path = DB) -> int:
    now = utc_now_iso()
    with closing(_connect(path)) as con, con:
        con.executemany(
            """INSERT INTO staged_job_imports
               (import_id, job_id, company, job_title, description, industry, location, city, state,
                country, min_salary, max_salary, currency, experience, education, skills,
                employment_type, work_mode, posting_date, application_url, source, source_label,
                status, staged_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (import_id, str(r.get('job_id', '')), r.get('company'), r.get('job_title'),
                 r.get('description'), r.get('industry'), r.get('location'), r.get('city'),
                 r.get('state'), r.get('country'), r.get('min_salary'), r.get('max_salary'),
                 r.get('currency'), r.get('experience'), r.get('education'), r.get('skills'),
                 r.get('employment_type'), r.get('work_mode'), r.get('posting_date'),
                 r.get('application_url'), r.get('source'), r.get('source_label', 'Unverified'),
                 r.get('status'), now)
                for r in rows
            ],
        )
    return len(rows)


def list_dataset_imports(path: Path = DB) -> list[dict[str, Any]]:
    with closing(_connect(path)) as con:
        rows = con.execute(
            """SELECT h.import_id, COALESCE(u.username, 'system') AS uploaded_by_user,
                      h.filename, h.file_type, h.total_rows, h.valid_rows, h.missing_cells,
                      h.duplicate_rows, h.invalid_rows, h.completeness_pct, h.action_taken,
                      h.notes, h.created_at
               FROM dataset_import_history h
               LEFT JOIN users u ON u.user_id = h.uploaded_by
               ORDER BY h.created_at DESC, h.import_id DESC"""
        ).fetchall()
    return [dict(r) for r in rows]


def read_all_table_rows(table_name: str, path: Path = DB) -> list[dict[str, Any]]:
    """Internal allowlisted table reader for admin analytics."""
    allowed = {
        'users': SAFE_USER_COLS,
        'user_profiles': '*',
        'resumes': 'resume_id, user_id, original_filename, file_type, file_size_bytes, education_text, experience_text, projects_text, certifications_text, skills_json, uploaded_at, updated_at, is_active',
        'saved_jobs': '*',
        'analysis_history': '*',
        'user_activity_logs': '*',
        'audit_logs': '*',
        'app_error_logs': '*',
        'dataset_import_history': '*',
        'staged_job_imports': '*',
    }
    if table_name not in allowed:
        raise ValueError(f'Unsupported table: {table_name}')
    cols = allowed[table_name]
    with closing(_connect(path)) as con:
        rows = con.execute(f'SELECT {cols} FROM {table_name}').fetchall()
    return [dict(r) for r in rows]
