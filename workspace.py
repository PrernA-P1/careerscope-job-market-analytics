"""Shared CareerScope shell for the main app and direct page entrypoints."""
import streamlit as st
from config import DB
from database.initialize_db import initialize
from database.db_manager import load
from pages import dashboard, profile, job_matching, live_jobs, job_market, skills_analysis, skill_gap
from pages import location_analysis, company_comparison, salary_analysis, career_simulator
from pages import excel_explorer, sql_analytics, powerbi, reports
from pages import common, career_readiness, admin_analytics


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
}


def run_workspace(initial_page=None):
    st.set_page_config(page_title='CareerScope', page_icon='◈', layout='wide')
    with st.sidebar:
        st.markdown('## ◈ CareerScope')
        st.caption('JOB MARKET INTELLIGENCE')
        page = st.radio('Workspace', list(routes),
                        index=list(routes).index(initial_page) if initial_page in routes else 0)
        dark = st.toggle('Dark workspace')
        st.caption('Portfolio workspace · Sample data')

    bg, panel, ink, muted, border = ('#101D24', '#182A34', '#E6F0F2', '#A3BAC3', '#304652') if dark else (
        '#F4F8F8', '#FFFFFF', '#153943', '#52717A', '#DCE7EA')
    st.markdown(f"""<style>
.stApp {{background:{bg};color:{ink};}}
[data-testid="stSidebar"] {{background:{panel};}}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label {{color:{ink};}}
[data-testid="stCaptionContainer"] p {{color:{muted};}}
.block-container {{padding-top:3.5rem;max-width:1600px;}}
.eyebrow {{font-size:.72rem;font-weight:700;letter-spacing:.14em;color:#187D83;}}
.metric-card {{background:{panel};border:1px solid {border};border-top:3px solid #187D83;
border-radius:12px;padding:15px 16px;min-height:95px;margin:5px 0 12px;}}
.metric-card span {{display:block;color:{muted};font-size:.82rem;font-weight:600;}}
.metric-card strong {{display:block;color:{ink};font-size:clamp(1.05rem,1.7vw,1.8rem);margin-top:5px;}}
</style>""", unsafe_allow_html=True)

    try:
        df = data()
    except Exception as exc:
        st.error(f'Database could not be loaded. Details: {exc}')
        st.stop()
    routes[page].render(df, profile.current(), dark)
