"""Prerna Super Admin Dashboard — strictly authorized administrator console."""
import pandas as pd
import plotly.express as px
import streamlit as st
from analysis import admin_analytics_service as svc
from auth.auth_service import AuthError, get_session_token, require_admin, set_user_active_status
from database import platform_repo as repo
from pages.common import cards, heading, money_column, options, table
from utils.admin_report_generator import build_admin_excel, build_admin_pdf
from utils.excel_handler import read_file
from utils.source_labels import DEMO_DATA, EXTERNAL_REMOTIVE, UNVERIFIED, attach_source_labels, classify_source, source_description
from visualizations.charts import bar, style


def _chart(fig, key: str) -> None:
    st.plotly_chart(fig, width='stretch', key=key)


def render(df, profile, dark):
    heading(
        'SUPER ADMIN / PLATFORM INTELLIGENCE',
        'Prerna Super Admin Dashboard',
        'Authorized owner console for platform metrics, market demand, user activity, dataset quality, and governance.',
    )
    token = get_session_token()
    try:
        admin = require_admin(token)
    except PermissionError as exc:
        st.error(f'Access denied: {exc}')
        st.info('Only the authorized Super Admin account can view this page. Use **Account & Login → Admin Login**.')
        return

    st.success(f"Authorized Super Admin session: **{admin['username']}**")

    tabs = st.tabs([
        'Overview & Trends',
        'Market Demand',
        'Location Analytics',
        'Company Intelligence',
        'User Analytics',
        'Activity Monitoring',
        'Interests vs Market',
        'Dataset Management',
        'Source & Authenticity',
        'Platform Management',
    ])

    # A. Overall Platform Statistics
    with tabs[0]:
        kpis = svc.platform_kpis(df)
        cards([
            ('Registered Users', f"{kpis['total_registered_users']:,}"),
            ('Active Users', f"{kpis['total_active_users']:,}"),
            ('New Users (30d)', f"{kpis['new_registrations_30d']:,}"),
            ('Total Job Records', f"{kpis['total_job_records']:,}"),
            ('Companies', f"{kpis['total_companies']:,}"),
            ('Job Roles', f"{kpis['total_job_roles']:,}"),
            ('Locations', f"{kpis['total_locations']:,}"),
            ('Resume Uploads', f"{kpis['total_resume_uploads']:,}"),
            ('Job Searches', f"{kpis['total_job_searches']:,}"),
            ('Job Matches', f"{kpis['total_job_matches']:,}"),
            ('Saved Jobs', f"{kpis['total_saved_jobs']:,}"),
            ('Skill Gap Analyses', f"{kpis['total_skill_gap_analyses']:,}"),
            ('Readiness Assessments', f"{kpis['total_readiness_assessments']:,}"),
        ])
        granularity = st.selectbox('Trend granularity', ['monthly', 'weekly', 'daily'], key='sa_trend_gran')
        trends = svc.platform_trends(df)[granularity]
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('**Job posting trend (market dataset)**')
            if not trends['job_postings'].empty:
                _chart(style(px.line(trends['job_postings'], x='period', y='postings', markers=True), dark), 'sa_ov_postings_trend')
            else:
                st.info('No posting date records available.')
        with c2:
            st.markdown('**User activity trend (platform events)**')
            if not trends['activity'].empty:
                _chart(style(px.line(trends['activity'], x='period', y='events', markers=True), dark), 'sa_ov_activity_trend')
            else:
                st.info('No user activity events recorded yet.')
        st.markdown('**Registration trend**')
        if not trends['registrations'].empty:
            _chart(style(px.bar(trends['registrations'], x='period', y='registrations'), dark), 'sa_ov_reg_trend')
        else:
            st.info('No registered job-seeker accounts yet.')

    # B. Complete Job Market Demand Analytics
    with tabs[1]:
        st.caption('Analyzes the existing `job_records` view (separate from registered-user statistics).')
        md = svc.job_market_demand(df)
        sal_ov = md['salary_overview']
        cards([
            ('Job Records', f"{md['total_records']:,}"),
            ('Valid Salary Rows', f"{sal_ov['valid_salary_records']:,}"),
            ('Avg Midpoint Salary', money_column(pd.DataFrame([{'average_salary': sal_ov['avg_midpoint']}]))['average_salary'].iloc[0]),
            ('Salary Span', f"{money_column(pd.DataFrame([{'min_salary': sal_ov['min_salary']}]))['min_salary'].iloc[0]} – {money_column(pd.DataFrame([{'max_salary': sal_ov['max_salary']}]))['max_salary'].iloc[0]}"),
        ])
        c1, c2 = st.columns(2)
        with c1:
            st.subheader('Role-wise demand & share %')
            _chart(bar(md['roles'], 'postings', 'job_title', dark), 'sa_md_roles')
            table(md['roles'])
        with c2:
            st.subheader('Skill demand & share %')
            _chart(bar(md['skills'], 'postings', 'skill', dark), 'sa_md_skills')
            table(md['skills'])
        st.subheader('Skills frequently appearing together')
        table(md['skill_pairs'])
        c3, c4 = st.columns(2)
        with c3:
            st.subheader('Education requirements')
            _chart(bar(md['education'], 'education', 'postings', dark), 'sa_md_edu')
            st.subheader('Industry demand')
            table(md['industries'])
        with c4:
            st.subheader('Experience requirements')
            _chart(bar(md['experience'], 'experience', 'postings', dark), 'sa_md_exp')
            st.subheader('Company demand')
            table(md['companies'])
        st.subheader('Salary comparisons (valid salary records only)')
        sal_dim = st.selectbox('Compare salary by', ['Role', 'Company', 'Location'], key='sa_sal_dim')
        sal_tbl = {'Role': md['salary_by_role'], 'Company': md['salary_by_company'], 'Location': md['salary_by_location']}[sal_dim]
        _chart(bar(sal_tbl, 'avg_midpoint', sal_tbl.columns[0], dark), 'sa_md_salary')
        table(money_column(sal_tbl))
        st.subheader('Monthly job demand trend')
        _chart(style(px.line(md['monthly_trend'], x='period', y='postings', markers=True), dark), 'sa_md_monthly_trend')

    # C. Complete Location-Wise Job Analytics
    with tabs[2]:
        f1, f2, f3 = st.columns(3)
        sel_cities = f1.multiselect('City', options(df, 'city'), key='sa_loc_city')
        sel_states = f2.multiselect('State', options(df, 'state'), key='sa_loc_state')
        sel_roles = f3.multiselect('Job role', options(df, 'job_title'), key='sa_loc_role')
        f4, f5, f6 = st.columns(3)
        sel_comp = f4.multiselect('Company', options(df, 'company'), key='sa_loc_comp')
        min_sal = f5.number_input('Min salary (INR)', 0, value=0, step=50000, key='sa_loc_minsal')
        max_exp = f6.number_input('Max experience (years)', 0.0, 40.0, 40.0, step=1.0, key='sa_loc_maxexp')

        la = svc.location_analytics(df, sel_cities, sel_states, sel_roles, sel_comp, min_sal, None, max_exp)
        if la['city_summary'].empty:
            st.warning('No job records match the selected location filters.')
        else:
            c1, c2 = st.columns(2)
            with c1:
                st.subheader('City-wise job counts')
                _chart(bar(la['city_summary'], 'city', 'postings', dark), 'sa_loc_city_bar')
                table(money_column(la['city_summary']))
            with c2:
                st.subheader('State-wise job counts')
                _chart(bar(la['state_summary'], 'state', 'postings', dark), 'sa_loc_state_bar')
                table(la['state_summary'])
            st.subheader('Fresher opportunities (experience = 0) by location')
            if not la['fresher_by_city'].empty:
                _chart(bar(la['fresher_by_city'], 'city', 'fresher_postings', dark), 'sa_loc_fresher_bar')
                table(la['fresher_by_city'])
            else:
                st.info('No fresher records in the current filter selection.')
            st.subheader('Roles, skills & companies by location')
            pick_city = st.selectbox('Inspect city details', la['city_summary']['city'].tolist(), key='sa_inspect_city')
            d1, d2, d3 = st.columns(3)
            d1.markdown('**Roles**')
            d1.dataframe(la['role_by_city'][la['role_by_city']['city'] == pick_city], hide_index=True, width='stretch')
            d2.markdown('**Skills demanded**')
            d2.dataframe(la['skills_by_city'][la['skills_by_city']['city'] == pick_city], hide_index=True, width='stretch')
            d3.markdown('**Companies hiring**')
            d3.dataframe(la['companies_by_city'][la['companies_by_city']['city'] == pick_city], hide_index=True, width='stretch')

    # D. Company & Hiring Intelligence
    with tabs[3]:
        all_comp = options(df, 'company')
        picked_comp = st.multiselect('Filter companies to compare', all_comp, key='sa_comp_pick')
        ci = svc.company_intelligence(df, picked_comp)
        cards([('Companies in view', str(len(ci['summary']))),
               ('Postings in view', f"{int(ci['summary']['postings'].sum()):,}" if not ci['summary'].empty else '0')])
        _chart(bar(ci['summary'], 'company', 'postings', dark), 'sa_ci_bar')
        table(money_column(ci['summary']))
        c1, c2 = st.columns(2)
        with c1:
            st.subheader('Roles by company')
            table(ci['roles'].head(100))
            st.subheader('Education requirements')
            table(ci['education'].head(100))
        with c2:
            st.subheader('Skills required by company')
            table(ci['skills'].head(100))
            st.subheader('Location-wise hiring')
            table(ci['locations'].head(100))

    # E. Registered User Analytics
    with tabs[4]:
        st.caption('Strictly registered CareerScope job-seeker accounts. Passwords and hashes are never exposed.')
        ua = svc.registered_user_analytics()
        cards([
            ('Registered Users', str(ua['total_users'])),
            ('Avg Profile Completion', f"{ua['avg_completion_pct']:.1f}%"),
            ('Users w/ Resumes', str(ua['resume_users'])),
            ('Completed Skill Gap', str(ua['skill_analysis_users'])),
            ('Completed Readiness', str(ua['readiness_users'])),
        ])
        if ua['total_users'] == 0:
            st.info('No registered job-seeker accounts yet. Register demo users in **Account & Login**.')
        else:
            c1, c2 = st.columns(2)
            with c1:
                st.subheader('Users by education')
                _chart(bar(ua['by_education'], 'education', 'users', dark), 'sa_ua_edu')
                st.subheader('Preferred job roles')
                if not ua['by_role'].empty:
                    _chart(bar(ua['by_role'], 'users', 'preferred_role', dark), 'sa_ua_roles')
            with c2:
                st.subheader('Users by experience level')
                _chart(bar(ua['by_experience_level'], 'experience_level', 'users', dark), 'sa_ua_exp')
                st.subheader('Preferred locations')
                if not ua['by_location'].empty:
                    _chart(bar(ua['by_location'], 'users', 'preferred_location', dark), 'sa_ua_locs')
            st.subheader('Registered user summary (privacy-safe)')
            table(ua['users_table'])

    # F. Complete User Activity Monitoring
    with tabs[5]:
        search = st.text_input('Search users by username or status', key='sa_act_search')
        am = svc.activity_monitoring(search=search)
        if not am['summary'].empty:
            st.subheader('Per-user activity summary')
            table(am['summary'])
        else:
            st.info('No matching user accounts.')
        c1, c2 = st.columns(2)
        with c1:
            st.subheader('Most used features')
            if not am['feature_usage'].empty:
                _chart(bar(am['feature_usage'], 'events', 'feature_name', dark), 'sa_am_features')
                table(am['feature_usage'])
            else:
                st.info('No feature events logged yet.')
        with c2:
            st.subheader('Daily activity trend')
            if not am['activity_trend'].empty:
                _chart(style(px.line(am['activity_trend'], x='period', y='events', markers=True), dark), 'sa_am_trend')
            else:
                st.info('No activity history yet.')
        st.subheader('Recent events (privacy-safe metadata)')
        if not am['recent_events'].empty:
            table(am['recent_events'])

    # G. User Interests vs Actual Job Market Demand
    with tabs[6]:
        cmp_data = svc.interests_vs_market(df)
        cards([
            ('Registered Users (Supply)', str(cmp_data['registered_users_count'])),
            ('Market Postings (Demand)', f"{cmp_data['market_records_count']:,}"),
        ])
        st.caption('These two datasets are kept completely separate and compared side by side by share percentage.')
        st.subheader('Skills: market demand vs registered user skills')
        table(cmp_data['skills_comparison'])
        c1, c2 = st.columns(2)
        with c1:
            st.subheader('High demand / low user supply skills')
            table(cmp_data['high_demand_low_supply_skills'])
        with c2:
            st.subheader('Popular user interests / lower market share')
            table(cmp_data['popular_interest_low_demand_roles'])
        st.subheader('Preferred roles vs available job roles')
        table(cmp_data['roles_comparison'])
        st.subheader('Preferred locations vs available locations')
        table(cmp_data['locations_comparison'])
        st.subheader('Education: users vs job requirements')
        table(cmp_data['education_comparison'])

    # H. Dataset Management
    with tabs[7]:
        st.warning('The original `job_records` view is never overwritten automatically. Uploads are validated and optionally saved into a separate staging table.')
        cards([('Current `job_records` rows', f'{len(df):,}'), ('Columns', str(len(df.columns)))])
        with st.expander('Preview current `job_records` (first 50 rows)'):
            table(df.head(50))

        upload = st.file_uploader('Upload CSV or Excel dataset to validate', type=['csv', 'xlsx'], key='sa_ds_upload')
        if upload is not None:
            try:
                raw_up = read_file(upload)
                val = svc.validate_uploaded_dataset(raw_up)
                q = val['quality']
                cards([
                    ('Uploaded Rows', str(q['records'])),
                    ('Missing Cells', str(q['missing'])),
                    ('Duplicates', str(q['duplicates'])),
                    ('Invalid Rows', str(q['invalid'])),
                    ('Completeness', f"{q['completeness']:.1f}%"),
                    ('Salary Issues', str(val['invalid_salary_issues'])),
                    ('Experience Issues', str(val['invalid_experience_issues'])),
                ])
                table(val['missing_by_column'])
                if val['clean_error']:
                    st.error(val['clean_error'])
                else:
                    cleaned = val['cleaned']
                    st.success(f'{len(cleaned):,} valid rows ready after cleaning.')
                    st.download_button('Export cleaned dataset (CSV)', cleaned.to_csv(index=False),
                                       'cleaned_upload.csv', 'text/csv', key='sa_dl_clean_csv')
                    st.download_button('Export data-quality report (Excel)',
                                       build_admin_excel({'Quality': pd.DataFrame([q]), 'MissingByCol': val['missing_by_column'], 'CleanedPreview': cleaned.head(500)}),
                                       'dataset_quality_report.xlsx', key='sa_dl_q_xlsx')
                    c1, c2 = st.columns(2)
                    if c1.button('Log validation report', key='sa_log_val'):
                        ext = 'xlsx' if upload.name.lower().endswith('.xlsx') else 'csv'
                        imp_id = repo.record_dataset_import(
                            admin['user_id'], upload.name, ext, q['records'], len(cleaned),
                            q['missing'], q['duplicates'], q['invalid'], q['completeness'],
                            'validated_only', 'Validated without modifying job_records',
                        )
                        repo.insert_audit_log(admin['user_id'], 'dataset_validated', 'dataset_import', str(imp_id), {'filename': upload.name})
                        st.success(f'Validation recorded (import #{imp_id}).')
                    confirm = c2.checkbox('Confirm staging into separate `staged_job_imports` table (does NOT alter `job_records`)', key='sa_stage_confirm')
                    if c2.button('Stage validated rows separately', disabled=not confirm or cleaned.empty, key='sa_stage_btn'):
                        ext = 'xlsx' if upload.name.lower().endswith('.xlsx') else 'csv'
                        imp_id = repo.record_dataset_import(
                            admin['user_id'], upload.name, ext, q['records'], len(cleaned),
                            q['missing'], q['duplicates'], q['invalid'], q['completeness'],
                            'staged_separate', 'Staged separately; job_records preserved untouched',
                        )
                        staged = cleaned.copy()
                        staged['source_label'] = [classify_source(s, u) for s, u in zip(staged['source'], staged['application_url'])]
                        count = repo.stage_imported_jobs(imp_id, staged.to_dict('records'))
                        repo.insert_audit_log(admin['user_id'], 'dataset_staged', 'dataset_import', str(imp_id),
                                              {'filename': upload.name, 'staged_rows': count})
                        st.success(f'Staged {count:,} validated rows in `staged_job_imports` (import #{imp_id}). Original `job_records` unchanged.')
            except Exception as exc:
                st.error(f'Dataset validation failed: {exc}')

        st.subheader('Dataset import history')
        imports = repo.list_dataset_imports()
        if imports:
            table(pd.DataFrame(imports))
        else:
            st.info('No datasets uploaded yet.')

    # I. Job Source & Authenticity Management
    with tabs[8]:
        labeled = attach_source_labels(df)
        src_counts = labeled.groupby('source_label').size().reset_index(name='postings')
        _chart(bar(src_counts, 'source_label', 'postings', dark), 'sa_src_bar')
        for label in (DEMO_DATA, EXTERNAL_REMOTIVE, UNVERIFIED):
            cnt = int((labeled['source_label'] == label).sum())
            st.markdown(f'**{label}** — {cnt:,} postings in local dataset  \n{source_description(label)}')
        st.caption('Note: Live Remotive listings remain separate in **Live Job Search** and carry their original URL and publication date.')
        table(labeled[['job_id', 'job_title', 'company', 'city', 'source', 'source_label', 'posting_date', 'application_url']].head(50))

    # J. Platform Management
    with tabs[9]:
        st.subheader('User account management')
        users = repo.list_users_safe()
        if users:
            u_df = pd.DataFrame(users)
            table(u_df[['user_id', 'username', 'role', 'is_active', 'must_change_password', 'login_count', 'last_login_at', 'created_at']])
            manageable = [u for u in users if u['user_id'] != admin['user_id']]
            if manageable:
                pick_u = st.selectbox('Select account to manage', manageable,
                                      format_func=lambda u: f"{u['username']} ({u['role']}, {'Active' if u['is_active'] else 'Inactive'})",
                                      key='sa_manage_user')
                c1, c2 = st.columns(2)
                if c1.button('Activate account', disabled=bool(pick_u['is_active']), key='sa_act_btn'):
                    try:
                        set_user_active_status(token, pick_u['user_id'], True)
                        st.success(f"Activated {pick_u['username']}.")
                        st.rerun()
                    except (AuthError, PermissionError) as exc:
                        st.error(str(exc))
                if c2.button('Deactivate account', disabled=not bool(pick_u['is_active']), key='sa_deact_btn'):
                    try:
                        set_user_active_status(token, pick_u['user_id'], False)
                        st.success(f"Deactivated {pick_u['username']} and revoked active sessions.")
                        st.rerun()
                    except (AuthError, PermissionError) as exc:
                        st.error(str(exc))

        st.subheader('Exportable admin reports (date & category filter)')
        r_col1, r_col2 = st.columns(2)
        report_cat = r_col1.selectbox('Report category', ['Complete Overview', 'Market Demand', 'User Activity', 'Audit Logs'], key='sa_rep_cat')
        min_date = r_col2.text_input('Optional start date filter (YYYY-MM-DD)', '', key='sa_rep_date')
        kpis = svc.platform_kpis(df)
        md = svc.job_market_demand(df)
        am = svc.activity_monitoring()
        audits_df = pd.DataFrame(repo.read_all_table_rows('audit_logs'))
        if min_date.strip() and not audits_df.empty:
            audits_df = audits_df[audits_df['created_at'].str[:10] >= min_date.strip()]
        sheets = {
            'KPIs': pd.DataFrame([kpis]),
            'Roles': md['roles'],
            'Skills': md['skills'],
            'Locations': svc.location_analytics(df)['city_summary'],
            'Companies': svc.company_intelligence(df)['summary'],
            'UserActivity': am['summary'],
            'AuditLogs': audits_df,
        }
        if report_cat == 'Market Demand':
            pdf_sections = [('Roles', md['roles']), ('Skills', md['skills']), ('Top Companies', md['companies'])]
        elif report_cat == 'User Activity':
            pdf_sections = [('User Activity Summary', am['summary']), ('Feature Usage', am['feature_usage'])]
        elif report_cat == 'Audit Logs':
            pdf_sections = [('Audit Logs', audits_df)]
        else:
            pdf_sections = [('Top Roles', md['roles']), ('Top Skills', md['skills']), ('User Activity', am['summary'])]
        c_dl1, c_dl2 = st.columns(2)
        c_dl1.download_button('Download Admin Excel Report', build_admin_excel(sheets),
                              'careerscope_admin_report.xlsx', key='sa_dl_excel')
        c_dl2.download_button('Download Admin PDF Report',
                              build_admin_pdf(f'Admin Report — {report_cat}', kpis, pdf_sections,
                                              f'Category: {report_cat} | Date filter: {min_date or "All"}'),
                              'careerscope_admin_report.pdf', 'application/pdf', key='sa_dl_pdf')

        st.subheader('Audit & admin activity logs')
        if not audits_df.empty:
            table(audits_df.sort_values('created_at', ascending=False).head(200))
        else:
            st.info('No audit records yet.')

        st.subheader('Application error monitoring')
        errs = pd.DataFrame(repo.read_all_table_rows('app_error_logs'))
        if not errs.empty:
            table(errs.sort_values('created_at', ascending=False).head(100))
        else:
            st.success('No application errors recorded.')

        st.subheader('Platform health')
        health = svc.platform_health()
        cards([('Python', health['python_version']), ('Database Size', f"{health['database_size_mb']} MB"),
               ('Database File', health['database_path'])])
        table(pd.DataFrame([{'object': k, 'rows': v} for k, v in health['object_counts'].items()]))


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Prerna Super Admin')
