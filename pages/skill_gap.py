import streamlit as st
from analysis.matching_engine import skill_gap
from pages.common import heading, cards, options, table, plot
from visualizations.charts import bar

def render(df, profile, dark):
    heading('PERSONAL WORKSPACE / SKILLS','Skill gap analyser','Compare your skills with postings for a target role.')
    role=st.selectbox('Target role',options(df,'job_title'))
    skills=st.multiselect('Your skills',sorted(set(df.skills.str.split(', ').explode())|set(profile['skills'])),
                          default=profile['skills'])
    extra=st.text_input('Add more skills, comma separated')
    skills=skills+[s.strip() for s in extra.split(',') if s.strip()]
    data=df[df.job_title==role]
    gap=skill_gap(data,skills)
    matched=gap.status.eq('Matched').sum()
    cards([('Skill coverage',f'{matched/len(gap):.1%}' if len(gap) else 'N/A'),
           ('Matched skills',str(matched)),('Missing skills',str(len(gap)-matched)),('Role postings',str(len(data)))])
    plot(bar(gap,'postings','skill',dark,'status'))
    table(gap)
    missing=set(gap.loc[gap.status=='Missing','skill'].str.casefold())
    if missing:
        from analysis.matching_engine import split_skills
        relevant=data[data.skills.map(lambda x:bool(split_skills(x)&missing))]
        st.subheader('Companies requesting missing skills')
        table(relevant.groupby('company').size().reset_index(name='postings').sort_values('postings',ascending=False))
        table(relevant.groupby('city').size().reset_index(name='postings').sort_values('postings',ascending=False))
    st.caption('Coverage measures the union of skills in the role sample. It does not guarantee employment.')
    from auth.auth_service import get_current_user
    user = get_current_user()
    if user and st.button('Save skill gap analysis to account', key='sg_save_btn'):
        from database import platform_repo as repo
        from utils.activity_logger import log_activity
        cov = round(100.0 * matched / len(gap), 1) if len(gap) else 0.0
        repo.add_analysis_history(user['user_id'], 'skill_gap', role,
                                  {'matched': int(matched), 'missing': int(len(gap) - matched)}, score=cov)
        log_activity(user['user_id'], 'skill_gap', 'Skill Gap Analyser', {'role': role, 'coverage_pct': cov})
        st.success('Skill gap analysis saved to your account history.')



if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Skill Gap Analyser')
