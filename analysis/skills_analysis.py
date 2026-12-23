from analysis.matching_engine import split_skills

def skill_rows(df):
    out = df.assign(skill=df.skills.map(lambda x:[s.strip() for s in x.split(',') if s.strip()])).explode('skill')
    return out[out.skill.notna()]

def demand(df, group=None):
    cols = ['skill'] if group is None else [group,'skill']
    return (skill_rows(df).assign(mid_salary=lambda x:(x.min_salary+x.max_salary)/2)
            .groupby(cols).agg(postings=('job_id','nunique'), average_salary=('mid_salary','mean'))
            .reset_index().sort_values('postings', ascending=False))
