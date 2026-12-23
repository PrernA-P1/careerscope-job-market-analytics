import streamlit as st
from pages.common import heading, cards, options, plot, table, money_column
from analysis.job_analysis import summarize, filter_jobs
from analysis.salary_analysis import inr
from visualizations.charts import bar, style
import plotly.express as px

def render(df, profile, dark):
    heading('CAREERSCOPE / OVERVIEW','Job market dashboard','Explore the synthetic India job market demonstration.')
    st.info('Synthetic demonstration data. These records are not real vacancies.')
    filters={}
    with st.expander('Dashboard filters', expanded=True):
        for col,key,label in zip(st.columns(4),['city','job_title','industry','work_mode'],['City','Role','Industry','Work mode']):
            filters[key]=col.multiselect(label,options(df,key))
    data=filter_jobs(df,filters)
    if data.empty:
        st.warning('No records match these filters.')
        return
    mid=(data.min_salary+data.max_salary)/2
    cards([('Postings',f'{len(data):,}'),('Companies',str(data.company.nunique())),
           ('Mean salary midpoint',inr(mid.mean())),('Remote share',f"{data.work_mode.eq('Remote').mean():.1%}")])
    st.subheader('Demand overview')
    a,b=st.columns(2)
    with a:
        st.markdown('**Postings by role**')
        plot(bar(summarize(data,'job_title'),'postings','job_title',dark))
    with b:
        st.markdown('**Postings by city**')
        plot(bar(summarize(data,'city'),'city','postings',dark))
    trend=data.assign(month=data.posting_date.str[:7]).groupby('month').size().reset_index(name='postings')
    plot(style(px.line(trend,x='month',y='postings',markers=True),dark))
    st.caption(f"Latest sample posting: {df.posting_date.max()} · Source: synthetic generator")



if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Executive Dashboard')
