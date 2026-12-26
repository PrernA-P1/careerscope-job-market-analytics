"""Analytics service for the Prerna Super Admin Dashboard.

Strictly separates registered-user statistics from job-market statistics.
Never invents missing data or exposes password hashes / private resume text.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import platform
import sqlite3
from typing import Any
import pandas as pd
from config import DB
from database import platform_repo as repo
from utils.data_cleaning import clean, normalize, quality
from utils.source_labels import attach_source_labels


def _load_df(table_name: str, path: Path = DB) -> pd.DataFrame:
    rows = repo.read_all_table_rows(table_name, path=path)
    return pd.DataFrame(rows)


def _safe_json_list(val: Any) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if not val:
        return []
    try:
        parsed = json.loads(val)
        return [str(x).strip() for x in parsed if str(x).strip()] if isinstance(parsed, list) else []
    except (ValueError, TypeError):
        return []


def _valid_salary_df(jobs_df: pd.DataFrame) -> pd.DataFrame:
    if jobs_df.empty:
        return jobs_df.assign(mid_salary=pd.Series(dtype=float))
    valid = jobs_df[jobs_df['min_salary'].notna() & jobs_df['max_salary'].notna()].copy()
    if valid.empty:
        return valid.assign(mid_salary=pd.Series(dtype=float))
    valid['min_salary'] = pd.to_numeric(valid['min_salary'], errors='coerce')
    valid['max_salary'] = pd.to_numeric(valid['max_salary'], errors='coerce')
    valid = valid[(valid['min_salary'] >= 0) & (valid['max_salary'] >= valid['min_salary'])].copy()
    valid['mid_salary'] = (valid['min_salary'] + valid['max_salary']) / 2.0
    return valid


def _parse_dates(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors='coerce', utc=True)


def _period_counts(series: pd.Series, freq: str, label: str) -> pd.DataFrame:
    dt = _parse_dates(series).dropna()
    if dt.empty:
        return pd.DataFrame(columns=['period', label])
    if freq == 'D':
        periods = dt.dt.strftime('%Y-%m-%d')
    elif freq == 'W':
        periods = dt.dt.strftime('%Y-W%V')
    else:
        periods = dt.dt.strftime('%Y-%m')
    return periods.value_counts().sort_index().rename_axis('period').reset_index(name=label)


# ---------------------------------------------------------------------------
# A. Overall Platform Statistics
# ---------------------------------------------------------------------------

def platform_kpis(jobs_df: pd.DataFrame, path: Path = DB) -> dict[str, Any]:
    users = _load_df('users', path)
    normal_users = users[users['role'] == 'user'] if not users.empty else users
    resumes = _load_df('resumes', path)
    active_resumes = resumes[resumes['is_active'] == 1] if not resumes.empty else resumes
    saved = _load_df('saved_jobs', path)
    activity = _load_df('user_activity_logs', path)
    history = _load_df('analysis_history', path)

    now = pd.Timestamp.now(tz='UTC')
    new_regs_30d = 0
    if not normal_users.empty:
        created = _parse_dates(normal_users['created_at'])
        new_regs_30d = int((created >= (now - pd.Timedelta(days=30))).sum())

    active_users = int(normal_users['is_active'].sum()) if not normal_users.empty else 0
    job_searches = int((activity['event_type'] == 'job_search').sum()) if not activity.empty else 0
    job_matches = int((history['analysis_type'] == 'job_match').sum()) if not history.empty else 0
    if not activity.empty:
        job_matches = max(job_matches, int((activity['event_type'] == 'job_match_generated').sum()))
    skill_gaps = int((history['analysis_type'] == 'skill_gap').sum()) if not history.empty else 0
    if not activity.empty:
        skill_gaps = max(skill_gaps, int((activity['event_type'] == 'skill_gap').sum()))
    readiness_count = int((history['analysis_type'] == 'readiness').sum()) if not history.empty else 0
    if not activity.empty:
        readiness_count = max(readiness_count, int((activity['event_type'] == 'readiness_check').sum()))

    return {
        'total_registered_users': int(len(normal_users)),
        'total_active_users': active_users,
        'new_registrations_30d': new_regs_30d,
        'total_job_records': int(len(jobs_df)),
        'total_companies': int(jobs_df['company'].nunique()) if not jobs_df.empty else 0,
        'total_job_roles': int(jobs_df['job_title'].nunique()) if not jobs_df.empty else 0,
        'total_locations': int(jobs_df['city'].nunique()) if not jobs_df.empty else 0,
        'total_resume_uploads': int(len(active_resumes)),
        'total_job_searches': job_searches,
        'total_job_matches': job_matches,
        'total_saved_jobs': int(len(saved)),
        'total_skill_gap_analyses': skill_gaps,
        'total_readiness_assessments': readiness_count,
    }


def platform_trends(jobs_df: pd.DataFrame, path: Path = DB) -> dict[str, dict[str, pd.DataFrame]]:
    users = _load_df('users', path)
    normal_users = users[users['role'] == 'user'] if not users.empty else users
    activity = _load_df('user_activity_logs', path)
    result = {}
    for label, freq in (('daily', 'D'), ('weekly', 'W'), ('monthly', 'M')):
        result[label] = {
            'registrations': _period_counts(normal_users['created_at'] if not normal_users.empty else pd.Series(dtype=str), freq, 'registrations'),
            'activity': _period_counts(activity['created_at'] if not activity.empty else pd.Series(dtype=str), freq, 'events'),
            'job_postings': _period_counts(jobs_df['posting_date'] if not jobs_df.empty else pd.Series(dtype=str), freq, 'postings'),
        }
    return result


# ---------------------------------------------------------------------------
# B. Job Market Demand Analytics
# ---------------------------------------------------------------------------

def job_market_demand(jobs_df: pd.DataFrame) -> dict[str, Any]:
    labeled = attach_source_labels(jobs_df)
    total = max(len(labeled), 1)

    role_counts = (
        labeled.groupby('job_title', dropna=False).size().reset_index(name='postings')
        .sort_values('postings', ascending=False)
    )
    role_counts['share_pct'] = (100.0 * role_counts['postings'] / total).round(2)

    skill_counter: Counter[str] = Counter()
    pair_counter: Counter[tuple[str, str]] = Counter()
    for raw_skills in labeled['skills'].dropna():
        items = sorted({s.strip() for s in str(raw_skills).split(',') if s.strip()})
        for s in items:
            skill_counter[s] += 1
        for pair in combinations(items, 2):
            pair_counter[pair] += 1

    skill_demand = pd.DataFrame(
        [{'skill': s, 'postings': c, 'share_pct': round(100.0 * c / total, 2)}
         for s, c in skill_counter.most_common()],
        columns=['skill', 'postings', 'share_pct'],
    )
    skill_pairs = pd.DataFrame(
        [{'skill_a': a, 'skill_b': b, 'co_occurrences': c}
         for (a, b), c in pair_counter.most_common(25)],
        columns=['skill_a', 'skill_b', 'co_occurrences'],
    )

    edu_demand = labeled.groupby('education', dropna=False).size().reset_index(name='postings').sort_values('postings', ascending=False)
    exp_demand = labeled.groupby('experience', dropna=False).size().reset_index(name='postings').sort_values('experience')
    industry_demand = labeled.groupby('industry', dropna=False).size().reset_index(name='postings').sort_values('postings', ascending=False)
    company_demand = labeled.groupby('company', dropna=False).size().reset_index(name='postings').sort_values('postings', ascending=False)

    sal = _valid_salary_df(labeled)
    salary_overview = {
        'valid_salary_records': int(len(sal)),
        'min_salary': float(sal['min_salary'].min()) if not sal.empty else None,
        'max_salary': float(sal['max_salary'].max()) if not sal.empty else None,
        'avg_midpoint': float(sal['mid_salary'].mean()) if not sal.empty else None,
        'median_midpoint': float(sal['mid_salary'].median()) if not sal.empty else None,
    }
    def _sal_by(col: str) -> pd.DataFrame:
        if sal.empty:
            return pd.DataFrame(columns=[col, 'records', 'min_salary', 'max_salary', 'avg_midpoint'])
        return (sal.groupby(col, dropna=False)
                .agg(records=('job_id', 'nunique'), min_salary=('min_salary', 'min'),
                     max_salary=('max_salary', 'max'), avg_midpoint=('mid_salary', 'mean'))
                .reset_index().sort_values('avg_midpoint', ascending=False))

    monthly_trend = _period_counts(labeled['posting_date'], 'M', 'postings') if not labeled.empty else pd.DataFrame(columns=['period', 'postings'])

    return {
        'total_records': int(len(labeled)),
        'roles': role_counts,
        'skills': skill_demand,
        'skill_pairs': skill_pairs,
        'education': edu_demand,
        'experience': exp_demand,
        'industries': industry_demand,
        'companies': company_demand,
        'salary_overview': salary_overview,
        'salary_by_role': _sal_by('job_title'),
        'salary_by_company': _sal_by('company'),
        'salary_by_location': _sal_by('city'),
        'monthly_trend': monthly_trend,
        'source_breakdown': labeled.groupby('source_label').size().reset_index(name='postings'),
    }


# ---------------------------------------------------------------------------
# C. Location-Wise Job Analytics
# ---------------------------------------------------------------------------

def location_analytics(jobs_df: pd.DataFrame, cities=None, states=None, roles=None,
                       companies=None, min_salary=0, max_salary=None,
                       max_experience=None) -> dict[str, Any]:
    data = jobs_df.copy()
    if cities:
        data = data[data['city'].isin(cities)]
    if states:
        data = data[data['state'].isin(states)]
    if roles:
        data = data[data['job_title'].isin(roles)]
    if companies:
        data = data[data['company'].isin(companies)]
    if min_salary:
        data = data[data['max_salary'].ge(min_salary)]
    if max_salary is not None and max_salary > 0:
        data = data[data['min_salary'].le(max_salary)]
    if max_experience is not None:
        data = data[data['experience'].le(max_experience)]

    if data.empty:
        empty = pd.DataFrame()
        return {
            'filtered': data, 'city_summary': empty, 'state_summary': empty,
            'role_by_city': empty, 'skills_by_city': empty, 'companies_by_city': empty,
            'fresher_by_city': empty,
        }

    sal = _valid_salary_df(data)
    sal_agg = (sal.groupby('city').agg(min_salary=('min_salary', 'min'), max_salary=('max_salary', 'max'),
                                       avg_midpoint=('mid_salary', 'mean')).reset_index()
               if not sal.empty else pd.DataFrame(columns=['city', 'min_salary', 'max_salary', 'avg_midpoint']))

    city_summary = (
        data.groupby(['city', 'state'], dropna=False)
        .agg(postings=('job_id', 'nunique'), companies=('company', 'nunique'),
             roles=('job_title', 'nunique'), remote_pct=('work_mode', lambda s: round(100.0 * s.eq('Remote').mean(), 1)))
        .reset_index()
        .merge(sal_agg, on='city', how='left')
        .sort_values('postings', ascending=False)
    )
    state_summary = (
        data.groupby('state', dropna=False)
        .agg(postings=('job_id', 'nunique'), cities=('city', 'nunique'), companies=('company', 'nunique'))
        .reset_index().sort_values('postings', ascending=False)
    )
    role_by_city = data.groupby(['city', 'job_title']).size().reset_index(name='postings').sort_values('postings', ascending=False)
    companies_by_city = data.groupby(['city', 'company']).size().reset_index(name='postings').sort_values('postings', ascending=False)
    fresher_by_city = (
        data[data['experience'] == 0].groupby('city').size().reset_index(name='fresher_postings')
        .sort_values('fresher_postings', ascending=False)
    )
    exploded = data.assign(skill=data['skills'].fillna('').map(lambda x: [s.strip() for s in str(x).split(',') if s.strip()])).explode('skill')
    exploded = exploded[exploded['skill'].notna() & (exploded['skill'] != '')]
    skills_by_city = exploded.groupby(['city', 'skill']).size().reset_index(name='postings').sort_values('postings', ascending=False)

    return {
        'filtered': data,
        'city_summary': city_summary,
        'state_summary': state_summary,
        'role_by_city': role_by_city,
        'skills_by_city': skills_by_city,
        'companies_by_city': companies_by_city,
        'fresher_by_city': fresher_by_city,
    }


# ---------------------------------------------------------------------------
# D. Company & Hiring Intelligence
# ---------------------------------------------------------------------------

def company_intelligence(jobs_df: pd.DataFrame, selected_companies=None) -> dict[str, Any]:
    data = jobs_df[jobs_df['company'].isin(selected_companies)] if selected_companies else jobs_df
    if data.empty:
        return {'summary': pd.DataFrame(), 'roles': pd.DataFrame(), 'skills': pd.DataFrame(),
                'education': pd.DataFrame(), 'experience': pd.DataFrame(), 'locations': pd.DataFrame()}
    sal = _valid_salary_df(data)
    sal_agg = (sal.groupby('company').agg(min_salary=('min_salary', 'min'), max_salary=('max_salary', 'max'),
                                          avg_midpoint=('mid_salary', 'mean')).reset_index()
               if not sal.empty else pd.DataFrame(columns=['company', 'min_salary', 'max_salary', 'avg_midpoint']))
    summary = (
        data.groupby('company', dropna=False)
        .agg(postings=('job_id', 'nunique'), roles=('job_title', 'nunique'),
             locations=('city', 'nunique'), avg_experience=('experience', 'mean'))
        .reset_index().merge(sal_agg, on='company', how='left')
        .sort_values('postings', ascending=False)
    )
    exploded = data.assign(skill=data['skills'].fillna('').map(lambda x: [s.strip() for s in str(x).split(',') if s.strip()])).explode('skill')
    exploded = exploded[exploded['skill'].notna() & (exploded['skill'] != '')]
    return {
        'summary': summary,
        'roles': data.groupby(['company', 'job_title']).size().reset_index(name='postings').sort_values('postings', ascending=False),
        'skills': exploded.groupby(['company', 'skill']).size().reset_index(name='postings').sort_values('postings', ascending=False),
        'education': data.groupby(['company', 'education']).size().reset_index(name='postings').sort_values('postings', ascending=False),
        'experience': data.groupby(['company', 'experience']).size().reset_index(name='postings').sort_values(['company', 'experience']),
        'locations': data.groupby(['company', 'city']).size().reset_index(name='postings').sort_values('postings', ascending=False),
    }


# ---------------------------------------------------------------------------
# E. Registered User Analytics (strictly separated from job market)
# ---------------------------------------------------------------------------

def registered_user_analytics(path: Path = DB) -> dict[str, Any]:
    users = _load_df('users', path)
    normal = users[users['role'] == 'user'].copy() if not users.empty else pd.DataFrame()
    profiles = _load_df('user_profiles', path)
    resumes = _load_df('resumes', path)
    history = _load_df('analysis_history', path)

    if normal.empty:
        empty = pd.DataFrame()
        return {
            'total_users': 0, 'registrations_trend': empty, 'by_education': empty,
            'by_experience_level': empty, 'by_role': empty, 'by_location': empty,
            'by_skill': empty, 'avg_completion_pct': 0.0, 'resume_users': 0,
            'skill_analysis_users': 0, 'readiness_users': 0, 'users_table': empty,
        }

    merged = normal.merge(profiles, on='user_id', how='left') if not profiles.empty else normal.copy()
    active_resumes = resumes[resumes['is_active'] == 1] if not resumes.empty else pd.DataFrame()
    resume_users = set(active_resumes['user_id'].unique()) if not active_resumes.empty else set()
    skill_users = set(history[history['analysis_type'] == 'skill_gap']['user_id'].unique()) if not history.empty else set()
    ready_users = set(history[history['analysis_type'] == 'readiness']['user_id'].unique()) if not history.empty else set()

    def _explode_json(col: str, out_col: str) -> pd.DataFrame:
        if col not in merged.columns:
            return pd.DataFrame(columns=[out_col, 'users'])
        cnt: Counter[str] = Counter()
        for raw in merged[col]:
            for item in set(_safe_json_list(raw)):
                cnt[item] += 1
        return pd.DataFrame([{out_col: k, 'users': v} for k, v in cnt.most_common()], columns=[out_col, 'users'])

    by_edu = merged['education'].fillna('Unspecified').value_counts().rename_axis('education').reset_index(name='users') if 'education' in merged else pd.DataFrame()
    by_lvl = merged['experience_level'].fillna('Unspecified').value_counts().rename_axis('experience_level').reset_index(name='users') if 'experience_level' in merged else pd.DataFrame()

    # Safe user table (never includes password_hash or raw resume contents)
    safe_cols = [c for c in ['user_id', 'username', 'is_active', 'created_at', 'last_login_at', 'login_count',
                             'education', 'experience_level', 'experience_years', 'completion_pct'] if c in merged.columns]
    users_table = merged[safe_cols].copy()
    users_table['has_resume'] = users_table['user_id'].isin(resume_users)
    users_table['completed_skill_gap'] = users_table['user_id'].isin(skill_users)
    users_table['completed_readiness'] = users_table['user_id'].isin(ready_users)

    return {
        'total_users': int(len(normal)),
        'registrations_trend': _period_counts(normal['created_at'], 'D', 'registrations'),
        'by_education': by_edu,
        'by_experience_level': by_lvl,
        'by_role': _explode_json('preferred_roles_json', 'preferred_role'),
        'by_location': _explode_json('preferred_locations_json', 'preferred_location'),
        'by_skill': _explode_json('skills_json', 'skill'),
        'avg_completion_pct': float(merged['completion_pct'].fillna(0).mean()) if 'completion_pct' in merged else 0.0,
        'resume_users': int(len(set(normal['user_id']) & resume_users)),
        'skill_analysis_users': int(len(set(normal['user_id']) & skill_users)),
        'readiness_users': int(len(set(normal['user_id']) & ready_users)),
        'users_table': users_table,
    }


# ---------------------------------------------------------------------------
# F. User Activity Monitoring
# ---------------------------------------------------------------------------

def activity_monitoring(search: str = '', path: Path = DB) -> dict[str, Any]:
    users = _load_df('users', path)
    activity = _load_df('user_activity_logs', path)
    resumes = _load_df('resumes', path)
    saved = _load_df('saved_jobs', path)

    if users.empty:
        return {'summary': pd.DataFrame(), 'feature_usage': pd.DataFrame(),
                'activity_trend': pd.DataFrame(), 'recent_events': pd.DataFrame()}

    normal = users[users['role'] == 'user'].copy()
    summary_rows = []
    for u in normal.to_dict('records'):
        uid = u['user_id']
        ua = activity[activity['user_id'] == uid] if not activity.empty else pd.DataFrame()
        ec = ua['event_type'].value_counts().to_dict() if not ua.empty else {}
        ur = int(((resumes['user_id'] == uid) & (resumes['is_active'] == 1)).sum()) if not resumes.empty else 0
        us = int((saved['user_id'] == uid).sum()) if not saved.empty else 0
        summary_rows.append({
            'user_id': uid,
            'username': u['username'],
            'status': 'Active' if u['is_active'] else 'Inactive',
            'last_login_at': u['last_login_at'] or 'Never',
            'login_count': int(u['login_count']),
            'resumes_uploaded': ur,
            'job_searches': int(ec.get('job_search', 0)),
            'matches_generated': int(ec.get('job_match_generated', 0)),
            'matches_viewed': int(ec.get('job_match_viewed', 0)),
            'saved_jobs': us,
            'skill_gaps': int(ec.get('skill_gap', 0)),
            'readiness_checks': int(ec.get('readiness_check', 0)),
            'total_events': int(len(ua)),
        })
    summary = pd.DataFrame(summary_rows)
    if search.strip() and not summary.empty:
        q = search.strip().casefold()
        summary = summary[summary['username'].str.casefold().str.contains(q, na=False)
                          | summary['status'].str.casefold().str.contains(q, na=False)]

    feature_usage = (
        activity.groupby('feature_name').size().reset_index(name='events').sort_values('events', ascending=False)
        if not activity.empty else pd.DataFrame(columns=['feature_name', 'events'])
    )
    activity_trend = _period_counts(activity['created_at'], 'D', 'events') if not activity.empty else pd.DataFrame(columns=['period', 'events'])

    recent = pd.DataFrame()
    if not activity.empty:
        umap = dict(zip(users['user_id'], users['username']))
        recent = activity.sort_values('created_at', ascending=False).head(150).copy()
        recent['username'] = recent['user_id'].map(umap).fillna('system')
        recent = recent[['created_at', 'username', 'event_type', 'feature_name', 'metadata_json']]

    return {
        'summary': summary,
        'feature_usage': feature_usage,
        'activity_trend': activity_trend,
        'recent_events': recent,
    }


# ---------------------------------------------------------------------------
# G. User Interests vs Actual Job Market Demand
# ---------------------------------------------------------------------------

def interests_vs_market(jobs_df: pd.DataFrame, path: Path = DB) -> dict[str, Any]:
    ua = registered_user_analytics(path)
    md = job_market_demand(jobs_df)

    n_users = max(ua['total_users'], 1)
    n_jobs = max(len(jobs_df), 1)

    u_skills = ua['by_skill'].rename(columns={'users': 'user_count'}) if not ua['by_skill'].empty else pd.DataFrame(columns=['skill', 'user_count'])
    m_skills = md['skills'].rename(columns={'postings': 'job_postings', 'share_pct': 'market_share_pct'}) if not md['skills'].empty else pd.DataFrame(columns=['skill', 'job_postings', 'market_share_pct'])
    skills_cmp = pd.merge(m_skills, u_skills, on='skill', how='outer').fillna(0)
    skills_cmp['user_share_pct'] = (100.0 * skills_cmp['user_count'] / n_users).round(1) if ua['total_users'] else 0.0
    skills_cmp['market_share_pct'] = (100.0 * skills_cmp['job_postings'] / n_jobs).round(1)
    skills_cmp['gap_pct'] = (skills_cmp['market_share_pct'] - skills_cmp['user_share_pct']).round(1)
    skills_cmp = skills_cmp.sort_values('gap_pct', ascending=False)

    u_roles = ua['by_role'].rename(columns={'preferred_role': 'job_title', 'users': 'user_count'}) if not ua['by_role'].empty else pd.DataFrame(columns=['job_title', 'user_count'])
    m_roles = md['roles'].rename(columns={'postings': 'job_postings', 'share_pct': 'market_share_pct'}) if not md['roles'].empty else pd.DataFrame(columns=['job_title', 'job_postings', 'market_share_pct'])
    roles_cmp = pd.merge(m_roles, u_roles, on='job_title', how='outer').fillna(0)
    roles_cmp['user_share_pct'] = (100.0 * roles_cmp['user_count'] / n_users).round(1) if ua['total_users'] else 0.0
    roles_cmp = roles_cmp.sort_values('job_postings', ascending=False)

    u_locs = ua['by_location'].rename(columns={'preferred_location': 'city', 'users': 'user_count'}) if not ua['by_location'].empty else pd.DataFrame(columns=['city', 'user_count'])
    m_locs = jobs_df.groupby('city').size().reset_index(name='job_postings') if not jobs_df.empty else pd.DataFrame(columns=['city', 'job_postings'])
    locs_cmp = pd.merge(m_locs, u_locs, on='city', how='outer').fillna(0)
    locs_cmp['market_share_pct'] = (100.0 * locs_cmp['job_postings'] / n_jobs).round(1)
    locs_cmp['user_share_pct'] = (100.0 * locs_cmp['user_count'] / n_users).round(1) if ua['total_users'] else 0.0
    locs_cmp = locs_cmp.sort_values('job_postings', ascending=False)

    u_edu = ua['by_education'].rename(columns={'users': 'user_count'}) if not ua['by_education'].empty else pd.DataFrame(columns=['education', 'user_count'])
    m_edu = md['education'].rename(columns={'postings': 'job_postings'}) if not md['education'].empty else pd.DataFrame(columns=['education', 'job_postings'])
    edu_cmp = pd.merge(m_edu, u_edu, on='education', how='outer').fillna(0)

    high_demand_low_supply = skills_cmp[(skills_cmp['market_share_pct'] >= 15) & (skills_cmp['gap_pct'] > 0)]
    high_interest_low_demand = roles_cmp[(roles_cmp['user_share_pct'] >= 20) & (roles_cmp['market_share_pct'] < 15)]

    return {
        'registered_users_count': ua['total_users'],
        'market_records_count': int(len(jobs_df)),
        'skills_comparison': skills_cmp,
        'roles_comparison': roles_cmp,
        'locations_comparison': locs_cmp,
        'education_comparison': edu_cmp,
        'high_demand_low_supply_skills': high_demand_low_supply,
        'popular_interest_low_demand_roles': high_interest_low_demand,
    }


# ---------------------------------------------------------------------------
# H. Dataset Validation & Safe Staging
# ---------------------------------------------------------------------------

def validate_uploaded_dataset(raw_df: pd.DataFrame) -> dict[str, Any]:
    norm = normalize(raw_df)
    q = quality(norm)
    missing_by_col = norm.isna().sum().reset_index()
    missing_by_col.columns = ['column', 'missing_count']
    invalid_salary = 0
    invalid_exp = 0
    if 'min_salary' in norm.columns:
        mn = pd.to_numeric(norm['min_salary'], errors='coerce')
        invalid_salary += int(((norm['min_salary'].notna() & mn.isna()) | mn.lt(0)).sum())
    if 'max_salary' in norm.columns:
        mx = pd.to_numeric(norm['max_salary'], errors='coerce')
        invalid_salary += int(((norm['max_salary'].notna() & mx.isna()) | mx.lt(0)).sum())
    if {'min_salary', 'max_salary'} <= set(norm.columns):
        mn = pd.to_numeric(norm['min_salary'], errors='coerce')
        mx = pd.to_numeric(norm['max_salary'], errors='coerce')
        invalid_salary += int(mn.gt(mx).sum())
    if 'experience' in norm.columns:
        ex = pd.to_numeric(norm['experience'], errors='coerce')
        invalid_exp = int(((norm['experience'].notna() & ex.isna()) | ex.lt(0)).sum())

    cleaned = pd.DataFrame()
    clean_error = ''
    try:
        cleaned = clean(norm)
    except ValueError as exc:
        clean_error = str(exc)

    return {
        'normalized': norm,
        'cleaned': cleaned,
        'quality': q,
        'missing_by_column': missing_by_col,
        'invalid_salary_issues': invalid_salary,
        'invalid_experience_issues': invalid_exp,
        'clean_error': clean_error,
    }


# ---------------------------------------------------------------------------
# J. Platform Health & Logs
# ---------------------------------------------------------------------------

def platform_health(path: Path = DB) -> dict[str, Any]:
    db_path = Path(path)
    size_mb = round(db_path.stat().st_size / (1024 * 1024), 3) if db_path.exists() else 0.0
    table_counts = {}
    with sqlite3.connect(db_path) as con:
        objects = con.execute("SELECT type, name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name").fetchall()
        for obj_type, name in objects:
            if name.startswith('sqlite_'):
                continue
            try:
                table_counts[f'{name} ({obj_type})'] = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            except sqlite3.Error:
                table_counts[f'{name} ({obj_type})'] = -1
    return {
        'python_version': platform.python_version(),
        'platform': platform.platform(),
        'database_path': str(db_path.name),
        'database_size_mb': size_mb,
        'object_counts': table_counts,
    }
