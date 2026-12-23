import streamlit as st
import plotly.express as px
from analysis.job_analysis import summarize
from analysis.statistical_analysis import salary_stats
from analysis.salary_analysis import inr
from pages.common import heading, cards, options, table, plot, money_column
from visualizations.charts import bar, style

def render(df, profile, dark):
    heading('MARKET / COMPENSATION','Salary analytics','Sample salary ranges are synthetic. Charts use range midpoints.')
    role=st.selectbox('Role',['All']+options(df,'job_title'))
    expected=st.number_input('Expected annual salary (INR)',min_value=0,value=int(profile['salary']),step=50000)
    data=df if role=='All' else df[df.job_title==role]
    stats,out=salary_stats(data)
    cards([('Mean midpoint',inr(stats.get('mean'))),('Median midpoint',inr(stats.get('median'))),
           ('Ranges meeting target',str(int(data.max_salary.ge(expected).sum()))),('IQR outliers',str(len(out)))])
    data=data.assign(mid_salary=(data.min_salary+data.max_salary)/2)
    plot(style(px.histogram(data,x='mid_salary',nbins=35),dark))
    dimension=st.selectbox('Compare by',['job_title','company','city','experience'])
    summary=summarize(data,dimension)
    plot(bar(summary,'average_salary',dimension,dark))
    table(money_column(summary))
    from analysis.skills_analysis import demand
    st.subheader('Salary by skill')
    table(money_column(demand(data)))
    st.subheader('Experience and salary')
    plot(style(px.scatter(data,x='experience',y='mid_salary',color='job_title',opacity=.5),dark))
    st.write('Correlation between experience and salary midpoint',
             round(data[['experience','mid_salary']].corr().iloc[0,1],3))
    if not out.empty:
        with st.expander('IQR flagged postings'):
            table(money_column(out.head(100)))
    st.caption('Missing salary ranges are excluded from midpoint calculations. Outliers use the 1.5 × IQR rule.')



if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Salary Analytics')
