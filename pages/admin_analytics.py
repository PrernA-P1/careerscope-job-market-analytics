import streamlit as st
import plotly.express as px
from pages.common import heading, cards, table, plot, money_column
from analysis.job_analysis import summarize
from visualizations.charts import style

def render(df, profile, dark):
    heading('MARKET / AGGREGATE ANALYTICS', 'Admin Analytics',
            'Public demonstration of aggregate posting statistics. No user administration is available.')
    st.info('Public sample market aggregates are shown below. Authorized administrators can open **Prerna Super Admin** from the sidebar.')
    cards([('Postings', f'{len(df):,}'), ('Companies', str(df.company.nunique())),
           ('Cities', str(df.city.nunique())), ('Industries', str(df.industry.nunique()))])
    dimension = st.selectbox('Summarize by', ['source', 'industry', 'city', 'work_mode'])
    summary = summarize(df, dimension)
    plot(style(px.bar(summary, x=dimension, y='postings'), dark))
    table(money_column(summary))

if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Admin Analytics')
