import streamlit as st
from workspace import run_workspace


def home():
    run_workspace()


# List the user-facing pages explicitly. The helper in pages/common.py
# stays importable without appearing in Streamlit's navigation.
PAGE_FILES = [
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
]

pages = [st.Page(home, title='app', default=True)]
pages.extend(st.Page(f'pages/{filename}.py', title=title) for filename, title in PAGE_FILES)
st.navigation(pages, position='sidebar').run()
