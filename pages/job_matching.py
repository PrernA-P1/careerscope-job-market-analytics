import streamlit as st
from analysis.matching_engine import match_jobs, WEIGHTS
from analysis.salary_analysis import inr
from pages.common import heading, cards, table, money_column
from utils.source_labels import attach_source_labels

def render(df, profile, dark):
    heading('PERSONAL WORKSPACE / MATCHES','Personal job matching','Scores compare your saved profile with synthetic sample postings.')
    with st.expander('How scores work'):
        st.write('Each component contributes up to its weight. Skill coverage and experience are proportional. Education, role, city and mode use the selected requirements. Salary compares your expectation with the maximum offered. Unspecified preferences or missing salary receive half credit.')
        table(__import__('pandas').DataFrame(list(WEIGHTS.items()),columns=['Component','Points']))
    data=match_jobs(attach_source_labels(df),profile)
    sort=st.selectbox('Sort by',['Highest match','Highest salary','Newest posting','Location','Company'])
    col,ascending={'Highest match':('match_score',False),'Highest salary':('max_salary',False),
        'Newest posting':('posting_date',False),'Location':('city',True),'Company':('company',True)}[sort]
    data=data.sort_values(col,ascending=ascending)
    cards([('Best score',f"{data.match_score.max():.1f}%"),('Postings',f'{len(data):,}')])
    table(money_column(data[['job_title','company','city','min_salary','max_salary','match_score','source_label','matching_skills','missing_skills']].head(100)))
    job=st.selectbox('Inspect a posting',data.job_id.head(100).tolist())
    row=data[data.job_id==job].iloc[0]
    st.write(f"**{row.job_title} · {row.company}**")
    st.caption(f"{row.source_label} · {row.source} · {row.posting_date} · {row.city} · No application link for synthetic records")
    table(__import__('pandas').DataFrame([(k.replace('score_',''),row[k]) for k in row.index if k.startswith('score_')],
                                        columns=['Component','Points earned']))
    from auth.auth_service import get_current_user
    user = get_current_user()
    if user:
        from database import platform_repo as repo
        from utils.activity_logger import log_activity
        c1, c2 = st.columns(2)
        if c1.button('Save this job to my account', key='jm_save_job'):
            ok = repo.save_job_for_user(
                user['user_id'], f"db:{row.job_id}", str(row.job_title), str(row.company),
                location=str(row.city), salary_display=f"{inr(row.min_salary)} - {inr(row.max_salary)}",
                source_label=str(row.source_label), job_id=str(row.job_id), posting_date=str(row.posting_date),
            )
            log_activity(user['user_id'], 'job_saved', 'Personal Job Matching', {'job_id': str(row.job_id)})
            st.success('Saved to your account.' if ok else 'Already saved.')
        if c2.button('Log match view', key='jm_log_view'):
            log_activity(user['user_id'], 'job_match_viewed', 'Personal Job Matching', {'job_id': str(row.job_id), 'score': float(row.match_score)})
            st.info('Match view logged.')


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Personal Job Matching')
