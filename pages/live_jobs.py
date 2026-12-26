import streamlit as st
from integrations.job_api import fetch_remotive, search_live
from pages.common import heading
from utils.source_labels import EXTERNAL_REMOTIVE

@st.cache_data(ttl=21600, show_spinner=False)
def cached_feed():
    return fetch_remotive()

def render(df, profile, dark):
    heading('EXTERNAL SOURCE / REMOTE','Live job search','Remote listings from Remotive, separate from the synthetic database.')
    st.caption(f'Source label: **{EXTERNAL_REMOTIVE}** · Remotive publishes listings with a delay of about 24 hours. Feed refreshes at most every six hours per running app.')
    role=st.text_input('Search job title')
    location=st.text_input('Search eligible location')
    if st.button('Load / refresh Remotive feed',type='primary'):
        try:
            with st.spinner('Loading Remotive'):
                st.session_state.live_feed=cached_feed()
        except Exception as exc:
            st.error(f'Remotive could not be reached: {exc}')
    if 'live_feed' not in st.session_state:
        st.info('Load the feed to search current Remotive listings. Internet access is required.')
        return
    feed=st.session_state.live_feed
    st.caption(f'{EXTERNAL_REMOTIVE} · Retrieved '+feed['fetched_at'])
    jobs=search_live(feed['jobs'],role,location)
    from auth.auth_service import get_current_user
    user = get_current_user()
    if user and (role or location):
        from utils.activity_logger import log_activity
        last_key = (role.strip().casefold(), location.strip().casefold())
        if st.session_state.get('_last_remotive_search') != last_key:
            log_activity(user['user_id'], 'job_search', 'Live Job Search', {'role': role[:60], 'location': location[:60], 'results': len(jobs)})
            st.session_state['_last_remotive_search'] = last_key
    st.write(f'{len(jobs)} matching listings')
    for idx, j in enumerate(jobs[:50]):
        with st.expander(f"{j.get('title','')} · {j.get('company_name','')} [{EXTERNAL_REMOTIVE}]"):
            st.write(j.get('candidate_required_location') or 'Location not specified')
            st.write('Salary: '+(j.get('salary') or 'Not provided'))
            st.caption(f'{EXTERNAL_REMOTIVE} · '+str(j.get('publication_date') or 'Date not provided'))
            st.write((j.get('description') or '')[:1800], unsafe_allow_html=False)
            if j.get('url','').startswith('https://'):
                st.link_button('View original on Remotive',j['url'])
            if user and st.button('Save job', key=f"save_remotive_{j.get('id', idx)}"):
                from database import platform_repo as repo
                from utils.activity_logger import log_activity
                ok = repo.save_job_for_user(
                    user['user_id'], f"remotive:{j.get('id', idx)}", str(j.get('title','')),
                    str(j.get('company_name','')), location=str(j.get('candidate_required_location') or ''),
                    salary_display=str(j.get('salary') or 'Not provided'), source_label=EXTERNAL_REMOTIVE,
                    job_id=str(j.get('id', idx)), application_url=j.get('url') if str(j.get('url','')).startswith('https://') else None,
                    posting_date=str(j.get('publication_date') or ''),
                )
                log_activity(user['user_id'], 'job_saved', 'Live Job Search', {'source_label': EXTERNAL_REMOTIVE})
                st.success('Saved to your account.' if ok else 'Already saved.')
    st.caption('Showing up to 50 results. Narrow the search to see other listings.')


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Live Job Search')
