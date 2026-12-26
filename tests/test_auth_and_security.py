"""Security, authentication, RBAC, session revocation, and isolation tests."""
import pytest
from auth import auth_service as auth
from auth.security import verify_password
from database.initialize_db import generate, write_db
from database.migrations import ensure_platform_schema
from database import platform_repo as repo
from utils.data_cleaning import clean
from pages.sql_analytics import _check_safe_sql


@pytest.fixture()
def isolated_db(tmp_path):
    db_path = tmp_path / 'careerscope_test.sqlite3'
    write_db(clean(generate(120)), db_path)
    ensure_platform_schema(db_path)
    return db_path


def test_user_registration_bcrypt_and_duplicate_rejection(isolated_db):
    user = auth.register_user('Alice_01', 'StrongPass1', 'StrongPass1', path=isolated_db)
    assert user['username'] == 'alice_01'
    assert user['role'] == 'user'
    assert 'password_hash' not in user

    raw = repo.get_user_for_auth('alice_01', path=isolated_db)
    assert raw['password_hash'] != 'StrongPass1'
    assert raw['password_hash'].startswith('$2')
    assert verify_password('StrongPass1', raw['password_hash'])
    assert not verify_password('WrongPass1', raw['password_hash'])

    with pytest.raises(auth.AuthError):
        auth.register_user('alice_01', 'StrongPass2', 'StrongPass2', path=isolated_db)
    with pytest.raises(auth.AuthError):
        auth.register_user('bob', 'short', 'short', path=isolated_db)
    with pytest.raises(auth.AuthError):
        auth.register_user('bob', 'StrongPass1', 'Mismatch1', path=isolated_db)


def test_user_and_admin_login_separation_and_forced_password_change(isolated_db):
    auth.register_user('seeker1', 'SeekerPass1', 'SeekerPass1', path=isolated_db)
    auth.bootstrap_admin_account('prerna', 'prerna123', path=isolated_db)

    # Normal user cannot log in via Admin Login
    with pytest.raises(auth.AuthError):
        auth.login_user('seeker1', 'SeekerPass1', required_role='admin', path=isolated_db)

    # Admin cannot log in via User Login
    with pytest.raises(auth.AuthError):
        auth.login_user('prerna', 'prerna123', required_role='user', path=isolated_db)

    # Admin first login requires password change
    admin_tok, admin_user = auth.login_user('prerna', 'prerna123', required_role='admin', path=isolated_db)
    assert admin_user['must_change_password'] == 1
    with pytest.raises(PermissionError):
        auth.require_admin(admin_tok, path=isolated_db)

    # Cannot keep temporary password
    with pytest.raises(auth.AuthError):
        auth.change_password(admin_tok, 'prerna123', 'prerna123', 'prerna123', path=isolated_db)

    # Change temporary password -> unblocks admin access
    updated = auth.change_password(admin_tok, 'prerna123', 'NewAdminPass99', 'NewAdminPass99', path=isolated_db)
    assert updated['must_change_password'] == 0
    assert auth.require_admin(admin_tok, path=isolated_db)['username'] == 'prerna'

    # Old password no longer works
    with pytest.raises(auth.AuthError):
        auth.login_user('prerna', 'prerna123', required_role='admin', path=isolated_db)

    # Normal user cannot pass require_admin
    user_tok, _ = auth.login_user('seeker1', 'SeekerPass1', required_role='user', path=isolated_db)
    with pytest.raises(PermissionError):
        auth.require_admin(user_tok, path=isolated_db)

    # Logout revokes token server-side
    auth.logout_session(user_tok, path=isolated_db)
    assert auth.get_authenticated_user(user_tok, path=isolated_db) is None
    with pytest.raises(PermissionError):
        auth.require_user(user_tok, path=isolated_db)


