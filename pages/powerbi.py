import streamlit as st
from config import ROOT
from pages.common import heading

def render(df, profile, dark):
    heading('BUSINESS INTELLIGENCE / EXPORT','Power BI integration','Import the prepared star schema into Power BI Desktop.')
    st.markdown((ROOT/'powerbi/data_model.md').read_text(encoding='utf-8'))
    st.markdown((ROOT/'powerbi/dax_measures.md').read_text(encoding='utf-8'))
    st.download_button('Download theme', (ROOT/'powerbi/theme.json').read_bytes(),'theme.json','application/json')
    st.caption('CSV tables are in powerbi/datasets. The package contains no PBIX file.')


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Power BI Integration')
