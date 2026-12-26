import re
import streamlit as st
from database.db_manager import query
from database.migrations import PRIVATE_PLATFORM_TABLES
from sql_queries.catalog import QUERIES
from pages.common import heading, table

_PRIVATE_TABLE_RE = re.compile(
    r'\b(' + '|'.join(re.escape(t) for t in PRIVATE_PLATFORM_TABLES) + r')\b',
    re.IGNORECASE,
)


def _check_safe_sql(sql: str) -> None:
    match = _PRIVATE_TABLE_RE.search(sql or '')
    if match:
        raise ValueError(f'Access to private platform table "{match.group(1)}" is not permitted in SQL Analytics.')


def render(df, profile, dark):
    heading('DATA WORKSPACE / SQL','SQL analytics','Explore the SQLite sample with editable read-only queries.')
    with st.expander('Database schema'):
        st.code('companies ──< jobs >── locations\njobs ──< job_skills >── skills\njob_records (joined view)',language=None)
    name=st.selectbox('Business question',list(QUERIES))
    sql=st.text_area('SQL query',QUERIES[name],height=180,key='query_'+name)
    if st.button('Run query',type='primary'):
        try:
            _check_safe_sql(sql)
            result=query(sql)
            table(result)
            st.download_button('Download results',result.to_csv(index=False),'query.csv','text/csv')
        except Exception as exc:
            st.error(f'Query failed: {exc}')
    st.caption('Results are limited to 10,000 rows.')


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('SQL Analytics')
