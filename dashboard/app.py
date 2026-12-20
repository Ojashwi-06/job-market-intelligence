import sys
from pathlib import Path

import streamlit as st


# Ensure project modules are accessible.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from dashboard.database import clear_cache
from dashboard.views import overview, skills, salaries, companies, explorer, pipeline


st.set_page_config(
    page_title="Job Market Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        section[data-testid="stSidebar"] {
            width: 260px !important;
        }

        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            padding-left: 2rem;
            padding-right: 2rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.sidebar.title("Job Market Intelligence")

st.sidebar.caption(
    "Remote employment analytics"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Market Overview",
        "Skill Demand",
        "Salary Analytics",
        "Company Intelligence",
        "Job Explorer",
        "Pipeline Health",
    ],
    label_visibility="collapsed",
)

st.sidebar.divider()

if st.sidebar.button(
    "Refresh data",
    use_container_width=True,
):
    clear_cache()
    st.rerun()

st.sidebar.caption(
    "Query cache: 5 minutes"
)

st.sidebar.divider()

st.sidebar.caption(
    "Data source: Himalayas API"
)

st.sidebar.caption(
    "PostgreSQL · Airflow · Streamlit"
)


try:

    if page == "Market Overview":
        overview.render()

    elif page == "Skill Demand":
        skills.render()
    elif page == "Salary Analytics":
        salaries.render()
    elif page == "Company Intelligence":
        companies.render()
    elif page == "Job Explorer":
        explorer.render()
    elif page == "Pipeline Health":
        pipeline.render()
    else:
        st.header(page)
        st.info(
            "This analytical page will be "
            "implemented in the upcoming lessons."
        )

except Exception:
    st.error(
        "Unable to load dashboard data. "
        "Check PostgreSQL connectivity and "
        "the application terminal."
    )

    raise