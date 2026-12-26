import json
import streamlit as st
from config import SKILLS, EDUCATION, MODES, TYPES
from pages.common import heading, options

def default_profile():
    return dict(name='',education='Bachelor',degree='',graduation_year=2025,level='Entry',
                experience=1.0,skills=['Python','SQL','Excel'],roles=['Data Analyst'],
                locations=['Bengaluru'],modes=['Hybrid'],salary=600000,employment='Full-time')

def current():
    if 'career_profile' not in st.session_state:
        st.session_state.career_profile=default_profile()
    return st.session_state.career_profile

def render(df, profile, dark):
    heading('PERSONAL WORKSPACE / PROFILE','My profile','Save preferences for matching during this session. Download a copy to keep it.')
    revision=st.session_state.get('profile_revision',0)
    p=current()
    key=lambda x:f'profile_{revision}_{x}'
    with st.form('profile_form_'+str(revision)):
        name=st.text_input('Full name (optional)',p['name'],key=key('name'))
        a,b=st.columns(2)
        education=a.selectbox('Education',EDUCATION,index=EDUCATION.index(p['education']),key=key('edu'))
        degree=b.text_input('Degree',p['degree'],key=key('degree'))
        year=a.number_input('Graduation year',min_value=1950,max_value=2100,value=int(p['graduation_year']),key=key('year'))
        levels=['Fresher','Entry','Mid','Senior']
        level=b.selectbox('Experience level',levels,index=levels.index(p['level']),key=key('level'))
        exp=a.number_input('Years of experience',min_value=0.0,max_value=60.0,value=float(p['experience']),step=.5,key=key('exp'))
        salary=b.number_input('Expected annual salary (INR)',min_value=0,value=int(p['salary']),step=10000,key=key('salary'))
        choices=sorted(set(SKILLS+p['skills']))
        skills=st.multiselect('Current skills',choices,default=p['skills'],key=key('skills'))
        extra=st.text_input('Add skills separated by commas',key=key('extra'))
        roles=st.multiselect('Preferred roles',options(df,'job_title'),default=p['roles'],key=key('roles'))
        locations=st.multiselect('Preferred cities',options(df,'city'),default=p['locations'],key=key('loc'))
        modes=st.multiselect('Preferred work modes',MODES,default=p['modes'],key=key('mode'))
        employment=st.selectbox('Employment type',TYPES,index=TYPES.index(p['employment']),key=key('type'))
        saved=st.form_submit_button('Save profile',type='primary')
    if saved:
        updated_prof=dict(name=name,education=education,degree=degree,graduation_year=year,
            level=level,experience=exp,skills=sorted(set(skills+[s.strip() for s in extra.split(',') if s.strip()])),
            roles=roles,locations=locations,modes=modes,salary=salary,employment=employment)
        st.session_state.career_profile=updated_prof
        from auth.auth_service import get_current_user
        user = get_current_user()
        if user:
            from database import platform_repo as repo
            from utils.activity_logger import log_activity
            repo.save_profile(user['user_id'], updated_prof)
            log_activity(user['user_id'], 'profile_update', 'My Profile', {'skills_count': len(updated_prof['skills'])})
        st.session_state.profile_revision=revision+1
        st.rerun()
    if st.button('Reset profile'):
        st.session_state.career_profile=default_profile()
        st.session_state.profile_revision=revision+1
        st.rerun()
    st.download_button('Download saved profile JSON',json.dumps(current(),indent=2),'career_profile.json','application/json')
    st.subheader('Resume skill suggestions')
    st.caption('Optional PDF, DOCX or TXT. Text is processed in memory for this session. Review suggestions before adding them.')
    resume = st.file_uploader('Choose resume', type=['pdf','docx','txt'], key='resume_upload')
    if resume is not None:
        from utils.resume_reader import extract_skills
        try:
            suggestions = extract_skills(resume.getvalue(), resume.name)
        except Exception:
            st.warning('Could not read this file. Try a text-based PDF, DOCX or TXT file under 5 MB.')
        else:
            chosen = st.multiselect('Skills to add', suggestions, default=suggestions, key='resume_skills')
            if not suggestions:
                st.info('No supported skills found. Scanned PDFs may need manual entry.')
            if st.button('Add selected skills to profile', disabled=not chosen):
                st.session_state.career_profile = dict(current(), skills=sorted(set(current()['skills']) | set(chosen)))
                st.session_state.profile_revision = revision + 1
                st.rerun()


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('My Profile')
