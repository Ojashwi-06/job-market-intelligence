import pandas as pd
import streamlit as st

from dashboard.database import get_job_explorer


def normalize_list(value):
    """Convert database array values into Python lists."""

    if isinstance(value, (list, tuple)):
        return list(value)

    if hasattr(value, "tolist"):
        result = value.tolist()

        if isinstance(result, list):
            return result

    return []


def render():

    st.header("Job Explorer")

    st.caption(
        "Search, filter and explore collected "
        "remote job opportunities."
    )

    jobs = get_job_explorer().copy()

    if jobs.empty:
        st.warning("No job listings available.")
        return

    # ----------------------------------
    # Prepare data
    # ----------------------------------

    numeric_columns = [
        "annual_min_salary",
        "annual_max_salary",
        "annual_avg_salary",
        "skill_count",
    ]

    for column in numeric_columns:

        jobs[column] = pd.to_numeric(
            jobs[column],
            errors="coerce",
        )

    jobs["skills"] = jobs["skills"].apply(
        normalize_list
    )

    jobs["seniority"] = jobs["seniority"].apply(
        normalize_list
    )

    jobs["location_restrictions"] = (
        jobs["location_restrictions"]
        .apply(normalize_list)
    )

    jobs["employment_type"] = (
        jobs["employment_type"]
        .fillna("Not specified")
    )

    jobs["published_at"] = pd.to_datetime(
        jobs["published_at"],
        errors="coerce",
        utc=True,
    )

    jobs["expires_at"] = pd.to_datetime(
        jobs["expires_at"],
        errors="coerce",
        utc=True,
    )

    now = pd.Timestamp.now(tz="UTC")

    jobs["listing_status"] = "Not marked expired"

    jobs.loc[
        jobs["expires_at"].isna(),
        "listing_status",
    ] = "Expiry unknown"

    jobs.loc[
        jobs["expires_at"].notna()
        & (jobs["expires_at"] <= now),
        "listing_status",
    ] = "Expired"

    total_jobs = len(jobs)

    # ----------------------------------
    # Search and filters
    # ----------------------------------

    st.subheader("Search and Filters")

    search = st.text_input(
        "Search job title or company",
        placeholder=(
            "e.g. Data Engineer, Python Developer..."
        ),
    )

    left, middle, right = st.columns(3)

    with left:

        location = st.selectbox(
            "Location eligibility",
            [
                "All listings",
                "India eligible",
                "Worldwide",
            ],
        )

    with middle:

        employment_options = sorted(
            jobs["employment_type"].unique()
        )

        employment = st.multiselect(
            "Employment type",
            employment_options,
            placeholder="All employment types",
        )

    with right:

        status = st.selectbox(
            "Listing status",
            [
                "All listings",
                "Not marked expired",
                "Expiry unknown",
                "Expired",
            ],
        )

    # ----------------------------------
    # Skill filters
    # ----------------------------------

    skill_options = sorted({
        skill
        for skill_list in jobs["skills"]
        for skill in skill_list
        if isinstance(skill, str)
    })

    left, right = st.columns([3, 1])

    with left:

        selected_skills = st.multiselect(
            "Technical skills",
            skill_options,
            placeholder="Select required skills",
        )

    with right:

        skill_match = st.radio(
            "Skill matching",
            [
                "Match any",
                "Match all",
            ],
            horizontal=True,
        )

    # ----------------------------------
    # Additional filters
    # ----------------------------------

    with st.expander("Additional filters"):

        left, right = st.columns(2)

        with left:

            seniority_options = sorted({
                level
                for levels in jobs["seniority"]
                for level in levels
                if isinstance(level, str)
            })

            selected_seniority = st.multiselect(
                "Seniority",
                seniority_options,
                placeholder="All seniority levels",
            )

        with right:

            company_options = sorted(
                jobs["company_name"]
                .dropna()
                .unique()
            )

            selected_companies = st.multiselect(
                "Companies",
                company_options,
                placeholder="All companies",
            )

        left, right = st.columns(2)

        with left:

            disclosed_only = st.checkbox(
                "Only listings with disclosed salary"
            )

        with right:

            currency_options = sorted(
                jobs["currency"]
                .dropna()
                .unique()
            )

            currency = st.selectbox(
                "Salary currency",
                ["All currencies"] + currency_options,
            )

        minimum_salary = 0

        if currency != "All currencies":

            minimum_salary = st.number_input(
                f"Minimum annual salary ({currency})",
                min_value=0,
                value=0,
                step=5000,
            )

        valid_dates = jobs["published_at"].dropna()

        date_range = None

        if not valid_dates.empty:

            min_date = valid_dates.min().date()
            max_date = valid_dates.max().date()

            date_range = st.date_input(
                "Publication date range (UTC)",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
            )

    # ----------------------------------
    # Apply filters
    # ----------------------------------

    filtered = jobs.copy()

    if search.strip():

        keyword = search.strip()

        title_match = (
            filtered["title"]
            .fillna("")
            .str.contains(
                keyword,
                case=False,
                regex=False,
            )
        )

        company_match = (
            filtered["company_name"]
            .fillna("")
            .str.contains(
                keyword,
                case=False,
                regex=False,
            )
        )

        filtered = filtered[
            title_match | company_match
        ]

    if location == "India eligible":

        filtered = filtered[
            filtered["india_eligible"]
            .fillna(False)
        ]

    elif location == "Worldwide":

        filtered = filtered[
            filtered["is_worldwide"]
            .fillna(False)
        ]

    if employment:

        filtered = filtered[
            filtered["employment_type"]
            .isin(employment)
        ]

    if status != "All listings":

        filtered = filtered[
            filtered["listing_status"] == status
        ]

    if selected_skills:

        required = set(selected_skills)

        if skill_match == "Match all":

            mask = filtered["skills"].apply(
                lambda skills: required.issubset(
                    set(skills)
                )
            )

        else:

            mask = filtered["skills"].apply(
                lambda skills: bool(
                    required.intersection(skills)
                )
            )

        filtered = filtered.loc[mask.astype(bool)]

    if selected_seniority:

        selected_levels = set(selected_seniority)

        mask = filtered["seniority"].apply(
            lambda levels: bool(
                selected_levels.intersection(levels)
            )
        )

        filtered = filtered.loc[mask.astype(bool)]

    if selected_companies:

        filtered = filtered[
            filtered["company_name"]
            .isin(selected_companies)
        ]

    if disclosed_only:

        filtered = filtered[
            filtered["salary_disclosed"]
            .fillna(False)
        ]

    if currency != "All currencies":

        filtered = filtered[
            filtered["currency"] == currency
        ]

        if minimum_salary > 0:

            filtered = filtered[
                filtered["annual_avg_salary"]
                >= minimum_salary
            ]

    if (
        isinstance(date_range, (tuple, list))
        and len(date_range) == 2
    ):

        start_date, end_date = date_range

        published_dates = (
            filtered["published_at"].dt.date
        )

        filtered = filtered[
            (published_dates >= start_date)
            & (published_dates <= end_date)
        ]

    # ----------------------------------
    # Result metrics
    # ----------------------------------

    st.divider()

    columns = st.columns(4)

    columns[0].metric(
        "Total Listings",
        f"{total_jobs:,}",
        border=True,
    )

    columns[1].metric(
        "Matching Listings",
        f"{len(filtered):,}",
        border=True,
    )

    columns[2].metric(
        "Matching Companies",
        filtered["company_name"].nunique(),
        border=True,
    )

    columns[3].metric(
        "India Eligible",
        int(
            filtered["india_eligible"]
            .fillna(False)
            .sum()
        ),
        border=True,
    )

    if filtered.empty:

        st.info(
            "No listings match your selected filters. "
            "Try removing some filters."
        )

        return

    # ----------------------------------
    # Sorting
    # ----------------------------------

    st.subheader("Matching Job Listings")

    sort_options = {
        "Most recently published":
            ("published_at", False),

        "Oldest published":
            ("published_at", True),

        "Most detected skills":
            ("skill_count", False),

        "Company name":
            ("company_name", True),
    }

    # Salary sorting is only available
    # when a single currency is selected.

    if currency != "All currencies":

        sort_options["Highest annual salary"] = (
            "annual_avg_salary",
            False,
        )

        sort_options["Lowest annual salary"] = (
            "annual_avg_salary",
            True,
        )

    sort_choice = st.selectbox(
        "Sort results",
        list(sort_options.keys()),
    )

    sort_column, ascending = sort_options[
        sort_choice
    ]

    filtered = filtered.sort_values(
        sort_column,
        ascending=ascending,
        na_position="last",
    )

    # ----------------------------------
    # Salary display formatting
    # ----------------------------------

    def format_salary(row):

        value = row["annual_avg_salary"]
        currency_code = row["currency"]

        if pd.isna(value) or pd.isna(currency_code):

            return "Not available"

        return f"{currency_code} {value:,.0f}"

    filtered["annual_salary"] = filtered.apply(
        format_salary,
        axis=1,
    )

    filtered["skills_display"] = (
        filtered["skills"]
        .apply(lambda values: ", ".join(map(str, values)))
    )

    # ----------------------------------
    # Interactive result table
    # ----------------------------------

    display_columns = [
        "title",
        "company_name",
        "employment_type",
        "annual_salary",
        "india_eligible",
        "skills_display",
        "published_at",
        "listing_status",
        "application_link",
    ]

    display = filtered[display_columns].copy()

    st.dataframe(
        display,
        hide_index=True,
        use_container_width=True,
        height=500,
        column_config={
            "title": st.column_config.TextColumn(
                "Job Title",
                width="large",
            ),

            "company_name": "Company",

            "employment_type": "Employment",

            "annual_salary": "Annual Salary",

            "india_eligible":
                st.column_config.CheckboxColumn(
                    "India Eligible"
                ),

            "skills_display":
                st.column_config.TextColumn(
                    "Detected Skills",
                    width="large",
                ),

            "published_at":
                st.column_config.DatetimeColumn(
                    "Published (UTC)",
                    format="DD MMM YYYY",
                ),

            "listing_status": "Listing Status",

            "application_link":
                st.column_config.LinkColumn(
                    "Application",
                    display_text="View listing",
                ),
        },
    )

    st.caption(
        f"Showing {len(filtered):,} matching listings "
        f"out of {total_jobs:,} collected listings."
    )

    # ----------------------------------
    # CSV export
    # ----------------------------------

    export = filtered.drop(
        columns=[
            "annual_salary",
            "skills_display",
        ],
        errors="ignore",
    ).copy()

    for column in [
        "skills",
        "seniority",
        "location_restrictions",
    ]:

        export[column] = export[column].apply(
            lambda values: ", ".join(map(str, values))
        )

    st.download_button(
        label="Download filtered listings (CSV)",
        data=export.to_csv(index=False).encode(
            "utf-8-sig"
        ),
        file_name="filtered_job_listings.csv",
        mime="text/csv",
    )

    # ----------------------------------
    # Individual job details
    # ----------------------------------

    st.divider()
    st.subheader("Explore a Job Listing")

    job_labels = {
        row["job_id"]: (
            f'{row["title"]} — {row["company_name"]}'
        )
        for _, row in filtered.iterrows()
    }

    selected_job = st.selectbox(
        "Select a listing",
        list(job_labels.keys()),
        format_func=lambda job_id: job_labels[job_id],
        index=None,
        placeholder="Choose a job to view details...",
    )

    if selected_job is not None:

        job = filtered.loc[
            filtered["job_id"] == selected_job
        ].iloc[0]

        with st.container(border=True):

            st.subheader(str(job["title"]))

            st.write(str(job["company_name"]))

            left, middle, right = st.columns(3)

            left.metric(
                "Employment",
                str(job["employment_type"]),
            )

            middle.metric(
                "Annual Salary",
                job["annual_salary"],
            )

            right.metric(
                "Detected Skills",
                len(job["skills"]),
            )

            st.markdown("**Location restrictions**")

            st.write(
                ", ".join(
                    map(str, job["location_restrictions"])
                )
                or "None specified"
            )

            st.markdown("**Seniority**")

            st.write(
                ", ".join(map(str, job["seniority"]))
                or "Not specified"
            )

            st.markdown("**Technical skills**")

            st.write(
                ", ".join(map(str, job["skills"]))
                or "No skills detected"
            )

            st.markdown("**Listing status**")

            st.write(job["listing_status"])

            if job["listing_status"] == "Expired":

                st.warning(
                    "This listing has passed its "
                    "recorded expiry date."
                )

            link = job["application_link"]

            if (
                isinstance(link, str)
                and link.startswith(
                    ("https://", "http://")
                )
            ):

                st.link_button(
                    "View original job listing",
                    link,
                )

    st.divider()

    st.caption(
        "Source: Himalayas API and PostgreSQL. "
        "Location eligibility and skill extraction "
        "are rule-based estimates. Salary amounts "
        "are annualized without currency conversion. "
        "Listing availability must be verified "
        "on the original application page."
    )