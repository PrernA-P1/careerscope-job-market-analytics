import pandas as pd
from config import ROOT, DATA, DB, RAW, PROCESSED, COLUMNS, COLS
from database.initialize_db import generate

def test_config_matches_job_schema():
    assert RAW == DATA / 'raw'
    assert PROCESSED == DATA / 'processed'
    assert DB == DATA / 'careerscope.sqlite3'
    assert COLS == COLUMNS
    assert list(generate(20).columns) == COLUMNS
    assert list(pd.read_csv(PROCESSED / 'jobs_clean.csv', nrows=0).columns) == COLUMNS
