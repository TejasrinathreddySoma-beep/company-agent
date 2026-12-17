"""Entry point: streamlit run app.py"""
import os

import streamlit as st

pages = [st.Page("hr_app.py", title="HR/IT Assistant", icon="🧑‍💼", default=True)]
# Off in Docker: this page needs Google credentials and a local index from your machine.
if os.getenv("ENABLE_PERSONAL_PAGE", "true").lower() == "true":
    pages.append(st.Page("personal_app.py", title="Documents, Gmail and Calendar", icon="🏢"))

st.navigation(pages).run()
