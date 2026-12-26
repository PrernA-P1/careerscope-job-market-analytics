"""Shared CareerScope shell for the main app and direct page entrypoints."""
import streamlit as st
from config import DB
from database.initialize_db import initialize
from database.db_manager import load
from database.migrations import ensure_platform_schema
from auth.auth_service import clear_session_state, get_current_user
from utils.activity_logger import log_error
from pages import dashboard, profile, job_matching, live_jobs, job_market, skills_analysis, skill_gap
from pages import location_analysis, company_comparison, salary_analysis, career_simulator
from pages import excel_explorer, sql_analytics, powerbi, reports
from pages import common, career_readiness, admin_analytics
from pages import account_portal, user_dashboard, super_admin_dashboard


@st.cache_data
def data():
    if not DB.exists():
        initialize()
    return load()


routes = {
    'Executive Dashboard': dashboard, 'My Profile': profile, 'Personal Job Matching': job_matching,
    'Live Job Search': live_jobs, 'Job Market Analysis': job_market, 'Skills Demand Intelligence': skills_analysis,
    'Skill Gap Analyser': skill_gap, 'Location Analysis': location_analysis, 'Company Comparison': company_comparison,
    'Salary Analytics': salary_analysis, 'Career What-If Simulator': career_simulator,
    'Excel Data Explorer': excel_explorer, 'SQL Analytics': sql_analytics, 'Power BI Integration': powerbi,
    'Reports and Downloads': reports,
    'Common': common, 'Career Readiness Index': career_readiness, 'Admin Analytics': admin_analytics,
    'Account & Login': account_portal, 'My Account Dashboard': user_dashboard, 'Prerna Super Admin': super_admin_dashboard,
}
ADMIN_ONLY_ROUTES = {'Prerna Super Admin'}


def visible_routes_for_user(active_user):
    if active_user and active_user.get('role') == 'admin':
        return dict(routes)
    return {k: v for k, v in routes.items() if k not in ADMIN_ONLY_ROUTES}


def _apply_theme(dark=False, hide_sidebar=False):
    bg, panel, ink, muted, border = ('#101D24', '#182A34', '#E6F0F2', '#A3BAC3', '#304652') if dark else (
        '#F4F8F8', '#FFFFFF', '#153943', '#52717A', '#DCE7EA')
    hide_css = (
        '[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display:none !important;}'
        if hide_sidebar else ''
    )
    st.markdown(f"""<style>
.stApp {{background:{bg};color:{ink};}}
[data-testid="stSidebar"] {{background:{panel};}}
{hide_css}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label {{color:{ink};}}
[data-testid="stCaptionContainer"] p {{color:{muted};}}
.block-container {{padding-top:3.5rem;max-width:1600px;}}
.eyebrow {{font-size:.72rem;font-weight:700;letter-spacing:.14em;color:#187D83;}}
.metric-card {{background:{panel};border:1px solid {border};border-top:3px solid #187D83;
border-radius:12px;padding:15px 16px;min-height:95px;margin:5px 0 12px;}}
.metric-card span {{display:block;color:{muted};font-size:.82rem;font-weight:600;}}
.metric-card strong {{display:block;color:{ink};font-size:clamp(1.05rem,1.7vw,1.8rem);margin-top:5px;}}
</style>""", unsafe_allow_html=True)


def run_workspace(initial_page=None):
    st.set_page_config(page_title='CareerScope', page_icon='◈', layout='wide')
    try:
        ensure_platform_schema(DB)
    except Exception:
        pass
    active_user = get_current_user(DB)

    # Mandatory authentication gate: show ONLY Login / Register (or forced password change)
    # with no sidebar, no workspace navigation, and no dashboard content.
    if not active_user or active_user.get('must_change_password'):
        _apply_theme(dark=False, hide_sidebar=True)
        account_portal.render(None, None, False)
        return

    # Server-side RBAC guard for direct entry into admin-only routes.
    if initial_page in ADMIN_ONLY_ROUTES and active_user.get('role') != 'admin':
        _apply_theme(dark=False, hide_sidebar=False)
        st.error('Access denied: Administrator authorization required.')
        return

    visible_routes = visible_routes_for_user(active_user)
    route_keys = list(visible_routes)
    default_route = 'Prerna Super Admin' if active_user['role'] == 'admin' else 'My Account Dashboard'

    # Honor explicit multipage entrypoint switches once, while letting post-login
    # redirects and Workspace radio selections work seamlessly.
    if initial_page in visible_routes and st.session_state.get('_last_entrypoint') != initial_page:
        st.session_state['workspace_selected_page'] = initial_page
        st.session_state['_last_entrypoint'] = initial_page
    elif st.session_state.get('workspace_selected_page') not in route_keys:
        st.session_state['workspace_selected_page'] = default_route
        st.session_state['_last_entrypoint'] = initial_page

    with st.sidebar:
        st.markdown('## ◈ CareerScope')
        st.caption('JOB MARKET INTELLIGENCE')
        page = st.radio('Workspace', route_keys, key='workspace_selected_page')
        dark = st.toggle('Dark workspace')
        role_tag = 'Super Admin' if active_user['role'] == 'admin' else 'Job Seeker'
        st.caption(f"Signed in: {active_user['username']} ({role_tag})")
        if st.button('Sign out', key='sidebar_signout_btn'):
            clear_session_state()
            st.rerun()
        st.caption('Portfolio workspace · Sample data')

    _apply_theme(dark=dark, hide_sidebar=False)

    try:
        df = data()
    except Exception as exc:
        st.error(f'Database could not be loaded. Details: {exc}')
        st.stop()
    try:
        visible_routes[page].render(df, profile.current(), dark)
    except Exception as exc:
        log_error(active_user['user_id'], page, exc, path=DB)
        raise
