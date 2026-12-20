import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.database import (
    get_market_overview,
    get_daily_trends,
    get_skill_demand,
    get_job_explorer,
)

from dashboard.components.charts import (
    PALETTE,
    style_chart,
)


def render():

    st.header("Market Overview")

    st.caption(
        "An overview of remote job listings, "
        "employment trends and technical skill demand."
    )

    overview = get_market_overview()
    trends = get_daily_trends()
    skills = get_skill_demand()
    jobs = get_job_explorer()

    if overview.empty or jobs.empty:
        st.warning("No market data available.")
        return

    summary = overview.iloc[0]

    total_jobs = int(summary["total_jobs"])
    total_companies = int(summary["total_companies"])
    india_jobs = int(summary["india_eligible_jobs"])
    worldwide_jobs = int(summary["worldwide_jobs"])
    salary_pct = float(summary["salary_disclosure_pct"])

    # ----------------------------------
    # KPI metrics
    # ----------------------------------

    columns = st.columns(5)

    columns[0].metric(
        "Total Listings",
        f"{total_jobs:,}",
        border=True,
    )

    columns[1].metric(
        "Companies",
        f"{total_companies:,}",
        border=True,
    )

    columns[2].metric(
        "India Eligible",
        f"{india_jobs:,}",
        border=True,
    )

    columns[3].metric(
        "Worldwide Jobs",
        f"{worldwide_jobs:,}",
        border=True,
    )

    columns[4].metric(
        "Salary Disclosure",
        f"{salary_pct:.1f}%",
        border=True,
    )

    st.write("")

    # ----------------------------------
    # Publication trends
    # ----------------------------------

    left, right = st.columns([2, 1])

    with left:

        if not trends.empty:

            fig = go.Figure()

            fig.add_trace(
                go.Scatter(
                    x=trends["publication_date"],
                    y=trends["jobs_published"],
                    mode="lines+markers",
                    name="All listings",
                    line=dict(
                        color=PALETTE[0],
                        width=2.5,
                    ),
                    marker=dict(size=7),
                    fill="tozeroy",
                    fillcolor="rgba(113,150,186,0.18)",
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=trends["publication_date"],
                    y=trends["india_jobs"],
                    mode="lines+markers",
                    name="India eligible",
                    line=dict(
                        color=PALETTE[1],
                        width=2,
                    ),
                    marker=dict(size=6),
                )
            )

            fig.update_layout(
                title="Job Publication Trends",
                xaxis_title=None,
                yaxis_title="Job listings",
            )

            fig.update_yaxes(rangemode="tozero")

            st.plotly_chart(
                style_chart(fig, height=370),
                use_container_width=True,
                theme=None,
            )

            st.caption(
               "Publication dates of collected listings. "
               "Zero values may reflect gaps in data collection "
               "rather than an absence of market activity."
        )

        else:
            st.info("Publication trends unavailable.")

    # ----------------------------------
    # Location eligibility
    # ----------------------------------

    with right:

        fig = go.Figure(
            go.Pie(
                labels=[
                    "India eligible",
                    "Other listings",
                ],
                values=[
                    india_jobs,
                    total_jobs - india_jobs,
                ],
                hole=0.65,
                marker=dict(
                    colors=[
                        PALETTE[2],
                        PALETTE[0],
                    ],
                    line=dict(
                        color="#FFFFFF",
                        width=2,
                    ),
                ),
                textinfo="percent",
            )
        )

        fig.add_annotation(
            text=f"{india_jobs / total_jobs:.1%}",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=24),
        )

        fig.update_layout(
            title="India Eligibility",
        )

        st.plotly_chart(
            style_chart(fig, height=370),
            use_container_width=True,
            theme=None,
        )

    # ----------------------------------
    # Employment types
    # ----------------------------------

    left, right = st.columns([1, 1])

    with left:

        employment = (
            jobs["employment_type"]
            .fillna("Not specified")
            .value_counts()
            .rename_axis("employment_type")
            .reset_index(name="job_count")
        )

        fig = px.treemap(
            employment,
            path=["employment_type"],
            values="job_count",
            color="employment_type",
            color_discrete_sequence=PALETTE,
        )

        fig.update_traces(
            textinfo="label+value+percent root",
            marker=dict(
                line=dict(
                    color="#FFFFFF",
                    width=2,
                )
            ),
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Job listings: %{value}<br>"
                "Market share: %{percentRoot:.1%}"
                "<extra></extra>"
            ),
       )

        fig.update_layout(
            title="Employment Type Distribution",
        )

        st.plotly_chart(
            style_chart(fig, height=420),
            use_container_width=True,
            theme=None,
        )

    # ----------------------------------
    # Top skills lollipop chart
    # ----------------------------------

    with right:

        if not skills.empty:

            top_skills = (
                skills.sort_values(
                    "total_jobs",
                    ascending=False,
                )
                .head(10)
                .sort_values("total_jobs")
            )

            fig = go.Figure()

            for _, row in top_skills.iterrows():

                fig.add_trace(
                    go.Scatter(
                        x=[0, row["total_jobs"]],
                        y=[
                            row["skill_name"],
                            row["skill_name"],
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

            fig.add_trace(
                go.Scatter(
                    x=top_skills["total_jobs"],
                    y=top_skills["skill_name"],
                    mode="markers+text",
                    marker=dict(
                        size=12,
                        color=PALETTE[0],
                    ),
                    text=top_skills["total_jobs"],
                    textposition="middle right",
                    showlegend=False,
                    hovertemplate=(
                        "%{y}: %{x} listings"
                        "<extra></extra>"
                    ),
                )
            )

            fig.update_layout(
                title="Top 10 Technical Skills",
                xaxis_title="Number of listings",
                yaxis_title=None,
            )

            fig.update_xaxes(
                range=[
                    0,
                    top_skills["total_jobs"].max() * 1.2,
                ]
            )

            fig.update_yaxes(
                automargin=True,
                showgrid=False,
                tickfont=dict(size=12),
            )

            st.plotly_chart(
                style_chart(fig, height=420),
                use_container_width=True,
                theme=None,
            )

        else:
            st.info("No skill data available.")

    # ----------------------------------
    # Data availability
    # ----------------------------------

    st.subheader("Data Availability")

    skill_coverage = (
        float(summary["jobs_with_skill_categories"])
        / total_jobs
    )

    left, right = st.columns(2)

    with left:

        st.write(
            f"Salary disclosure — {salary_pct:.1f}%"
        )

        st.progress(
            min(max(salary_pct / 100, 0.0), 1.0)
        )

    with right:

        st.write(
            f"Skill coverage — {skill_coverage:.1%}"
        )

        st.progress(
            min(max(skill_coverage, 0.0), 1.0)
        )

    st.divider()

    st.caption(
        "Source: Himalayas API | PostgreSQL analytical views. "
        "Statistics represent collected listings, not the "
        "entire employment market. Location eligibility "
        "and skill detection are rule-based estimates. "
        "Dates without collected listings do not necessarily "
        "indicate an absence of job postings."
    )