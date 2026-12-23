import streamlit as st
import plotly.express as px
from config import COLS
from utils.data_cleaning import quality, clean
from utils.excel_handler import read_file, workbook
from pages.common import heading, cards, table, plot
from visualizations.charts import style

def render(df, profile, dark):
    heading('DATA WORKSPACE / IMPORT','Excel data explorer','Preview and clean a copy of an Excel or CSV file.')
    file=st.file_uploader('Upload .xlsx or .csv',type=['xlsx','csv'])
    if file:
        try:
            df=read_file(file)
        except Exception as exc:
            st.error(f'Could not read file: {exc}')
            return
    else:
        st.caption('Showing the bundled synthetic dataset.')
    q=quality(df)
    cards([('Records',str(q['records'])),('Missing cells',str(q['missing'])),
           ('Duplicates',str(q['duplicates'])),('Invalid rows',str(q['invalid'])),
           ('Completeness',f"{q['completeness']:.1f}%")])
    table(df.head(100))
    absent=set(COLS)-set(df)
    if absent:
        st.warning('Missing columns: '+', '.join(sorted(absent)))
        return
    cleaned=clean(df)
    st.subheader('Cleaning preview')
    st.write(f'{len(df):,} original rows → {len(cleaned):,} cleaned rows')
    if cleaned.empty:
        st.warning('No valid rows remain.')
        return
    col=st.selectbox('Filter field',['None','city','job_title','company','work_mode'])
    if col!='None':
        vals=st.multiselect('Values',sorted(cleaned[col].unique()))
        if vals:
            cleaned=cleaned[cleaned[col].isin(vals)]
    cleaned=cleaned.sort_values(st.selectbox('Sort by',['posting_date','company','city','max_salary']))
    table(cleaned.head(100))
    pivot=cleaned.groupby(['city','job_title']).size().unstack(fill_value=0)
    st.subheader('City × role summary')
    st.dataframe(pivot,width='stretch')
    fig=style(px.bar(cleaned.groupby('city').size().reset_index(name='postings'),x='city',y='postings'),dark)
    plot(fig)
    st.download_button('Download cleaned Excel',workbook({'Jobs':cleaned,'City role summary':pivot.reset_index()}),'cleaned_jobs.xlsx')
    st.download_button('Download filtered CSV',cleaned.to_csv(index=False),'jobs.csv','text/csv')
    st.download_button('Download chart HTML',fig.to_html(),'city_chart.html','text/html')


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Excel Data Explorer')
