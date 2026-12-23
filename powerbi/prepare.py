import pandas as pd
from config import ROOT
from database.db_manager import load
from analysis.matching_engine import match_jobs
from pages.profile import default_profile

def prepare():
    df=load()
    target=ROOT/'powerbi/datasets'
    target.mkdir(parents=True,exist_ok=True)
    fact=df[['job_id','company','job_title','city','state','country','industry','min_salary','max_salary',
             'currency','experience','education','employment_type','work_mode','posting_date','source','status']].copy()
    for name,cols,key in [('dim_company',['company'],'company_key'),('dim_role',['job_title'],'role_key'),
                          ('dim_location',['city','state','country'],'location_key'),
                          ('dim_date',['posting_date'],'date_key')]:
        dim=fact[cols].drop_duplicates().sort_values(cols).reset_index(drop=True)
        dim.insert(0,key,range(1,len(dim)+1))
        dim.to_csv(target/(name+'.csv'),index=False)
        fact=fact.merge(dim,on=cols,validate='many_to_one').drop(columns=cols)
    fact.to_csv(target/'fact_jobs.csv',index=False)
    bridge=df[['job_id','skills']].assign(skill=df.skills.str.split(',')).explode('skill')
    bridge['skill']=bridge.skill.str.strip()
    dim=pd.DataFrame({'skill':sorted(bridge.skill.unique())})
    dim.insert(0,'skill_key',range(1,len(dim)+1))
    dim.to_csv(target/'dim_skill.csv',index=False)
    bridge.merge(dim,on='skill')[['job_id','skill_key']].to_csv(target/'bridge_job_skill.csv',index=False)
    scores=match_jobs(df,default_profile())
    scores[['job_id','match_score']].to_csv(target/'demo_profile_scores.csv',index=False)
    df.to_csv(target/'job_records.csv',index=False)
    return target

if __name__=='__main__':
    print(prepare())
