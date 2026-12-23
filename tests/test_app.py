from streamlit.testing.v1 import AppTest
from config import ROOT

def test_navigation_and_profile():
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=300).run()
    assert not app.exception
    app.sidebar.radio[0].set_value('My Profile').run()
    app.text_input[0].set_value('Demo User')
    app.button[0].click().run()
    assert app.session_state['career_profile']['name']=='Demo User'
    app.text_input[0].set_value('Edited User')
    app.button[0].click().run()
    assert app.session_state['career_profile']['name']=='Edited User'
    app.button[1].click().run()
    assert app.session_state['career_profile']['name']==''
    for page in ['Personal Job Matching','Live Job Search','Job Market Analysis','Skills Demand Intelligence',
                 'Skill Gap Analyser','Location Analysis','Company Comparison','Salary Analytics',
                 'Career What-If Simulator','Excel Data Explorer','SQL Analytics','Power BI Integration',
                 'Reports and Downloads','Executive Dashboard']:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, f'{page}: {app.exception}'
