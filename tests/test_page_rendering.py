from unittest.mock import patch
import pytest
from streamlit.testing.v1 import AppTest
from config import ROOT

TEST_USER = {
    'user_id': 9999, 'username': 'test_seeker', 'role': 'user', 'is_active': 1,
    'must_change_password': 0, 'created_at': '2026-12-25T00:00:00+00:00',
    'last_login_at': '2026-12-25T00:00:00+00:00', 'login_count': 1,
    'updated_at': '2026-12-25T00:00:00+00:00',
}

PAGES = [
    ('dashboard', 'Executive Dashboard', 'Job market dashboard'),
    ('profile', 'My Profile', 'My profile'),
    ('job_matching', 'Personal Job Matching', 'Personal job matching'),
    ('live_jobs', 'Live Job Search', 'Live job search'),
    ('job_market', 'Job Market Analysis', 'Job market analysis'),
    ('skills_analysis', 'Skills Demand Intelligence', 'Skills demand intelligence'),
    ('skill_gap', 'Skill Gap Analyser', 'Skill gap analyser'),
    ('location_analysis', 'Location Analysis', 'Location analysis'),
    ('company_comparison', 'Company Comparison', 'Company comparison'),
    ('salary_analysis', 'Salary Analytics', 'Salary analytics'),
    ('career_simulator', 'Career What-If Simulator', 'Career what-if simulator'),
    ('excel_explorer', 'Excel Data Explorer', 'Excel data explorer'),
    ('sql_analytics', 'SQL Analytics', 'SQL analytics'),
    ('powerbi', 'Power BI Integration', 'Power BI integration'),
    ('reports', 'Reports and Downloads', 'Reports and downloads'),
]


@pytest.mark.parametrize('module,route,title', PAGES)
def test_direct_page_renders(module, route, title):
    with patch('auth.auth_service.get_authenticated_user', return_value=TEST_USER):
        app = AppTest.from_file(str(ROOT / 'pages' / f'{module}.py'), default_timeout=300).run()
    assert not app.exception
    assert app.sidebar.radio[0].value == route
    assert title in [element.value for element in app.title]


def test_dark_workspace_navigation():
    with patch('auth.auth_service.get_authenticated_user', return_value=TEST_USER):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=300).run()
        app.sidebar.toggle[0].set_value(True).run()
        app.sidebar.radio[0].set_value('Company Comparison').run()
    assert not app.exception
    assert app.sidebar.toggle[0].value is True
    assert 'Company comparison' in [element.value for element in app.title]