def test_account_deactivation_and_revocation(isolated_db):
    seeker = auth.register_user('tempuser', 'TempPass1', 'TempPass1', path=isolated_db)
    auth.bootstrap_admin_account('prerna', 'prerna123', path=isolated_db)
    admin_tok, _ = auth.login_user('prerna', 'prerna123', required_role='admin', path=isolated_db)
    auth.change_password(admin_tok, 'prerna123', 'AdminSecure99', 'AdminSecure99', path=isolated_db)

    seeker_tok, _ = auth.login_user('tempuser', 'TempPass1', required_role='user', path=isolated_db)
    assert auth.get_authenticated_user(seeker_tok, path=isolated_db) is not None

    # Admin deactivates user -> active session revoked immediately
    auth.set_user_active_status(admin_tok, seeker['user_id'], False, path=isolated_db)
    assert auth.get_authenticated_user(seeker_tok, path=isolated_db) is None
    with pytest.raises(auth.AuthError):
        auth.login_user('tempuser', 'TempPass1', required_role='user', path=isolated_db)

    # Reactivate -> login works again
    auth.set_user_active_status(admin_tok, seeker['user_id'], True, path=isolated_db)
    tok2, _ = auth.login_user('tempuser', 'TempPass1', required_role='user', path=isolated_db)
    assert auth.require_user(tok2, path=isolated_db)['username'] == 'tempuser'


def test_cross_user_data_isolation(isolated_db):
    u1 = auth.register_user('user_one', 'PassOne123', 'PassOne123', path=isolated_db)
    u2 = auth.register_user('user_two', 'PassTwo123', 'PassTwo123', path=isolated_db)

    repo.save_profile(u1['user_id'], {'name': 'Alice Private', 'skills': ['Python', 'AWS'], 'roles': ['Data Engineer']}, path=isolated_db)
    repo.save_profile(u2['user_id'], {'name': 'Bob Private', 'skills': ['Excel'], 'roles': ['Business Analyst']}, path=isolated_db)
    assert repo.get_profile(u1['user_id'], path=isolated_db)['name'] == 'Alice Private'
    assert repo.get_profile(u2['user_id'], path=isolated_db)['name'] == 'Bob Private'

    r1 = repo.save_resume_record(u1['user_id'], 'alice.pdf', 'abc.pdf', 'pdf', 100,
                                 {'education': 'MCA', 'experience': '2 yrs', 'projects': 'BI', 'certifications': '', 'skills': ['Python']},
                                 path=isolated_db)
    assert repo.get_user_resume(u2['user_id'], r1['resume_id'], path=isolated_db) is None
    assert not repo.update_resume_fields(u2['user_id'], r1['resume_id'], 'hacked', '', '', '', [], path=isolated_db)
    assert not repo.delete_user_resume(u2['user_id'], r1['resume_id'], path=isolated_db)

    repo.save_job_for_user(u1['user_id'], 'db:CS000001', 'Data Analyst', 'Acme', source_label='Demo Data', path=isolated_db)
    u1_jobs = repo.list_saved_jobs(u1['user_id'], path=isolated_db)
    assert len(u1_jobs) == 1
    assert repo.list_saved_jobs(u2['user_id'], path=isolated_db) == []
    assert not repo.remove_saved_job(u2['user_id'], u1_jobs[0]['saved_id'], path=isolated_db)

    repo.add_analysis_history(u1['user_id'], 'readiness', 'Data Engineer', {'index': 82.0}, score=82.0, path=isolated_db)
    assert len(repo.list_analysis_history(u1['user_id'], path=isolated_db)) == 1
    assert repo.list_analysis_history(u2['user_id'], path=isolated_db) == []


def test_sql_analytics_blocks_private_tables():
    _check_safe_sql('SELECT * FROM job_records LIMIT 10')
    _check_safe_sql('SELECT COUNT(*) FROM jobs JOIN companies USING(company_id)')
    for tbl in ('users', 'user_sessions', 'user_profiles', 'resumes', 'saved_jobs',
                'analysis_history', 'user_activity_logs', 'audit_logs', 'app_error_logs',
                'dataset_import_history', 'staged_job_imports'):
        with pytest.raises(ValueError):
            _check_safe_sql(f'SELECT * FROM {tbl}')
