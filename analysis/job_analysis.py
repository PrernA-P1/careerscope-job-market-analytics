import pandas as pd

def summarize(df, group):
    return (df.assign(mid_salary=(df.min_salary+df.max_salary)/2,
                      remote=df.work_mode.eq('Remote').astype(int))
            .groupby(group, dropna=False).agg(postings=('job_id','nunique'),
                average_salary=('mid_salary','mean'), remote_pct=('remote',lambda x:100*x.mean()),
                companies=('company','nunique')).reset_index())

def filter_jobs(df, filters=None, skills=(), min_salary=0, max_salary=None, start=None, end=None):
    out = df.copy()
    for col,values in (filters or {}).items():
        if values:
            out = out[out[col].isin(values)]
    if skills:
        from analysis.matching_engine import split_skills
        wanted = split_skills(skills)
        out = out[out.skills.map(lambda v: wanted <= split_skills(v))]
    if min_salary:
        out = out[out.max_salary.ge(min_salary)]
    if max_salary is not None:
        out = out[out.min_salary.le(max_salary)]
    if start:
        out = out[out.posting_date.ge(str(start))]
    if end:
        out = out[out.posting_date.le(str(end))]
    return out
