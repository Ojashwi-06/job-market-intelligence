import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.database import (
    get_company_intelligence,
    get_job_explorer,
)

from dashboard.components.charts import (
    PALETTE,
    style_chart,
)


def render():

    st.header("Company Intelligence")

    st.caption(
        "Company-level hiring activity, technical skill "
        "requirements and salary transparency."
    )

    companies = get_company_intelligence().copy()
    jobs = get_job_explorer().copy()

    if companies.empty or jobs.empty:
        st.warning("No company data available.")
        return

    numeric_columns = [
        "total_jobs",
        "india_jobs",
        "distinct_skills",
        "salary_disclosure_pct",
    ]

    for column in numeric_columns:
        companies[column] = pd.to_numeric(
            companies[column],
            errors="coerce",
        )

    total_companies = len(companies)
    total_jobs = len(jobs)

    india_companies = int(
        (companies["india_jobs"] > 0).sum()
    )

    repeat_companies = int(
        (companies["total_jobs"] > 1).sum()
    )

    # ----------------------------------
    # KPI metrics
    # ----------------------------------

    columns = st.columns(5)

    columns[0].metric(
        "Total Companies",
        f"{total_companies:,}",
        border=True,
    )

    columns[1].metric(
        "Job Listings",
        f"{total_jobs:,}",
        border=True,
    )

    columns[2].metric(
        "India-Eligible Companies",
        india_companies,
        border=True,
    )

    columns[3].metric(
        "Multi-Listing Companies",
        repeat_companies,
        border=True,
    )

    columns[4].metric(
        "Listings per Company",
        f"{total_jobs / total_companies:.2f}",
        border=True,
    )

    st.divider()

    # ----------------------------------
    # Company ranking filters
    # ----------------------------------

    st.subheader("Company Hiring Activity")

    left, right = st.columns(2)

    with left:

        top_n = st.slider(
            "Number of companies",
            min_value=5,
            max_value=25,
            value=10,
            step=5,
        )

    with right:

        ranking = st.selectbox(
            "Rank companies by",
            [
                "Total job listings",
                "India-eligible listings",
                "Technical skill diversity",
            ],
        )

    ranking_columns = {
        "Total job listings": "total_jobs",
        "India-eligible listings": "india_jobs",
        "Technical skill diversity": "distinct_skills",
    }

    rank_column = ranking_columns[ranking]

    ranked = (
        companies.sort_values(
            [rank_column, "company_name"],
            ascending=[False, True],
        )
        .head(top_n)
        .sort_values(rank_column)
    )

    fig = px.bar(
        ranked,
        x=rank_column,
        y="company_name",
        orientation="h",
        text=rank_column,
        color=rank_column,
        color_continuous_scale=[
            "#C5D9E9",
            "#7196BA",
            "#527DAA",
        ],
        hover_data=[
            "total_jobs",
            "india_jobs",
            "distinct_skills",
        ],
        labels={
            "company_name": "Company",
            rank_column: ranking,
            "total_jobs": "Total listings",
            "india_jobs": "India eligible",
            "distinct_skills": "Unique skills",
        },
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
    )

    fig.update_layout(
        title=f"Top Companies — {ranking}",
        coloraxis_showscale=False,
        yaxis_title=None,
    )

    fig.update_yaxes(showgrid=False)

    fig.update_xaxes(
        range=[
            0,
            max(ranked[rank_column].max() * 1.2, 1),
        ]
    )

    st.plotly_chart(
        style_chart(
            fig,
            height=max(420, top_n * 30),
        ),
        use_container_width=True,
        theme=None,
    )
    # ----------------------------------
    # Hiring and skill diversity
    # ----------------------------------

    st.divider()
    st.subheader("Hiring Activity and Skill Diversity")

    left, right = st.columns(2)

    with left:

        min_jobs = st.slider(
            "Minimum listings per company",
            min_value=1,
            max_value=max(
                2,
                int(companies["total_jobs"].max()),
            ),
            value=2,
        )

    with right:

        comparison_limit = st.slider(
            "Companies to compare",
            min_value=5,
            max_value=25,
            value=15,
            step=5,
        )

    active = (
        companies[
            companies["total_jobs"] >= min_jobs
        ]
        .sort_values(
            ["total_jobs", "distinct_skills", "company_name"],
            ascending=[False, False, True],
        )
        .head(comparison_limit)
        .iloc[::-1]
        .copy()
    )

    if not active.empty:

        fig = go.Figure()

        # Connecting lines

        for _, row in active.iterrows():

            fig.add_trace(
                go.Scatter(
                    x=[
                        row["total_jobs"],
                        row["distinct_skills"],
                    ],
                    y=[
                        row["company_name"],
                        row["company_name"],
                    ],
                    mode="lines",
                    line=dict(
                        color="#D6DDE5",
                        width=3,
                    ),
                    showlegend=False,
                    hoverinfo="skip",
                )
            )

        # Job listing markers

        fig.add_trace(
            go.Scatter(
                x=active["total_jobs"],
                y=active["company_name"],
                mode="markers+text",
                name="Job listings",
                marker=dict(
                    size=12,
                    color=PALETTE[0],
                    line=dict(
                        color="#FFFFFF",
                        width=1,
                    ),
                ),
                text=active["total_jobs"],
                textposition="top center",
                textfont=dict(
                    color="#527DAA",
                    size=11,
                ),
                customdata=active["india_jobs"],
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Job listings: %{x}<br>"
                    "India eligible: %{customdata}"
                    "<extra></extra>"
                ),
            )
        )

        # Technical skill markers

        fig.add_trace(
            go.Scatter(
                x=active["distinct_skills"],
                y=active["company_name"],
                mode="markers+text",
                name="Unique detected skills",
                marker=dict(
                    size=12,
                    color=PALETTE[2],
                    symbol="diamond",
                    line=dict(
                        color="#FFFFFF",
                        width=1,
                    ),
                ),
                text=active["distinct_skills"],
                textposition="bottom center",
                textfont=dict(
                    color="#438779",
                    size=11,
                ),
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Unique detected skills: %{x}"
                    "<extra></extra>"
                ),
            )
        )

        maximum = max(
            active["total_jobs"].max(),
            active["distinct_skills"].max(),
            1,
        )

        fig.update_layout(
            title="Company Hiring and Skill Diversity",
            xaxis_title="Count",
            yaxis_title=None,
        )

        fig.update_xaxes(
            range=[-0.8, maximum * 1.15],
            dtick=max(1, int(maximum / 10)),
        )

        fig.update_yaxes(
            showgrid=False,
            automargin=True,
            categoryorder="array",
            categoryarray=active["company_name"].tolist(),
        )

        fig = style_chart(
            fig,
            height=max(420, len(active) * 38 + 130),
        )

        fig.update_layout(
            margin=dict(
                l=160,
                r=40,
                t=90,
                b=65,
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5,
            ),
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            theme=None,
        )

        st.caption(
            "Blue circles represent collected job listings. "
            "Green diamonds represent unique detected skills "
            "across those listings. The connecting lines "
            "are visual guides, not measures of performance."
        )

    else:

        st.info(
            "No companies match the selected threshold."
        )
    # ----------------------------------
    # Salary transparency
    # ----------------------------------

    st.divider()
    st.subheader("Company Salary Transparency")

    transparency = (
        companies[companies["total_jobs"] >= 2]
        .sort_values(
            ["total_jobs", "company_name"],
            ascending=[False, True],
        )
        .head(15)
        .sort_values("salary_disclosure_pct")
    )

    if not transparency.empty:

        fig = go.Figure()

        fig.add_trace(
            go.Bar(
                x=transparency["salary_disclosure_pct"],
                y=transparency["company_name"],
                name="Disclosed",
                orientation="h",
                marker_color=PALETTE[2],
                customdata=transparency["total_jobs"],
                hovertemplate=(
                    "%{y}<br>"
                    "Disclosed: %{x:.1f}%<br>"
                    "Total listings: %{customdata}"
                    "<extra></extra>"
                ),
            )
        )

        fig.add_trace(
            go.Bar(
                x=100 - transparency[
                    "salary_disclosure_pct"
                ],
                y=transparency["company_name"],
                name="Not disclosed",
                orientation="h",
                marker_color="#D8D9DF",
                hovertemplate=(
                    "%{y}<br>"
                    "Not disclosed: %{x:.1f}%"
                    "<extra></extra>"
                ),
            )
        )

        fig.update_layout(
            title="Salary Disclosure by Company",
            barmode="stack",
            xaxis_title="Share of listings",
        )

        fig.update_xaxes(
            range=[0, 100],
            ticksuffix="%",
        )

        fig.update_yaxes(showgrid=False)

        st.plotly_chart(
            style_chart(fig, height=480),
            use_container_width=True,
            theme=None,
        )

        st.caption(
            "Includes up to 15 companies ranked by "
            "listing count, with at least two listings each. "
            "Small samples can produce extreme percentages."
        )

    else:

        st.info(
            "Insufficient data for company comparisons."
        )

    # ----------------------------------
    # Individual company profile
    # ----------------------------------

    st.divider()
    st.subheader("Explore a Company")

    company_options = (
        companies["company_name"]
        .dropna()
        .drop_duplicates()
        .sort_values()
        .tolist()
    )

    selected_company = st.selectbox(
        "Select a company",
        company_options,
        index=None,
        placeholder="Search for a company...",
    )

    if selected_company is not None:

        company_jobs = jobs[
            jobs["company_name"] == selected_company
        ].copy()

        company_skills = (
            company_jobs["skills"]
            .explode()
            .dropna()
            .value_counts()
            .rename_axis("skill")
            .reset_index(name="mentions")
        )

        columns = st.columns(3)

        columns[0].metric(
            "Job Listings",
            len(company_jobs),
            border=True,
        )

        columns[1].metric(
            "India Eligible",
            int(
                company_jobs["india_eligible"]
                .fillna(False)
                .sum()
            ),
            border=True,
        )

        columns[2].metric(
            "Unique Skills",
            len(company_skills),
            border=True,
        )

        left, right = st.columns([3, 2])

        with left:

            st.markdown("**Collected job listings**")

            display = company_jobs[
                [
                    "title",
                    "employment_type",
                    "india_eligible",
                    "application_link",
                ]
            ]

            st.dataframe(
                display,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "title": "Job Title",
                    "employment_type": "Employment",
                    "india_eligible": "India Eligible",
                    "application_link":
                        st.column_config.LinkColumn(
                            "Application",
                            display_text="View listing",
                        ),
                },
            )

        with right:

            st.markdown("**Detected technical skills**")

            if not company_skills.empty:

                top = (
                    company_skills.head(10)
                    .sort_values("mentions")
                )

                fig = px.bar(
                    top,
                    x="mentions",
                    y="skill",
                    orientation="h",
                    color_discrete_sequence=[
                        PALETTE[2]
                    ],
                    labels={
                        "mentions": "Listings",
                        "skill": "Skill",
                    },
                )

                fig.update_yaxes(showgrid=False)

                st.plotly_chart(
                    style_chart(fig, height=350),
                    use_container_width=True,
                    theme=None,
                )

            else:

                st.info(
                    "No technical skills detected."
                )

    # ----------------------------------
    # Company intelligence table
    # ----------------------------------

    st.divider()
    st.subheader("Company Intelligence Dataset")

    table = companies[
        [
            "company_name",
            "total_jobs",
            "india_jobs",
            "distinct_skills",
            "salary_disclosure_pct",
        ]
    ].sort_values(
        "total_jobs",
        ascending=False,
    )

    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "company_name": "Company",
            "total_jobs": "Job Listings",
            "india_jobs": "India Eligible",
            "distinct_skills": "Unique Skills",
            "salary_disclosure_pct":
                st.column_config.ProgressColumn(
                    "Salary Disclosure",
                    min_value=0,
                    max_value=100,
                    format="%.1f%%",
                ),
        },
    )

    st.download_button(
        label="Download company data",
        data=table.to_csv(index=False).encode("utf-8"),
        file_name="company_intelligence.csv",
        mime="text/csv",
    )

    st.divider()

    st.caption(
        "Source: Himalayas API and PostgreSQL analytical "
        "views. Hiring activity represents collected "
        "listings, not total company vacancies. "
        "Application links may refer to expired listings."
    )