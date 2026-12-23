import streamlit as st
from analysis.skills_analysis import demand
from pages.common import heading, plot, table, money_column, options
from visualizations.charts import bar, style
import plotly.express as px

def render(df, profile, dark):
    heading('MARKET / SKILLS','Skills demand intelligence','Counts indicate mentions in sample postings, and can overlap.')
    rank=demand(df)
    chosen=st.multiselect('Compare skills',rank.skill.tolist(),default=rank.skill.head(4).tolist())
    selected=rank[rank.skill.isin(chosen)] if chosen else rank
    plot(bar(selected,'postings','skill',dark))
    table(money_column(selected))
    dimension=st.selectbox('Break down demand by',['company','city','job_title','industry','month'])
    data=df.assign(month=df.posting_date.str[:7])
    detail=demand(data,dimension)
    if chosen:
        detail=detail[detail.skill.isin(chosen)]
    plot(style(px.line(detail.sort_values('month'),x='month',y='postings',color='skill'),dark)
         if dimension=='month' else bar(detail,dimension,'postings',dark,'skill'))
    table(money_column(detail.head(200)))
    combos=df.groupby('skills').size().reset_index(name='postings').nlargest(15,'postings')
    st.subheader('Frequent skill combinations')
    table(combos)



if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Skills Demand Intelligence')
