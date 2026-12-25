from io import BytesIO
import sqlite3
import pandas as pd
import pytest
from database.initialize_db import generate, write_db
from database.db_manager import query, load
from analysis.matching_engine import score_job, match_jobs, skill_gap
from analysis.job_analysis import filter_jobs, summarize
from analysis.forecast import forecast
from utils.data_cleaning import clean, quality
from utils.excel_handler import workbook, read_file
from utils.report_generator import report_tables, pdf_report
from pages.profile import default_profile
from sql_queries.catalog import QUERIES

@pytest.fixture(scope='module')
def records():
    return clean(generate(400))

@pytest.fixture(scope='module')
def db(tmp_path_factory,records):
    path=tmp_path_factory.mktemp('db')/'test.sqlite3'
    write_db(records,path)
    return path

def test_cleaning():
    raw=generate(400)
    assert quality(raw)['duplicates']==5
    assert quality(raw)['invalid']==5
    df=clean(raw)
    assert len(df)==385 and df.job_id.is_unique
    assert df.application_url.isna().all()
    with pytest.raises(ValueError):
        clean(pd.DataFrame({'bad':[1]}))

def test_matching(records):
    p=default_profile()
    job=records.iloc[0].to_dict()
    job.update(skills='Python, SQL',experience=1,education='Bachelor',job_title='Data Analyst',
               city='Bengaluru',work_mode='Hybrid',max_salary=700000,currency='INR')
    score=score_job(job,p)
    assert score['match_score']==100
    assert score_job(job,dict(p,skills=[]))['match_score']==60
    gap=skill_gap(pd.DataFrame({'skills':['Python, SQL','SQL, Excel']}),['Python'])
    assert gap.loc[gap.skill=='SQL','postings'].iloc[0]==2
    assert match_jobs(records,p).match_score.between(0,100).all()

def test_filters_and_summary(records):
    city=records.city.iloc[0]
    subset=filter_jobs(records,{'city':[city]},'SQL')
    assert set(subset.city)=={city}
    assert summarize(records,'company').postings.sum()==len(records)

def test_database(db,records):
    assert len(query('SELECT * FROM job_records',db))==len(records)
    loaded=load(db)
    assert len(loaded)==len(records)
    assert list(loaded.columns)==list(records.columns)
    for sql in QUERIES.values():
        assert not query(sql,db).empty
    with pytest.raises(sqlite3.Error):
        query('DELETE FROM jobs',db)

def test_exports(records):
    data=workbook({'Jobs':records})
    stream=BytesIO(data); stream.name='jobs.xlsx'
    assert len(read_file(stream))==len(records)
    tables=report_tables(records,default_profile())
    assert pdf_report(tables).startswith(b'%PDF')

def test_forecast(records):
    history,future,mae=forecast(records)
    assert len(future)==3 and mae>=0
