import streamlit as st
import plotly.express as px
from analysis.job_analysis import summarize
from analysis.matching_engine import match_jobs
from analysis.skills_analysis import demand
from pages.common import heading, options, table, plot, money_column
from visualizations.charts import bar, style

def render(df, profile, dark):
    heading('MARKET / GEOGRAPHY','Location analysis','Compare opportunities across cities using your saved profile.')
    cities=st.multiselect('Cities',options(df,'city'),default=options(df,'city'))
    data=df[df.city.isin(cities)]
    if data.empty:
        st.info('Select at least one city.')
        return
    scored=match_jobs(data,profile)
    summary=summarize(data,'city').merge(scored[scored.match_score>=70].groupby('city').size().rename('matches'),
                                         on='city',how='left').fillna({'matches':0})
    plot(bar(summary,'city','postings',dark))
    table(money_column(summary))
    trend=data.assign(month=data.posting_date.str[:7]).groupby(['month','city']).size().reset_index(name='postings')
    plot(style(px.line(trend,x='month',y='postings',color='city'),dark))
    st.caption('Matches count scores of at least 70%.')
    city=st.selectbox('Inspect city',cities)
    sub=data[data.city==city]
    table(demand(sub).head(10))
    table(sub.groupby('company').size().reset_index(name='postings').nlargest(5,'postings'))
    plot(bar(summarize(sub,'job_title'),'postings','job_title',dark))



if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Location Analysis')
