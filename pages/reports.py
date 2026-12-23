import streamlit as st
from pages.common import heading, table
from utils.report_generator import report_tables, pdf_report
from utils.excel_handler import workbook

def render(df,profile,dark):
    heading('DELIVERABLES / EXPORT','Reports and downloads','Export a report using your saved profile and synthetic sample data.')
    tables=report_tables(df,profile)
    st.caption('Reports include your saved profile. Review it before sharing the files.')
    table(tables['Top matches'][['job_title','company','city','match_score']].head(20))
    st.download_button('Download Excel report',workbook(tables),'career_report.xlsx')
    st.download_button('Download PDF report',pdf_report(tables),'career_report.pdf','application/pdf')
    st.download_button('Download matches CSV',tables['Top matches'].to_csv(index=False),'matches.csv','text/csv')


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Reports and Downloads')
