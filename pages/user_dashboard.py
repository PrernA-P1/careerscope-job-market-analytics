"""Authenticated personal User Dashboard for CareerScope job seekers."""
import pandas as pd
import streamlit as st
from auth.auth_service import get_session_token, require_user
from analysis.matching_engine import match_jobs, skill_gap
from analysis.readiness import readiness
from analysis.salary_analysis import inr
from config import EDUCATION, MODES, SKILLS, TYPES
from database import platform_repo as repo
from pages.common import cards, heading, money_column, options, plot, table
from utils.activity_logger import log_activity
from utils.resume_parser import parse_resume_bytes, store_resume_file
from utils.source_labels import attach_source_labels
from visualizations.charts import bar


def render(df, profile, dark):
    heading(
        'PERSONAL WORKSPACE / ACCOUNT',
        'My Account Dashboard',
        'Manage your personal profile, resumes, saved jobs, job matches, skill gaps, and readiness history.',
    )
    try:
        user = require_user(get_session_token())
    except PermissionError as exc:
        st.warning(str(exc))
        st.info('Open **Account & Login** from the sidebar to sign in or create a job-seeker account.')
        return

    uid = user['user_id']
    saved_profile = repo.get_profile(uid)
    resumes = repo.list_user_resumes(uid)
    saved_jobs = repo.list_saved_jobs(uid)
    history = repo.list_analysis_history(uid)

    cards([
        ('Account', user['username']),
        ('Profile Completion', f"{saved_profile.get('completion_pct', 0):.0f}%"),
        ('Saved Resumes', str(len(resumes))),
        ('Saved Jobs', str(len(saved_jobs))),
    ])

    tab_prof, tab_res, tab_match, tab_gap, tab_ready, tab_saved, tab_hist = st.tabs([
        'Profile & Preferences', 'Resumes', 'Job Matches', 'Skill Gap', 'Career Readiness', 'Saved Jobs', 'Analysis History',
    ])

    with tab_prof:
        st.subheader('Personal profile & career preferences')
        rev = st.session_state.get('acct_prof_rev', 0)
        with st.form(f'acct_profile_form_{uid}_{rev}'):
            full_name = st.text_input('Full name', saved_profile['name'])
            c1, c2 = st.columns(2)
            edu = c1.selectbox('Education', EDUCATION, index=EDUCATION.index(saved_profile['education']) if saved_profile['education'] in EDUCATION else 2)
            degree = c2.text_input('Degree', saved_profile['degree'])
            grad_year = c1.number_input('Graduation year', 1950, 2100, int(saved_profile['graduation_year']))
            levels = ['Fresher', 'Entry', 'Mid', 'Senior']
            level = c2.selectbox('Experience level', levels, index=levels.index(saved_profile['level']) if saved_profile['level'] in levels else 1)
            exp = c1.number_input('Years of experience', 0.0, 60.0, float(saved_profile['experience']), step=0.5)
            salary = c2.number_input('Expected annual salary (INR)', 0, value=int(saved_profile['salary']), step=10000)
            skill_choices = sorted(set(SKILLS) | set(saved_profile['skills']))
            skills = st.multiselect('Skills', skill_choices, default=saved_profile['skills'])
            extra_skills = st.text_input('Add extra skills (comma separated)')
            role_opts = options(df, 'job_title')
            roles = st.multiselect('Preferred job roles', sorted(set(role_opts) | set(saved_profile['roles'])), default=saved_profile['roles'])
            loc_opts = options(df, 'city')
            locs = st.multiselect('Preferred locations', sorted(set(loc_opts) | set(saved_profile['locations'])), default=saved_profile['locations'])
            modes = st.multiselect('Preferred work modes', MODES, default=[m for m in saved_profile['modes'] if m in MODES])
            emp = st.selectbox('Employment type', TYPES, index=TYPES.index(saved_profile['employment']) if saved_profile['employment'] in TYPES else 0)
            submitted = st.form_submit_button('Save personal profile', type='primary')
        if submitted:
            merged_skills = sorted(set(skills + [s.strip() for s in extra_skills.split(',') if s.strip()]))
            updated = repo.save_profile(uid, {
                'name': full_name, 'education': edu, 'degree': degree, 'graduation_year': int(grad_year),
                'level': level, 'experience': float(exp), 'salary': int(salary), 'skills': merged_skills,
                'roles': roles, 'locations': locs, 'modes': modes, 'employment': emp,
            })
            st.session_state.career_profile = {k: v for k, v in updated.items() if k not in ('completion_pct', 'updated_at')}
            st.session_state.acct_prof_rev = rev + 1
            st.session_state.profile_revision = st.session_state.get('profile_revision', 0) + 1
            log_activity(uid, 'profile_update', 'My Account Dashboard', {'skills_count': len(merged_skills), 'roles_count': len(roles)})
            st.success(f"Profile saved ({updated['completion_pct']:.0f}% complete).")
            st.rerun()

    with tab_res:
        st.subheader('Upload & manage your resumes')
        st.caption('Supports text-based PDF, DOCX, and TXT files up to 5 MB. Scanned PDFs require manual editing.')
        up = st.file_uploader('Upload resume', type=['pdf', 'docx', 'txt'], key=f'acct_resume_up_{uid}')
        if up is not None and st.button('Extract & save resume', type='primary'):
            try:
                content = up.getvalue()
                parsed = parse_resume_bytes(content, up.name, extra_skills=saved_profile['skills'])
                stored_name, ftype = store_resume_file(uid, content, up.name)
                repo.save_resume_record(uid, up.name, stored_name, ftype, len(content), parsed)
                log_activity(uid, 'resume_upload', 'Resume Manager', {'file_type': ftype, 'skills_found': len(parsed['skills'])})
                if parsed.get('warning'):
                    st.warning(parsed['warning'])
                st.success('Resume uploaded and structured sections extracted.')
                st.rerun()
            except Exception as exc:
                st.error(f'Could not process resume: {exc}')

        if not resumes:
            st.info('No resumes uploaded yet.')
        else:
            for r in resumes:
                with st.expander(f"{r['original_filename']} · Uploaded {r['uploaded_at']}", expanded=(r == resumes[0])):
                    with st.form(f"edit_resume_{uid}_{r['resume_id']}"):
                        r_edu = st.text_area('Education', r['education'], height=90)
                        r_exp = st.text_area('Experience', r['experience'], height=110)
                        r_proj = st.text_area('Projects', r['projects'], height=110)
                        r_cert = st.text_area('Certifications', r['certifications'], height=80)
                        r_skills_txt = st.text_input('Skills (comma separated)', ', '.join(r['skills']))
                        save_r = st.form_submit_button('Save extracted changes', type='primary')
                    if save_r:
                        skill_list = [s.strip() for s in r_skills_txt.split(',') if s.strip()]
                        if repo.update_resume_fields(uid, r['resume_id'], r_edu, r_exp, r_proj, r_cert, skill_list):
                            log_activity(uid, 'resume_edit', 'Resume Manager', {'resume_id': r['resume_id']})
                            st.success('Resume details updated.')
                            st.rerun()
                    c1, c2 = st.columns(2)
                    if c1.button('Sync resume skills to profile', key=f"sync_res_{r['resume_id']}"):
                        merged = sorted(set(saved_profile['skills']) | set(r['skills']))
                        updated = repo.save_profile(uid, dict(saved_profile, skills=merged))
                        st.session_state.career_profile = {k: v for k, v in updated.items() if k not in ('completion_pct', 'updated_at')}
                        log_activity(uid, 'profile_update', 'Resume Manager', {'action': 'sync_skills'})
                        st.success('Skills added to your profile.')
                        st.rerun()
                    if c2.button('Delete resume', key=f"del_res_{r['resume_id']}"):
                        repo.delete_user_resume(uid, r['resume_id'])
                        st.success('Resume deleted.')
                        st.rerun()

    with tab_match:
        st.subheader('Personalized job matches')
        labeled = attach_source_labels(df)
        matched = match_jobs(labeled, saved_profile).sort_values('match_score', ascending=False)
        cards([('Top Score', f"{matched.match_score.max():.1f}%" if not matched.empty else 'N/A'),
               ('Strong Matches (≥70)', str(int((matched.match_score >= 70).sum())))])
        if st.button('Save match snapshot to history', key='acct_save_match'):
            repo.add_analysis_history(
                uid, 'job_match', ', '.join(saved_profile['roles']) or 'All Roles',
                {'top_score': float(matched.match_score.max()) if not matched.empty else 0.0,
                 'matches_70_plus': int((matched.match_score >= 70).sum())},
                score=float(matched.match_score.max()) if not matched.empty else None,
            )
            log_activity(uid, 'job_match_generated', 'My Account Dashboard', {'top_score': float(matched.match_score.max()) if not matched.empty else 0.0})
            st.success('Match snapshot saved to your history.')
        view_cols = ['job_id', 'job_title', 'company', 'city', 'min_salary', 'max_salary', 'match_score', 'source_label']
        table(money_column(matched[view_cols].head(50)))
        if not matched.empty:
            pick = st.selectbox('Save a matched job', matched['job_id'].head(50).tolist(), key='acct_pick_job')
            if st.button('Save selected job', key='acct_save_job_btn'):
                row = matched[matched['job_id'] == pick].iloc[0]
                ok = repo.save_job_for_user(
                    uid, f"db:{row['job_id']}", str(row['job_title']), str(row['company']),
                    location=str(row['city']), salary_display=f"{inr(row['min_salary'])} - {inr(row['max_salary'])}",
                    source_label=str(row['source_label']), job_id=str(row['job_id']),
                    application_url=None if pd.isna(row['application_url']) else str(row['application_url']),
                    posting_date=str(row['posting_date']),
                )
                log_activity(uid, 'job_saved', 'My Account Dashboard', {'source_label': str(row['source_label'])})
                st.success('Job saved to your account.' if ok else 'Already saved.')

    with tab_gap:
        st.subheader('Skill gap analysis')
        role = st.selectbox('Target role', options(df, 'job_title'), key='acct_gap_role')
        gap = skill_gap(df[df.job_title == role], saved_profile['skills'])
        matched_cnt = int(gap.status.eq('Matched').sum()) if not gap.empty else 0
        cov = (100.0 * matched_cnt / len(gap)) if len(gap) else 0.0
        cards([('Coverage', f'{cov:.1f}%'), ('Matched', str(matched_cnt)), ('Missing', str(len(gap) - matched_cnt))])
        plot(bar(gap, 'postings', 'skill', dark, 'status'))
        table(gap)
        if st.button('Record skill gap analysis', key='acct_log_gap'):
            repo.add_analysis_history(uid, 'skill_gap', role,
                                      {'matched': matched_cnt, 'missing': len(gap) - matched_cnt}, score=round(cov, 1))
            log_activity(uid, 'skill_gap', 'My Account Dashboard', {'role': role, 'coverage_pct': round(cov, 1)})
            st.success('Skill gap analysis recorded.')

    with tab_ready:
        st.subheader('Career Readiness Index')
        role = st.selectbox('Readiness target role', options(df, 'job_title'), key='acct_ready_role')
        res = readiness(df[df.job_title == role], saved_profile)
        if res:
            cards([('Readiness Index', f"{res['index']:.1f}/100"),
                   ('Skill Coverage', f"{res['skill_coverage']:.1%}"),
                   ('Experience Coverage', f"{res['experience_coverage']:.1%}")])
            if st.button('Save readiness assessment', key='acct_save_ready'):
                repo.add_analysis_history(uid, 'readiness', role, res, score=res['index'])
                log_activity(uid, 'readiness_check', 'My Account Dashboard', {'role': role, 'index': res['index']})
                st.success('Readiness assessment saved.')

    with tab_saved:
        st.subheader('Your saved jobs')
        if not saved_jobs:
            st.info('You have not saved any jobs yet.')
        else:
            sj_df = pd.DataFrame(saved_jobs)
            table(sj_df[['job_title', 'company', 'location', 'salary_display', 'source_label', 'posting_date', 'saved_at']])
            rem_id = st.selectbox('Remove saved job ID', [j['saved_id'] for j in saved_jobs],
                                  format_func=lambda x: next(f"{j['job_title']} · {j['company']}" for j in saved_jobs if j['saved_id'] == x))
            if st.button('Remove selected saved job'):
                repo.remove_saved_job(uid, int(rem_id))
                st.success('Removed from saved jobs.')
                st.rerun()

    with tab_hist:
        st.subheader('Your analysis history')
        if not history:
            st.info('No saved analyses yet.')
        else:
            hist_rows = [{'date': h['created_at'], 'type': h['analysis_type'], 'target_role': h['target_role'],
                          'score': h['score'], 'details': str(h['summary'])} for h in history]
            table(pd.DataFrame(hist_rows))


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('My Account Dashboard')
