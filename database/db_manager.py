import sqlite3
from contextlib import closing
import pandas as pd
from config import DB

def query(sql, path=DB, limit=10000):
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)) as con:
        con.execute('PRAGMA query_only=ON')
        cur = con.execute(sql)
        if not cur.description:
            raise ValueError('Query must return a table.')
        rows = cur.fetchall() if limit is None else cur.fetchmany(limit)
        return pd.DataFrame(rows, columns=[x[0] for x in cur.description])

def load(path=DB):
    """Load the complete CareerScope job-market view for analysis."""
    return query('SELECT * FROM job_records', path=path, limit=None)
