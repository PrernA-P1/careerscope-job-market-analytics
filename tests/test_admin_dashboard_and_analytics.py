"""Tests for Super Admin analytics, source labels, dataset staging, reports, and UI pages."""
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from config import ROOT
from analysis import admin_analytics_service as svc
from auth import auth_service as auth
from database import platform_repo as repo
from database.initialize_db import generate, write_db
from database.migrations import ensure_platform_schema
from database.db_manager import load
from utils.admin_report_generator import build_admin_excel, build_admin_pdf
from utils.data_cleaning import clean
from utils.source_labels import DEMO_DATA, EXTERNAL_REMOTIVE, UNVERIFIED, attach_source_labels, classify_source


@pytest.fixture()
def admin_fixture(tmp_path):
    db_path = tmp_path / 'admin_test.sqlite3'
    raw = generate(160)
    jobs_df = clean(raw)
    write_db(jobs_df, db_path)
    ensure_platform_schema(db_path)

    u1 = auth.register_user('demo_seeker', 'SeekerPass1', 'SeekerPass1', path=db_path)
    repo.save_profile(u1['user_id'], {
        'name': 'Demo Seeker', 'education': 'Master', 'degree': 'MCA',
        'skills': ['Python', 'SQL'], 'roles': ['Data Analyst'], 'locations': ['Bengaluru'],
        'modes': ['Hybrid'], 'salary': 700000, 'experience': 1.0, 'employment': 'Full-time',
    }, path=db_path)
    repo.save_job_for_user(u1['user_id'], 'db:CS000020', 'Data Analyst', 'Aster Metrics',
                           source_label=DEMO_DATA, path=db_path)
    repo.add_analysis_history(u1['user_id'], 'skill_gap', 'Data Analyst', {'matched': 2, 'missing': 3}, score=40.0, path=db_path)
    repo.add_analysis_history(u1['user_id'], 'readiness', 'Data Analyst', {'index': 61.5}, score=61.5, path=db_path)
    repo.insert_activity_log(u1['user_id'], 'job_search', 'Job Market Analysis', {'results': 20}, path=db_path)
    repo.insert_activity_log(u1['user_id'], 'job_match_generated', 'My Account Dashboard', {'top_score': 88.0}, path=db_path)
    repo.insert_error_log(u1['user_id'], 'Test Page', 'RuntimeError', 'Simulated error', path=db_path)
    return db_path, jobs_df, raw


def test_source_classification():
    assert classify_source('Synthetic demonstration') == DEMO_DATA
    assert classify_source('Remotive', 'https://remotive.com/remote-jobs/123') == EXTERNAL_REMOTIVE
    assert classify_source('Unknown Feed', None) == UNVERIFIED
    assert classify_source(None, None) == UNVERIFIED
    sample = pd.DataFrame({'source': ['Synthetic demonstration', 'Other'], 'application_url': [None, None]})
    labeled = attach_source_labels(sample)
    assert list(labeled['source_label']) == [DEMO_DATA, UNVERIFIED]


def test_admin_analytics_functions(admin_fixture):
    db_path, jobs_df, raw = admin_fixture

    kpis = svc.platform_kpis(jobs_df, path=db_path)
    assert kpis['total_registered_users'] == 1
    assert kpis['total_active_users'] == 1
    assert kpis['total_job_records'] == len(jobs_df)
    assert kpis['total_saved_jobs'] == 1
    assert kpis['total_job_searches'] == 1
    assert kpis['total_skill_gap_analyses'] == 1
    assert kpis['total_readiness_assessments'] == 1

    trends = svc.platform_trends(jobs_df, path=db_path)
    assert set(trends.keys()) == {'daily', 'weekly', 'monthly'}

    md = svc.job_market_demand(jobs_df)
    assert md['total_records'] == len(jobs_df)
    assert not md['roles'].empty and not md['skills'].empty and not md['skill_pairs'].empty
    assert not md['salary_by_role'].empty

    la = svc.location_analytics(jobs_df, max_experience=5.0)
    assert not la['city_summary'].empty and not la['state_summary'].empty

    ci = svc.company_intelligence(jobs_df)
    assert not ci['summary'].empty and not ci['roles'].empty

    ua = svc.registered_user_analytics(path=db_path)
    assert ua['total_users'] == 1
    assert 'password_hash' not in ua['users_table'].columns

    am = svc.activity_monitoring(search='demo_seeker', path=db_path)
    assert len(am['summary']) == 1
    assert am['summary'].iloc[0]['job_searches'] == 1

    cmp_data = svc.interests_vs_market(jobs_df, path=db_path)
    assert cmp_data['registered_users_count'] == 1
    assert cmp_data['market_records_count'] == len(jobs_df)
    assert not cmp_data['skills_comparison'].empty

    # Dataset validation & safe staging do not modify job_records
    before_count = len(load(db_path))
    val = svc.validate_uploaded_dataset(raw)
    assert val['quality']['duplicates'] == 5
    imp_id = repo.record_dataset_import(None, 'raw.csv', 'csv', len(raw), len(val['cleaned']),
                                        val['quality']['missing'], val['quality']['duplicates'],
                                        val['quality']['invalid'], val['quality']['completeness'],
                                        'staged_separate', path=db_path)
    staged_rows = val['cleaned'].copy()
    staged_rows['source_label'] = DEMO_DATA
    repo.stage_imported_jobs(imp_id, staged_rows.to_dict('records'), path=db_path)
    assert len(load(db_path)) == before_count
    assert len(repo.list_dataset_imports(path=db_path)) == 1

    # Exports
    xl = build_admin_excel({'KPIs': pd.DataFrame([kpis]), 'Roles': md['roles']})
    assert xl[:2] == b'PK'
    pdf = build_admin_pdf('Admin Test Report', kpis, [('Roles', md['roles'])])
    assert pdf.startswith(b'%PDF')

    health = svc.platform_health(path=db_path)
    assert health['database_size_mb'] >= 0


def test_new_pages_render_and_enforce_auth():
    # Logged-out users see only Account & Login with no sidebar navigation.
    app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=180).run()
    assert not app.exception
    assert [t.value for t in app.title] == ['Account & Login']
    assert len(app.sidebar.radio) == 0

    # Direct access to protected pages while logged out is also redirected to Login.
    ud = AppTest.from_file(str(ROOT / 'pages' / 'user_dashboard.py'), default_timeout=180).run()
    assert not ud.exception
    assert [t.value for t in ud.title] == ['Account & Login']

    sa = AppTest.from_file(str(ROOT / 'pages' / 'super_admin_dashboard.py'), default_timeout=180).run()
    assert not sa.exception
    assert [t.value for t in sa.title] == ['Account & Login']
