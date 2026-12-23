import streamlit as st
from analysis.matching_engine import match_jobs, WEIGHTS
from pages.common import heading, cards, table, money_column

def render(df, profile, dark):
    heading('PERSONAL WORKSPACE / MATCHES','Personal job matching','Scores compare your saved profile with synthetic sample postings.')
    with st.expander('How scores work'):
        st.write('Each component contributes up to its weight. Skill coverage and experience are proportional. Education, role, city and mode use the selected requirements. Salary compares your expectation with the maximum offered. Unspecified preferences or missing salary receive half credit.')
        table(__import__('pandas').DataFrame(list(WEIGHTS.items()),columns=['Component','Points']))
    data=match_jobs(df,profile)
    sort=st.selectbox('Sort by',['Highest match','Highest salary','Newest posting','Location','Company'])
    col,ascending={'Highest match':('match_score',False),'Highest salary':('max_salary',False),
        'Newest posting':('posting_date',False),'Location':('city',True),'Company':('company',True)}[sort]
    data=data.sort_values(col,ascending=ascending)
    cards([('Best score',f"{data.match_score.max():.1f}%"),('Postings',f'{len(data):,}')])
    table(money_column(data[['job_title','company','city','min_salary','max_salary','match_score','matching_skills','missing_skills']].head(100)))
    job=st.selectbox('Inspect a posting',data.job_id.head(100).tolist())
    row=data[data.job_id==job].iloc[0]
    st.write(f"**{row.job_title} · {row.company}**")
    st.caption(f"{row.source} · {row.posting_date} · {row.city} · No application link for synthetic records")
    table(__import__('pandas').DataFrame([(k.replace('score_',''),row[k]) for k in row.index if k.startswith('score_')],
                                        columns=['Component','Points earned']))


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Personal Job Matching')
