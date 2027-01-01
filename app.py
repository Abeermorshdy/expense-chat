import streamlit as st
import logs  # sets up logging
from sqlalchemy.exc import SQLAlchemyError

st.set_page_config(page_title="Technician Expenses", page_icon="🧾")
try:
    st.navigation([
        st.Page("views/chat.py", title="Report expense", default=True),
        st.Page("views/expenses.py", title="Saved expenses"),
    ]).run()
except SQLAlchemyError:
    st.error("Database problem: your last action may NOT be saved. "
             "Refresh, check the history, and tell the office if it is missing.")
