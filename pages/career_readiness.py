import streamlit as st
from analysis.readiness import readiness
from pages.common import heading, cards, options, table
import pandas as pd

def render(df, profile, dark):
    heading('PERSONAL WORKSPACE / READINESS', 'Career Readiness Index',
            'An illustrative comparison with the selected synthetic role sample.')
    role = st.selectbox('Target role', options(df, 'job_title'))
    result = readiness(df[df.job_title == role], profile)
    if result is None:
        st.info('No sample postings for this role.')
        return
    cards([('Readiness index', f"{result['index']:.1f}/100"),
           ('Skill coverage', f"{result['skill_coverage']:.1%}"),
           ('Experience coverage', f"{result['experience_coverage']:.1%}"),
           ('Sample postings', str(result['postings']))])
    st.caption('Index = 70 × frequency-weighted skill coverage + 30 × experience coverage. '
               'Experience is capped at the sample median requirement. This is not a hiring prediction.')
    if st.button('Save snapshot to this session'):
        history = st.session_state.setdefault('readiness_history', [])
        history.append(dict(role=role, **result))
        from auth.auth_service import get_current_user
        user = get_current_user()
        if user:
            from database import platform_repo as repo
            from utils.activity_logger import log_activity
            repo.add_analysis_history(user['user_id'], 'readiness', role, result, score=result['index'])
            log_activity(user['user_id'], 'readiness_check', 'Career Readiness Index', {'role': role, 'index': result['index']})
            st.success('Snapshot also saved to your account history.')
    if st.session_state.get('readiness_history'):
        st.subheader('Session snapshots')
        table(pd.DataFrame(st.session_state.readiness_history))
        if st.button('Clear snapshots'):
            st.session_state.readiness_history = []
            st.rerun()

if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Career Readiness Index')
