import streamlit as st
from workspace import run_workspace


def home():
    run_workspace()


# Use only the CareerScope sidebar. Explicit navigation prevents Streamlit
# from treating every Python file in pages/ as a separate application page.
st.navigation([st.Page(home, title='CareerScope', default=True)], position='hidden').run()
