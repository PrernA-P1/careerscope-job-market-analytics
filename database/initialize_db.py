import sqlite3
from contextlib import closing
import numpy as np
import pandas as pd
from config import ROOT, RAW, PROCESSED, DB, SEED, SKILLS, EDUCATION, MODES, TYPES, COLUMNS
from utils.data_cleaning import clean

ROLES = {
    'Data Analyst': ['Python','SQL','Excel','Power BI','Statistics','Data Visualization'],
    'Business Analyst': ['SQL','Excel','Power BI','Statistics'],
    'Data Scientist': ['Python','Machine Learning','Statistics','R','SQL'],
    'Data Engineer': ['Python','SQL','Spark','AWS','Git'],
    'BI Developer': ['SQL','Power BI','Tableau','Excel'],
    'Product Analyst': ['SQL','Python','Statistics','Data Visualization'],
    'Cloud Developer': ['AWS','Java','Git','JavaScript'],
    'Analytics Manager': ['SQL','Python','Power BI','Statistics']}
COMPANIES = ['Aster Metrics','Cedar Labs','Meridian Data','Northstar Systems','Prism Analytics',
             'Harbor Digital','Summit Insights','VectorWorks','Nimbus Studio','Atlas Research']
CITIES = [('Mumbai','Maharashtra'),('Pune','Maharashtra'),('Bengaluru','Karnataka'),
          ('Hyderabad','Telangana'),('Delhi','Delhi'),('Chennai','Tamil Nadu'),('Ahmedabad','Gujarat')]

def generate(n=6200):
    rng = np.random.default_rng(SEED)
    rows = []
    for i in range(n):
        role = list(ROLES)[int(rng.integers(len(ROLES)))]
        city,state = CITIES[int(rng.integers(len(CITIES)))]
        exp = int(rng.choice([0,1,2,3,4,5,6,8,10]))
        skills = sorted(set(rng.choice(ROLES[role], size=min(len(ROLES[role]), int(rng.integers(2,5))), replace=False)) |
                        {str(rng.choice(SKILLS))})
        base = int(round((420000 + list(ROLES).index(role)*70000 + exp*85000)*rng.uniform(.8,1.2)/1000)*1000)
        date = pd.Timestamp('2024-01-01') + pd.Timedelta(days=int(rng.integers(0,1060)))
        rows.append([f'CS{i+1:06}', str(rng.choice(COMPANIES)), role,
                     f'Illustrative {role} role focused on reporting and analysis.',
                     str(rng.choice(['Technology','Banking','Retail','Healthcare','Consulting'])),
                     city,city,state,'India',base,int(base*rng.uniform(1.1,1.45)/1000)*1000,'INR',
                     exp, str(rng.choice(EDUCATION[1:4])), ', '.join(skills), str(rng.choice(TYPES)),
                     str(rng.choice(MODES)), date.strftime('%Y-%m-%d'),None,'Synthetic demonstration','Example'])
    raw = pd.DataFrame(rows, columns=COLUMNS)
    raw.loc[0:9,'education'] = None
    raw.loc[10:14,'min_salary'] = -1
    return pd.concat([raw,raw.iloc[20:25]], ignore_index=True)

def initialize():
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    raw = generate()
    raw.to_csv(RAW/'jobs_raw.csv', index=False)
    df = clean(raw)
    df.to_csv(PROCESSED/'jobs_clean.csv', index=False)
    write_db(df, DB)
    return len(df)

def write_db(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.building')
    if tmp.exists():
        tmp.unlink()
    with closing(sqlite3.connect(tmp)) as con, con:
        con.executescript((ROOT/'database/schema.sql').read_text(encoding='utf-8'))
        companies = {x:i+1 for i,x in enumerate(sorted(df.company.unique()))}
        locs = {x:i+1 for i,x in enumerate(sorted(set(zip(df.city,df.state,df.country))))}
        skills = {x:i+1 for i,x in enumerate(sorted({s.strip() for v in df.skills for s in v.split(',')}))}
        con.executemany('INSERT INTO companies VALUES (?,?)', [(v,k) for k,v in companies.items()])
        con.executemany('INSERT INTO locations VALUES (?,?,?,?)', [(v,*k) for k,v in locs.items()])
        con.executemany('INSERT INTO skills VALUES (?,?)', [(v,k) for k,v in skills.items()])
        con.executemany('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', [
            (r.job_id,companies[r.company],locs[(r.city,r.state,r.country)],r.job_title,r.description,
             r.industry,r.location,r.min_salary,r.max_salary,r.currency,r.experience,r.education,
             r.employment_type,r.work_mode,r.posting_date,None if pd.isna(r.application_url) else r.application_url,
             r.source,r.status) for r in df.itertuples()])
        con.executemany('INSERT INTO job_skills VALUES (?,?)', [
            (r.job_id,skills[s.strip()]) for r in df.itertuples() for s in set(r.skills.split(','))
            for s in [s.strip()]])
    tmp.replace(path)

if __name__ == '__main__':
    print('Initialized', initialize(), 'synthetic jobs')
