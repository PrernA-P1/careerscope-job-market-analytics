"""End-to-end tests for CareerScope's mandatory authentication gate and redirects."""
from unittest.mock import patch
import pytest
from streamlit.testing.v1 import AppTest
from config import ROOT
from auth import auth_service as auth
from database.initialize_db import generate, write_db
from database.migrations import ensure_platform_schema
from utils.data_cleaning import clean


@pytest.fixture()
def auth_db(tmp_path):
    db_path = tmp_path / 'mandatory_auth_test.sqlite3'
    write_db(clean(generate(100)), db_path)
    ensure_platform_schema(db_path)
    return db_path


def test_fresh_app_opens_only_on_login_without_sidebar(auth_db):
    with patch('app.DB', auth_db), patch('workspace.DB', auth_db):
        at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=120).run()
    assert not at.exception
    titles = [t.value for t in at.title]
    assert titles == ['Account & Login']
    # No workspace radio selector or sidebar widgets before login.
    assert len(at.sidebar.radio) == 0
    assert len(at.sidebar.toggle) == 0
    assert 'Job market dashboard' not in titles


@pytest.mark.parametrize('module', [
    'dashboard', 'profile', 'job_matching', 'live_jobs', 'job_market',
    'skills_analysis', 'skill_gap', 'location_analysis', 'company_comparison',
    'salary_analysis', 'career_simulator', 'excel_explorer', 'sql_analytics',
    'powerbi', 'reports', 'common', 'career_readiness', 'admin_analytics',
    'user_dashboard', 'super_admin_dashboard',
])
def test_logged_out_direct_page_navigation_blocked(module, auth_db):
    with patch('workspace.DB', auth_db):
        at = AppTest.from_file(str(ROOT / 'pages' / f'{module}.py'), default_timeout=120).run()
    assert not at.exception
    assert [t.value for t in at.title] == ['Account & Login']
    assert len(at.sidebar.radio) == 0


def test_normal_user_login_redirects_to_user_dashboard_and_logout_returns_to_login(auth_db):
    auth.register_user('demo_seeker', 'SeekerPass1', 'SeekerPass1', path=auth_db)
    token, _ = auth.login_user('demo_seeker', 'SeekerPass1', required_role='user', path=auth_db)
    orig_get_auth = auth.get_authenticated_user
    orig_logout = auth.logout_session

    with patch('auth.auth_service.get_authenticated_user', side_effect=lambda tok, path=None: orig_get_auth(tok, path=auth_db)), \
         patch('auth.auth_service.logout_session', side_effect=lambda tok, path=None: orig_logout(tok, path=auth_db)):
        at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=120)
        at.session_state[auth.SESSION_STATE_KEY] = token
        at.run()
        assert not at.exception
        # Redirected to User Dashboard, NOT Super Admin.
        assert 'My Account Dashboard' in [t.value for t in at.title]
        assert at.sidebar.radio[0].value == 'My Account Dashboard'
        assert 'Prerna Super Admin' not in at.sidebar.radio[0].options
        # All 18 original workspace sections remain visible after login.
        for orig in [
            'Executive Dashboard', 'My Profile', 'Personal Job Matching', 'Live Job Search',
            'Job Market Analysis', 'Skills Demand Intelligence', 'Skill Gap Analyser',
            'Location Analysis', 'Company Comparison', 'Salary Analytics',
            'Career What-If Simulator', 'Excel Data Explorer', 'SQL Analytics',
            'Power BI Integration', 'Reports and Downloads', 'Common',
            'Career Readiness Index', 'Admin Analytics',
        ]:
            assert orig in at.sidebar.radio[0].options

        # Logout via sidebar button ends session and returns to Login.
        at.sidebar.button[0].click().run()
        assert not at.exception
        assert [t.value for t in at.title] == ['Account & Login']
        assert len(at.sidebar.radio) == 0
        assert orig_get_auth(token, path=auth_db) is None


def test_normal_user_direct_admin_page_blocked(auth_db):
    auth.register_user('normal_user', 'NormalPass1', 'NormalPass1', path=auth_db)
    token, _ = auth.login_user('normal_user', 'NormalPass1', required_role='user', path=auth_db)
    orig_get_auth = auth.get_authenticated_user

    with patch('auth.auth_service.get_authenticated_user', side_effect=lambda tok, path=None: orig_get_auth(tok, path=auth_db)):
        at = AppTest.from_file(str(ROOT / 'pages' / 'super_admin_dashboard.py'), default_timeout=120)
        at.session_state[auth.SESSION_STATE_KEY] = token
        at.run()
    assert not at.exception
    assert any('Access denied' in e.value for e in at.error)
    assert 'Prerna Super Admin Dashboard' not in [t.value for t in at.title]


def test_admin_forced_password_change_and_redirect_to_super_admin(auth_db):
    auth.bootstrap_admin_account('prerna', 'prerna123', path=auth_db)
    admin_tok, admin_user = auth.login_user('prerna', 'prerna123', required_role='admin', path=auth_db)
    assert admin_user['must_change_password'] == 1
    orig_get_auth = auth.get_authenticated_user

    # While password change is pending, sidebar & admin dashboard stay hidden.
    with patch('auth.auth_service.get_authenticated_user', side_effect=lambda tok, path=None: orig_get_auth(tok, path=auth_db)):
        at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=120)
        at.session_state[auth.SESSION_STATE_KEY] = admin_tok
        at.run()
        assert not at.exception
        assert [t.value for t in at.title] == ['Account & Login']
        assert len(at.sidebar.radio) == 0
        assert any('First login detected' in w.value for w in at.warning)

    # After password change, admin lands directly on Prerna Super Admin Dashboard.
    auth.change_password(admin_tok, 'prerna123', 'PrernaNewPass99', 'PrernaNewPass99', path=auth_db)
    with patch('auth.auth_service.get_authenticated_user', side_effect=lambda tok, path=None: orig_get_auth(tok, path=auth_db)):
        at2 = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=120)
        at2.session_state[auth.SESSION_STATE_KEY] = admin_tok
        at2.run()
        assert not at2.exception
        assert 'Prerna Super Admin Dashboard' in [t.value for t in at2.title]
        assert at2.sidebar.radio[0].value == 'Prerna Super Admin'
        assert 'Prerna Super Admin' in at2.sidebar.radio[0].options
