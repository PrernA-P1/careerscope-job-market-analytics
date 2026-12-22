import sqlite3
from contextlib import closing
import pandas as pd
from config import DB

def load_records(path=DB):
    with closing(sqlite3.connect(path)) as con:
        return pd.read_sql_query('SELECT * FROM salary_records', con)

def run_example(query, path=DB):
    # The UI supplies queries from the bundled analytics catalog.
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as con:
        return pd.read_sql_query(query, con)
