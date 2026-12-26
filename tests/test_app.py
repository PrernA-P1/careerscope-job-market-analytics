from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from config import ROOT

TEST_USER = {
    'user_id': 9999, 'username': 'test_seeker', 'role': 'user', 'is_active': 1,
    'must_change_password': 0, 'created_at': '2026-12-25T00:00:00+00:00',
    'last_login_at': '2026-12-25T00:00:00+00:00', 'login_count': 1,
    'updated_at': '2026-12-25T00:00:00+00:00',
}


def test_navigation_and_profile():
    with patch('auth.auth_service.get_authenticated_user', return_value=TEST_USER), \
         patch('database.platform_repo.save_profile'), \
         patch('utils.activity_logger.log_activity'):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=300).run()
        assert not app.exception
        app.sidebar.radio[0].set_value('My Profile').run()
        app.text_input[0].set_value('Demo User')
        app.button[0].click().run()
        assert app.session_state['career_profile']['name'] == 'Demo User'
        app.text_input[0].set_value('Edited User')
        app.button[0].click().run()
        assert app.session_state['career_profile']['name'] == 'Edited User'
        app.button[1].click().run()
        assert app.session_state['career_profile']['name'] == ''
        for page in ['Personal Job Matching', 'Live Job Search', 'Job Market Analysis', 'Skills Demand Intelligence',
                     'Skill Gap Analyser', 'Location Analysis', 'Company Comparison', 'Salary Analytics',
                     'Career What-If Simulator', 'Excel Data Explorer', 'SQL Analytics', 'Power BI Integration',
                     'Reports and Downloads', 'Executive Dashboard']:
            app.sidebar.radio[0].set_value(page).run()
            assert not app.exception, f'{page}: {app.exception}'
