"""Server-side authentication, sessions, and RBAC for CareerScope."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from typing import Any
from config import DB
from auth.security import (
    generate_session_token,
    hash_password,
    hash_token,
    normalize_username,
    validate_password_strength,
    validate_username,
    verify_password,
)
from database import platform_repo as repo

SESSION_DURATION_HOURS = 12
SESSION_STATE_KEY = 'careerscope_session_token'


class AuthError(Exception):
    """Raised for expected authentication or validation failures."""


def _session_expiry_iso(hours: int = SESSION_DURATION_HOURS) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).replace(microsecond=0).isoformat()


def register_user(username: str, password: str, confirm_password: str, path: Path = DB) -> dict[str, Any]:
    ok, msg = validate_username(username)
    if not ok:
        raise AuthError(msg)
    ok, msg = validate_password_strength(password)
    if not ok:
        raise AuthError(msg)
    if password != confirm_password:
        raise AuthError('Passwords do not match.')
    norm = normalize_username(username)
    pw_hash = hash_password(password)
    try:
        user = repo.create_user(norm, pw_hash, role='user', must_change_password=0, path=path)
    except sqlite3.IntegrityError:
        raise AuthError('That username is already registered.')
    repo.insert_activity_log(user['user_id'], 'register', 'Account Portal', {'role': 'user'}, path=path)
    return user


def login_user(username: str, password: str, required_role: str | None = None,
               path: Path = DB) -> tuple[str, dict[str, Any]]:
    norm = normalize_username(username)
    if not norm or not password:
        raise AuthError('Enter both username and password.')
    record = repo.get_user_for_auth(norm, path=path)
    if not record or not verify_password(password, record['password_hash']):
        raise AuthError('Invalid username or password.')
    if not record['is_active']:
        raise AuthError('This account has been deactivated. Contact the administrator.')
    if required_role and record['role'] != required_role:
        if required_role == 'admin':
            raise AuthError('This login option is restricted to authorized administrators.')
        raise AuthError('Please use the Admin Login option for administrator accounts.')

    token = generate_session_token()
    token_hash = hash_token(token)
    repo.record_login_success(record['user_id'], token_hash, _session_expiry_iso(), path=path)
    repo.insert_activity_log(
        record['user_id'],
        'login',
        'Admin Login' if record['role'] == 'admin' else 'User Login',
        {'role': record['role']},
        path=path,
    )
    if record['role'] == 'admin':
        repo.insert_audit_log(record['user_id'], 'admin_login', 'user', str(record['user_id']),
                              {'username': record['username']}, path=path)
    safe_user = repo.get_user_safe(record['user_id'], path=path)
    return token, safe_user


def get_authenticated_user(token: str | None, path: Path = DB) -> dict[str, Any] | None:
    if not token:
        return None
    sess = repo.get_session_with_user(hash_token(token), path=path)
    if not sess:
        return None
    if sess.get('revoked_at') or not sess.get('is_active'):
        return None
    try:
        expires = datetime.fromisoformat(sess['expires_at'])
    except ValueError:
        return None
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) >= expires:
        repo.revoke_session_by_hash(hash_token(token), path=path)
        return None
    repo.touch_session(sess['session_id'], path=path)
    return {
        'user_id': sess['user_id'],
        'username': sess['username'],
        'role': sess['role'],
        'is_active': sess['is_active'],
        'must_change_password': sess['must_change_password'],
        'created_at': sess['created_at'],
        'last_login_at': sess['last_login_at'],
        'login_count': sess['login_count'],
        'updated_at': sess['updated_at'],
    }


def require_user(token: str | None, allow_pending_password_change: bool = False,
                 path: Path = DB) -> dict[str, Any]:
    user = get_authenticated_user(token, path=path)
    if not user:
        raise PermissionError('Authentication required. Please sign in.')
    if not allow_pending_password_change and user.get('must_change_password'):
        raise PermissionError('Password change required before continuing.')
    return user


def require_admin(token: str | None, path: Path = DB) -> dict[str, Any]:
    user = require_user(token, allow_pending_password_change=False, path=path)
    if user.get('role') != 'admin':
        raise PermissionError('Administrator authorization required.')
    return user


def logout_session(token: str | None, path: Path = DB) -> None:
    if not token:
        return
    user = get_authenticated_user(token, path=path)
    repo.revoke_session_by_hash(hash_token(token), path=path)
    if user:
        repo.insert_activity_log(user['user_id'], 'logout', 'Account Portal', {'role': user['role']}, path=path)
        if user['role'] == 'admin':
            repo.insert_audit_log(user['user_id'], 'admin_logout', 'user', str(user['user_id']),
                                  {'username': user['username']}, path=path)


def change_password(token: str | None, current_password: str, new_password: str,
                    confirm_password: str, path: Path = DB) -> dict[str, Any]:
    user = require_user(token, allow_pending_password_change=True, path=path)
    record = repo.get_user_for_auth(user['username'], path=path)
    if not record or not verify_password(current_password, record['password_hash']):
        raise AuthError('Current password is incorrect.')
    ok, msg = validate_password_strength(new_password)
    if not ok:
        raise AuthError(msg)
    if new_password == current_password:
        raise AuthError('New password must be different from your current password.')
    if new_password != confirm_password:
        raise AuthError('New passwords do not match.')

    repo.update_user_password(user['user_id'], hash_password(new_password), must_change_password=0, path=path)
    repo.revoke_user_sessions(user['user_id'], keep_token_hash=hash_token(token or ''), path=path)
    repo.insert_activity_log(user['user_id'], 'password_change', 'Account Portal',
                             {'role': user['role']}, path=path)
    if user['role'] == 'admin':
        repo.insert_audit_log(user['user_id'], 'admin_password_change', 'user', str(user['user_id']),
                              {'username': user['username']}, path=path)
    return repo.get_user_safe(user['user_id'], path=path)


def set_user_active_status(admin_token: str | None, target_user_id: int,
                           is_active: bool, path: Path = DB) -> dict[str, Any]:
    admin = require_admin(admin_token, path=path)
    target = repo.get_user_safe(target_user_id, path=path)
    if not target:
        raise AuthError('User account not found.')
    if target['user_id'] == admin['user_id'] and not is_active:
        raise AuthError('You cannot deactivate your own administrator account.')
    repo.set_user_active(target_user_id, is_active, path=path)
    if not is_active:
        repo.revoke_user_sessions(target_user_id, path=path)
    action = 'user_activated' if is_active else 'user_deactivated'
    repo.insert_audit_log(admin['user_id'], action, 'user', str(target_user_id),
                          {'username': target['username']}, path=path)
    return repo.get_user_safe(target_user_id, path=path)


def bootstrap_admin_account(username: str, temp_password: str, path: Path = DB) -> dict[str, Any]:
    """Create the initial Super Admin account if it does not already exist.

    Never overwrites an existing admin account or resets an already-changed password.
    """
    ok, msg = validate_username(username)
    if not ok:
        raise AuthError(msg)
    if not temp_password or len(temp_password) < 6:
        raise AuthError('Temporary admin password must be at least 6 characters.')
    norm = normalize_username(username)
    existing = repo.get_user_for_auth(norm, path=path)
    if existing:
        return repo.get_user_safe(existing['user_id'], path=path)
    created = repo.create_user(norm, hash_password(temp_password), role='admin',
                               must_change_password=1, path=path)
    repo.insert_audit_log(created['user_id'], 'admin_bootstrapped', 'user', str(created['user_id']),
                          {'username': norm, 'must_change_password': True}, path=path)
    return created


# ---------------------------------------------------------------------------
# Streamlit session helpers
# ---------------------------------------------------------------------------

def get_session_token() -> str | None:
    import streamlit as st
    return st.session_state.get(SESSION_STATE_KEY)


def get_current_user(path: Path = DB) -> dict[str, Any] | None:
    token = get_session_token()
    user = get_authenticated_user(token, path=path)
    if token and not user:
        import streamlit as st
        st.session_state.pop(SESSION_STATE_KEY, None)
    return user


def set_session_token(token: str) -> None:
    import streamlit as st
    st.session_state[SESSION_STATE_KEY] = token


def clear_session_state() -> None:
    import streamlit as st
    token = st.session_state.pop(SESSION_STATE_KEY, None)
    if token:
        logout_session(token)
    for k in ('career_profile', 'workspace_selected_page', '_last_entrypoint', 'acct_prof_rev'):
        st.session_state.pop(k, None)
    st.session_state['profile_revision'] = st.session_state.get('profile_revision', 0) + 1
