from io import BytesIO
from zipfile import ZipFile
import pandas as pd
from reportlab.pdfgen import canvas
from streamlit.testing.v1 import AppTest
from config import ROOT
from analysis.readiness import readiness
from utils.resume_reader import extract_skills


def test_resume_formats():
    assert extract_skills(b'Python, SQL and JavaScript', 'resume.txt') == ['Python', 'SQL', 'JavaScript']
    pdf = BytesIO()
    c = canvas.Canvas(pdf)
    c.drawString(30, 750, 'Python SQL Excel')
    c.save()
    assert extract_skills(pdf.getvalue(), 'resume.pdf') == ['Python', 'SQL', 'Excel']
    doc = BytesIO()
    with ZipFile(doc, 'w') as z:
        z.writestr('word/document.xml', '<document xmlns:w="urn:word"><w:t>Power BI and Tableau</w:t></document>')
    assert extract_skills(doc.getvalue(), 'resume.docx') == ['Power BI', 'Tableau']


def test_readiness():
    jobs = pd.DataFrame({'skills': ['Python, SQL', 'Python'], 'experience': [2, 4]})
    result = readiness(jobs, {'skills': ['Python'], 'experience': 3})
    assert result['skill_coverage'] == 2 / 3
    assert result['experience_coverage'] == 1
    assert result['index'] == 76.7
    assert readiness(jobs.iloc[:0], {}) is None


from unittest.mock import patch


def test_new_sections():
    fake_user = {
        'user_id': 9999, 'username': 'test_seeker', 'role': 'user', 'is_active': 1,
        'must_change_password': 0, 'created_at': '2026-12-25T00:00:00+00:00',
        'last_login_at': '2026-12-25T00:00:00+00:00', 'login_count': 1,
        'updated_at': '2026-12-25T00:00:00+00:00',
    }
    with patch('auth.auth_service.get_authenticated_user', return_value=fake_user):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=180).run()
        for route in ['Common', 'Career Readiness Index', 'Admin Analytics']:
            app.sidebar.radio[0].set_value(route).run()
            assert not app.exception
            assert route in [t.value for t in app.title]
