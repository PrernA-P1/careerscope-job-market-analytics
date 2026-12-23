import pandas as pd
from config import EDUCATION

WEIGHTS = {'skills':40, 'experience':15, 'education':10, 'role':15,
           'location':10, 'work_mode':5, 'salary':5}

def split_skills(value):
    if isinstance(value, str):
        return {s.strip().casefold() for s in value.split(',') if s.strip()}
    return {str(s).strip().casefold() for s in value if str(s).strip()}

def score_job(job, profile):
    required = split_skills(job['skills'])
    owned = split_skills(profile.get('skills', []))
    matched = required & owned
    exp = float(job['experience'])
    edu = job['education']
    roles = {x.casefold() for x in profile.get('roles', [])}
    cities = {x.casefold() for x in profile.get('locations', [])}
    modes = profile.get('modes', [])
    salary = profile.get('salary', 0)
    components = {
        'skills': len(matched)/len(required) if required else .5,
        'experience': min(1, float(profile.get('experience',0))/exp) if exp else 1,
        'education': (float(EDUCATION.index(profile['education']) >= EDUCATION.index(edu))
                      if profile.get('education') in EDUCATION and edu in EDUCATION else .5),
        'role': float(str(job['job_title']).casefold() in roles) if roles else .5,
        'location': float(str(job['city']).casefold() in cities) if cities else .5,
        'work_mode': float(job['work_mode'] in modes) if modes else .5,
        'salary': (.5 if not salary or pd.isna(job['max_salary']) or job['currency'] != 'INR'
                   else float(salary <= job['max_salary']))}
    return {'match_score':round(sum(WEIGHTS[k]*v for k,v in components.items()), 1),
            'matching_skills':', '.join(sorted(matched)), 'missing_skills':', '.join(sorted(required-owned)),
            **{f'score_{k}':round(WEIGHTS[k]*v,1) for k,v in components.items()}}

def match_jobs(df, profile):
    if df.empty:
        return df.assign(match_score=pd.Series(dtype=float),matching_skills='',missing_skills='')
    details = pd.DataFrame([score_job(r, profile) for r in df.to_dict('records')], index=df.index)
    return pd.concat([df, details], axis=1)

def skill_gap(df, skills):
    owned = split_skills(skills)
    counts = {}
    for value in df.skills:
        for s in split_skills(value):
            counts[s] = counts.get(s,0)+1
    total = sum(counts.values())
    rows = [{'skill':s.title() if s not in ['sql','aws','power bi'] else {'sql':'SQL','aws':'AWS','power bi':'Power BI'}[s],
             'postings':n, 'status':'Matched' if s in owned else 'Missing'} for s,n in counts.items()]
    return pd.DataFrame(rows, columns=['skill','postings','status']).sort_values('postings', ascending=False)
