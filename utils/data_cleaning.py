import pandas as pd
from config import COLS

def normalize(df):
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(' ', '_') for c in df.columns]
    if df.columns.duplicated().any():
        raise ValueError('Duplicate column names after normalization.')
    return df

def quality(df):
    df = normalize(df)
    invalid = pd.Series(False, index=df.index)
    for col in ['min_salary','max_salary','experience']:
        if col in df:
            n = pd.to_numeric(df[col], errors='coerce')
            invalid |= (df[col].notna() & n.isna()) | n.lt(0)
    if {'min_salary','max_salary'} <= set(df):
        invalid |= pd.to_numeric(df.min_salary, errors='coerce').gt(pd.to_numeric(df.max_salary, errors='coerce'))
    if 'posting_date' in df:
        invalid |= df.posting_date.notna() & pd.to_datetime(df.posting_date, errors='coerce', format='mixed').isna()
    missing = int(df.isna().sum().sum())
    return dict(records=len(df), missing=missing, duplicates=int(df.duplicated().sum()),
                invalid=int(invalid.sum()), completeness=100*(1-missing/df.size) if df.size else 0)

def clean(df):
    df = normalize(df)
    absent = set(COLS)-set(df)
    if absent:
        raise ValueError('Missing columns: ' + ', '.join(sorted(absent)))
    df = df[COLS].copy()
    invalid_numeric = pd.Series(False, index=df.index)
    for col in ['min_salary','max_salary','experience']:
        parsed = pd.to_numeric(df[col], errors='coerce')
        invalid_numeric |= df[col].notna() & parsed.isna()
    df = df[~invalid_numeric].copy()
    for col in set(COLS)-{'min_salary','max_salary','experience'}:
        df[col] = df[col].astype('string').str.strip().replace('', pd.NA)
    for col in ['min_salary','max_salary','experience']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    dates = pd.to_datetime(df.posting_date, errors='coerce', format='mixed')
    df['posting_date'] = dates.dt.strftime('%Y-%m-%d')
    required = [c for c in COLS if c not in ['min_salary','max_salary','application_url']]
    df = df.dropna(subset=required).drop_duplicates('job_id')
    df = df[(df.experience >= 0) & (df.min_salary.isna() | df.min_salary.ge(0))
            & (df.max_salary.isna() | df.max_salary.ge(0))
            & (df.min_salary.isna() | df.max_salary.isna() | df.min_salary.le(df.max_salary))]
    return df.reset_index(drop=True)
