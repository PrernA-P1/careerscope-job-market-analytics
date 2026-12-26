import streamlit as st
from analysis.job_analysis import filter_jobs, summarize
from pages.common import heading, options, table, money_column, plot
from visualizations.charts import bar

def render(df, profile, dark):
    heading('MARKET / SEARCH','Job market analysis','Search the synthetic historical dataset.')
    if st.button('Reset filters'):
        st.session_state.market_revision=st.session_state.get('market_revision',0)+1
        st.rerun()
    revision=st.session_state.get('market_revision',0)
    filters={}
    for i,col in enumerate(st.columns(3)):
        keys=[('job_title','Role'),('company','Company'),('city','City'),
              ('state','State'),('country','Country'),('education','Education'),
              ('work_mode','Work mode'),('employment_type','Employment type'),('experience','Experience years')]
        for key,label in keys[i::3]:
            filters[key]=col.multiselect(label,options(df,key),key=f'market_{revision}_{key}')
    skills=st.text_input('Required skills, comma separated',key=f'market_{revision}_skills')
    a,b=st.columns(2)
    low=a.number_input('Minimum salary (INR)',min_value=0,value=0,step=50000,key=f'low_{revision}')
    high=b.number_input('Maximum salary (INR)',min_value=0,value=0,step=50000,key=f'high_{revision}')
    dates=st.date_input('Posting date range',value=(),key=f'dates_{revision}')
    if high and high<low:
        st.error('Maximum salary must be at least the minimum.')
        return
    data=filter_jobs(df,filters,skills,low,high or None,str(dates[0]) if dates else None,
                     str(dates[-1]) if len(dates)>1 else None)
    from utils.source_labels import attach_source_labels
    data=attach_source_labels(data)
    from auth.auth_service import get_current_user
    user = get_current_user()
    if user and (any(filters.values()) or skills or low or high or dates):
        from utils.activity_logger import log_activity
        sig = str((sorted((k, tuple(v)) for k, v in filters.items()), skills, low, high, str(dates)))
        if st.session_state.get('_last_market_search_sig') != sig:
            log_activity(user['user_id'], 'job_search', 'Job Market Analysis', {'results': int(len(data))})
            st.session_state['_last_market_search_sig'] = sig
    st.write(f'{len(data):,} matching postings')
    if not data.empty:
        plot(bar(summarize(data,'job_title'),'postings','job_title',dark))
        table(money_column(data.head(200).drop(columns=['description','application_url'])))
        st.download_button('Download filtered CSV',data.to_csv(index=False),'job_results.csv','text/csv')
        with st.expander('Optional monthly projection'):
            st.caption('Linear trend on synthetic monthly counts. This is a demonstration, not a market forecast.')
            if st.button('Calculate projection'):
                from analysis.forecast import forecast
                from visualizations.charts import style
                import plotly.express as px
                import pandas as pd
                try:
                    history,future,mae=forecast(data)
                    history['series']='Observed'; future['series']='Projected'
                    plot(style(px.line(pd.concat([history,future]),x='month',y='postings',color='series'),dark))
                    st.write(f'Last-three-month holdout MAE: {mae:.1f} postings')
                except ValueError as exc:
                    st.info(str(exc))



if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Job Market Analysis')
