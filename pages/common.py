import streamlit as st
from analysis.salary_analysis import inr

def heading(kicker, title, subtitle):
    st.markdown(f'<div class="eyebrow">{kicker}</div>', unsafe_allow_html=True)
    st.title(title)
    st.caption(subtitle)

def cards(items):
    for offset in range(0,len(items),4):
        subset=items[offset:offset+4]
        for col,(label,value) in zip(st.columns(len(subset)),subset):
            col.markdown(f'<div class="metric-card"><span>{label}</span><strong>{value}</strong></div>', unsafe_allow_html=True)

def options(df,col):
    return sorted(df[col].dropna().unique().tolist())

def plot(fig):
    st.plotly_chart(fig, width='stretch')

def table(df):
    st.dataframe(df, width='stretch', hide_index=True)

def money_column(df):
    result=df.copy()
    for c in ['min_salary','max_salary','average_salary','mid_salary']:
        if c in result:
            result[c]=result[c].map(inr)
    return result


def render(df, profile, dark):
    from analysis.job_analysis import summarize
    from visualizations.charts import bar
    heading('WORKSPACE / SHARED COMPONENTS', 'Common', 'Explore shared filters, cards, charts and tables using sample postings.')
    group = st.selectbox('Group postings by', ['job_title', 'company', 'city', 'industry'])
    values = st.multiselect('Filter groups', options(df, group))
    selected = df[df[group].isin(values)] if values else df
    cards([('Postings', f'{len(selected):,}'), ('Companies', str(selected.company.nunique()))])
    summary = summarize(selected, group)
    plot(bar(summary, group, 'postings', dark))
    table(money_column(summary))


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Common')
