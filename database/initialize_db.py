"""Generate a deterministic fictional dataset and initialize SQLite."""
import sqlite3
from contextlib import closing
import numpy as np
import pandas as pd
from config import DB, RAW, PROCESSED, ROOT, SEED, SKILLS, COLUMNS
from utils.data_cleaning import clean_dataset

ROLE_DATA = [
    ('Data Analyst', 'Analytics', 650000), ('Senior Data Analyst', 'Analytics', 1250000),
    ('Business Analyst', 'Operations', 750000), ('Data Engineer', 'Engineering', 1100000),
    ('Analytics Manager', 'Analytics', 1750000), ('BI Developer', 'Technology', 850000),
    ('Product Analyst', 'Product', 950000), ('Financial Analyst', 'Finance', 800000)]
COMPANIES = ['Aster Labs', 'Meridian Systems', 'Northstar Analytics', 'Cobalt Digital',
             'Evergreen Data', 'Summit Technologies', 'Atlas Metrics', 'Harbor Insights',
             'Cedar Solutions', 'VectorWorks India', 'Nimbus Analytics', 'Prism Consulting']
LOCATIONS = ['Bengaluru', 'Mumbai', 'Hyderabad', 'Pune', 'Chennai', 'Delhi NCR']
INDUSTRIES = ['Technology', 'Banking', 'Consulting', 'Retail', 'Healthcare']

def generate_raw(n=6400):
    rng = np.random.default_rng(SEED)
    rows = []
    for i in range(n):
        role, dept, baseline = ROLE_DATA[int(rng.integers(len(ROLE_DATA)))]
        exp = round(float(rng.uniform(0, 18)), 1)
        company_index = int(rng.integers(len(COMPANIES)))
        year = int(rng.integers(2021, 2027))
        salary = round(baseline * (0.70 + exp * .055) * (0.88 + company_index * .025)
                       * (1.035 ** (year - 2021)) * rng.lognormal(0, .19) / 1000) * 1000
        bonus = round(salary * float(rng.uniform(.03, .20)) / 1000) * 1000
        skills = sorted(rng.choice(SKILLS, size=int(rng.integers(1, 5)), replace=False).tolist())
        rows.append([f'EMP{i+1:06}', COMPANIES[company_index], role, dept,
                     rng.choice(INDUSTRIES), 'India', rng.choice(LOCATIONS), exp,
                     rng.choice(['Bachelor', 'Master', 'Doctorate']), ', '.join(skills),
                     rng.choice(['Full-time', 'Contract'], p=[.92, .08]), salary, bonus,
                     salary + bonus, 'INR', year])
    df = pd.DataFrame(rows, columns=COLUMNS)
    df.loc[0:14, 'education'] = None
    df.loc[15:24, 'base_salary'] = -1
    df['experience_years'] = df.experience_years.astype(object)
    df.loc[25:29, 'experience_years'] = 'unknown'
    return pd.concat([df, df.iloc[40:50]], ignore_index=True)

def write_database(df, path=DB):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Initialize a new database in a temporary file before replacing the generated database.
    tmp = path.with_suffix('.building')
    if tmp.exists():
        tmp.unlink()
    with closing(sqlite3.connect(tmp)) as con, con:
        con.executescript((ROOT / 'database/schema.sql').read_text())
        companies = {v: i+1 for i, v in enumerate(sorted(df.company.unique()))}
        roles = {v: i+1 for i, v in enumerate(sorted(set(zip(df.job_title, df.department))))}
        locations = {v: i+1 for i, v in enumerate(sorted(set(zip(df.country, df.city))))}
        skills = {v: i+1 for i, v in enumerate(sorted({s.strip() for x in df.skills for s in x.split(',') if s.strip()}))}
        con.executemany('INSERT INTO companies VALUES (?,?)', [(i, v) for v, i in companies.items()])
        con.executemany('INSERT INTO roles VALUES (?,?,?)', [(i, *v) for v, i in roles.items()])
        con.executemany('INSERT INTO locations VALUES (?,?,?)', [(i, *v) for v, i in locations.items()])
        con.executemany('INSERT INTO skills VALUES (?,?)', [(i, v) for v, i in skills.items()])
        con.executemany('INSERT INTO employees VALUES (?,?,?,?,?,?,?,?,?,?,?,?)', [
            (r.employee_id, companies[r.company], roles[(r.job_title, r.department)],
             locations[(r.country, r.city)], r.industry, r.experience_years, r.education,
             r.employment_type, r.base_salary, r.annual_bonus, r.currency, r.year)
            for r in df.itertuples()])
        con.executemany('INSERT INTO employee_skills VALUES (?,?)', [
            (r.employee_id, skills[s.strip()]) for r in df.itertuples()
            for s in r.skills.split(',') if s.strip()])
    tmp.replace(path)

def initialize():
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    raw = generate_raw()
    raw.to_csv(RAW / 'synthetic_salary_raw.csv', index=False)
    clean = clean_dataset(raw)
    clean.to_csv(PROCESSED / 'synthetic_salary_clean.csv', index=False)
    write_database(clean)
    return len(clean)

if __name__ == '__main__':
    print(f'Initialized {initialize()} cleaned synthetic records.')
