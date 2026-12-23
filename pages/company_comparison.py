import streamlit as st
from analysis.job_analysis import summarize
from analysis.skills_analysis import demand
from pages.common import heading, options, table, plot, money_column
from visualizations.charts import bar, style
import plotly.express as px

def render(df, profile, dark):
    heading('MARKET / COMPANIES','Company comparison','Compare fictional employers in the sample dataset.')
    companies=options(df,'company')
    selected=st.multiselect('Companies',companies,default=companies[:3])
    data=df[df.company.isin(selected)]
    if data.empty:
        st.info('Select companies to compare.')
        return
    summary=summarize(data,'company')
    bounds=data.groupby('company').agg(min_salary=('min_salary','min'),max_salary=('max_salary','max'),
                                      average_experience=('experience','mean')).reset_index()
    summary=summary.merge(bounds,on='company')
    plot(bar(summary,'company','postings',dark))
    table(money_column(summary))
    table(demand(data,'company').head(100))
    trend=data.assign(month=data.posting_date.str[:7]).groupby(['month','company']).size().reset_index(name='postings')
    plot(style(px.line(trend,x='month',y='postings',color='company'),dark))
    table(data.groupby(['company','education','work_mode','experience']).size().reset_index(name='postings'))
    table(summarize(data,['company','city']))



if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Company Comparison')
