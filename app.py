import streamlit as st
from config import DB
from auth.auth_service import get_current_user
from database.migrations import ensure_platform_schema
from workspace import run_workspace


def home():
    run_workspace()


# List the user-facing pages explicitly. All original 18 pages remain intact
# and are exposed after authentication.
BASE_PAGE_FILES = [
    ('career_simulator', 'career simulator'),
    ('career_readiness', 'career readiness'),
    ('admin_analytics', 'admin analytics'),
    ('common', 'common'),
    ('company_comparison', 'company comparison'),
    ('dashboard', 'dashboard'),
    ('excel_explorer', 'excel explorer'),
    ('job_market', 'job market'),
    ('job_matching', 'job matching'),
    ('live_jobs', 'live jobs'),
    ('location_analysis', 'location analysis'),
    ('powerbi', 'powerbi'),
    ('profile', 'profile'),
    ('reports', 'reports'),
    ('salary_analysis', 'salary analysis'),
    ('skill_gap', 'skill gap'),
    ('skills_analysis', 'skills analysis'),
    ('sql_analytics', 'sql analytics'),
    ('account_portal', 'account login'),
    ('user_dashboard', 'my account dashboard'),
]
ADMIN_PAGE_FILES = [
    ('super_admin_dashboard', 'prerna super admin'),
]
PAGE_FILES = BASE_PAGE_FILES + ADMIN_PAGE_FILES

try:
    ensure_platform_schema(DB)
except Exception:
    pass

active_user = get_current_user(DB)
if not active_user or active_user.get('must_change_password'):
    # Hide sidebar navigation completely and prevent direct URL access until signed in.
    auth_page = st.Page(home, title='Login', default=True)
    st.navigation([auth_page], position='hidden').run()
else:
    allowed_files = BASE_PAGE_FILES + (ADMIN_PAGE_FILES if active_user['role'] == 'admin' else [])
    pages = [st.Page(home, title='app', default=True)]
    pages.extend(st.Page(f'pages/{filename}.py', title=title) for filename, title in allowed_files)
    st.navigation(pages, position='sidebar').run()
