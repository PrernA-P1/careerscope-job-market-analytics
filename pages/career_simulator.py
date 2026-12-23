import streamlit as st
import pandas as pd
from analysis.matching_engine import match_jobs, skill_gap
from pages.common import heading, cards, options, table, plot, money_column
from visualizations.charts import bar

def render(df, profile, dark):
    heading('PERSONAL WORKSPACE / SCENARIOS','Career what-if simulator','Adjust a scenario without changing your saved profile.')
    role=st.selectbox('Target role',options(df,'job_title'))
    skills=st.multiselect('Scenario skills',sorted(set(df.skills.str.split(', ').explode())|set(profile['skills'])),
                          default=profile['skills'])
    exp=st.number_input('Experience in years',min_value=0.0,max_value=60.0,value=float(profile['experience']),step=.5)
    cities=st.multiselect('Locations',options(df,'city'),default=profile['locations'])
    modes=st.multiselect('Work modes',['Remote','Hybrid','On-site'],default=profile['modes'])
    salary=st.number_input('Expected salary (INR)',min_value=0,value=int(profile['salary']),step=50000)
    p=dict(profile,roles=[role],skills=skills,experience=exp,locations=cities,modes=modes,salary=salary)
    results=match_jobs(df[df.job_title==role],p)
    matches=results[results.match_score>=70]
    cards([('Matching postings',str(len(matches))),('Share of role',f'{len(matches)/len(results):.1%}' if len(results) else 'N/A'),
           ('Companies',str(matches.company.nunique())),('Mean max salary',
            __import__('analysis.salary_analysis',fromlist=['inr']).inr(matches.max_salary.mean()))])
    st.caption('Matching means a score of at least 70 out of 100.')
    gap=skill_gap(results,skills)
    plot(bar(gap,'postings','skill',dark,'status'))
    table(gap)
    if not matches.empty:
        table(matches.groupby('city').size().reset_index(name='matching_postings'))
        table(money_column(matches[['job_title','company','city','min_salary','max_salary','match_score']].nlargest(20,'match_score')))


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Career What-If Simulator')
