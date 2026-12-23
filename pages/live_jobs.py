import streamlit as st
from integrations.job_api import fetch_remotive, search_live
from pages.common import heading

@st.cache_data(ttl=21600, show_spinner=False)
def cached_feed():
    return fetch_remotive()

def render(df, profile, dark):
    heading('EXTERNAL SOURCE / REMOTE','Live job search','Remote listings from Remotive, separate from the synthetic database.')
    st.caption('Remotive publishes listings with a delay of about 24 hours. Feed refreshes at most every six hours per running app.')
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
    st.caption('Retrieved from Remotive · '+feed['fetched_at'])
    jobs=search_live(feed['jobs'],role,location)
    st.write(f'{len(jobs)} matching listings')
    for j in jobs[:50]:
        with st.expander(f"{j.get('title','')} · {j.get('company_name','')}"):
            st.write(j.get('candidate_required_location') or 'Location not specified')
            st.write('Salary: '+(j.get('salary') or 'Not provided'))
            st.caption('Remotive · '+str(j.get('publication_date') or 'Date not provided'))
            st.write((j.get('description') or '')[:1800], unsafe_allow_html=False)
            if j.get('url','').startswith('https://'):
                st.link_button('View original on Remotive',j['url'])
    st.caption('Showing up to 50 results. Narrow the search to see other listings.')


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Live Job Search')
