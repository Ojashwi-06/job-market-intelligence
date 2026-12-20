import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.database import (
    get_skill_demand,
    get_skill_combinations,
    get_data_engineering_skills,
    get_job_explorer,
)

from dashboard.components.charts import (
    PALETTE,
    style_chart,
)


def render():

    st.header("Skill Demand")

    st.caption(
        "Technical skill requirements, regional demand "
        "and frequently occurring skill combinations."
    )

    skills = get_skill_demand()
    combinations = get_skill_combinations()
    de_skills = get_data_engineering_skills()
    jobs = get_job_explorer()

    if skills.empty:
        st.warning("No skill data available.")
        return

    # Convert PostgreSQL numeric values
    # into chart-compatible numeric types.

    numeric_columns = [
        "total_jobs",
        "india_jobs",
        "market_percentage",
        "india_percentage",
    ]

    skills[numeric_columns] = skills[
        numeric_columns
    ].apply(pd.to_numeric)

    # ----------------------------------
    # KPI metrics
    # ----------------------------------

    top_skill = skills.sort_values(
        "total_jobs",
        ascending=False,
    ).iloc[0]

    columns = st.columns(4)

    columns[0].metric(
        "Unique Skills",
        len(skills),
        border=True,
    )

    columns[1].metric(
        "Most Demanded Skill",
        top_skill["skill_name"],
        border=True,
    )

    columns[2].metric(
        "Skill Combinations",
        len(combinations),
        border=True,
    )

    columns[3].metric(
        "Data Engineering Skills",
        len(de_skills),
        border=True,
    )

    st.divider()

    # ----------------------------------
    # Interactive skill ranking
    # ----------------------------------

    st.subheader("Technical Skill Rankings")

    left, right = st.columns(2)

    with left:
        top_n = st.slider(
            "Number of skills",
            min_value=5,
            max_value=30,
            value=15,
            step=5,
        )

    with right:
        ranking = st.selectbox(
            "Rank skills by",
            [
                "Overall demand",
                "India-eligible demand",
            ],
        )

    rank_column = (
        "total_jobs"
        if ranking == "Overall demand"
        else "india_jobs"
    )

    top_skills = (
        skills.sort_values(
            rank_column,
            ascending=False,
        )
        .head(top_n)
        .sort_values(rank_column)
    )

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=top_skills["total_jobs"],
            y=top_skills["skill_name"],
            name="All listings",
            orientation="h",
            marker_color=PALETTE[0],
            hovertemplate=(
                "%{y}: %{x} listings"
                "<extra></extra>"
            ),
        )
    )

    fig.add_trace(
        go.Bar(
            x=top_skills["india_jobs"],
            y=top_skills["skill_name"],
            name="India eligible",
            orientation="h",
            marker_color=PALETTE[1],
            hovertemplate=(
                "%{y}: %{x} listings"
                "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title="Overall vs India-Eligible Skill Demand",
        barmode="group",
        xaxis_title="Number of listings",
        yaxis_title=None,
    )

    fig.update_yaxes(showgrid=False)

    st.plotly_chart(
        style_chart(
            fig,
            height=max(450, top_n * 28),
        ),
        use_container_width=True,
        theme=None,
    )

    st.caption(
        "India-eligible listings are a subset of all "
        "collected listings, not a separate market."
    )

    # ----------------------------------
    # Skill opportunity analysis
    # ----------------------------------

    st.subheader("Regional Skill Demand")

    total_jobs = len(jobs)

    india_total = int(
        jobs["india_eligible"].fillna(False).sum()
    )

    if india_total > 0 and total_jobs > 0:

        opportunity = skills.copy()

        opportunity["overall_share"] = (
            opportunity["total_jobs"]
            / total_jobs
            * 100
        )

        opportunity["india_share"] = (
            opportunity["india_jobs"]
            / india_total
            * 100
        )

        min_mentions = st.slider(
            "Minimum overall skill mentions",
            min_value=1,
            max_value=15,
            value=5,
        )

        opportunity = opportunity[
            opportunity["total_jobs"] >= min_mentions
        ].copy()

        if not opportunity.empty:
            opportunity["demand_gap"] = (
                opportunity["india_share"] - opportunity["overall_share"]
            )
            opportunity["demand_category"] = np.select(
                [
                    opportunity["demand_gap"] > 2,
                    opportunity["demand_gap"] < -2,
                ],
                ["Higher India demand", "Lower India demand"],
                default="Similar demand",
            )

            labelled_skills = opportunity.nlargest(8, "total_jobs")["skill_name"]
            opportunity["display_label"] = opportunity["skill_name"].where(
                opportunity["skill_name"].isin(labelled_skills), ""
            )

            fig = px.scatter(
                opportunity,
                x="overall_share",
                y="india_share",
                size="total_jobs",
                color="demand_category",
                text="display_label",
                hover_name="skill_name",
                hover_data={
                    "total_jobs": True,
                    "india_jobs": True,
                    "overall_share": ":.1f",
                    "india_share": ":.1f",
                    "demand_gap": ":.1f",
                    "display_label": False,
                    "demand_category": False,
                },
                labels={
                    "overall_share": "Overall demand (%)",
                    "india_share": "India-eligible demand (%)",
                    "total_jobs": "Total mentions",
                    "india_jobs": "India mentions",
                    "demand_gap": "Difference (pp)",
                    "demand_category": "Demand category",
                },
                color_discrete_map={
                    "Higher India demand": PALETTE[2],
                    "Similar demand": PALETTE[0],
                    "Lower India demand": PALETTE[1],
                },
                category_orders={
                    "demand_category": [
                        "Higher India demand",
                        "Similar demand",
                        "Lower India demand",
                    ]
                },
                size_max=23,
            )
            fig.update_traces(
                textposition="top center",
                textfont=dict(size=11),
                marker=dict(opacity=0.85, line=dict(width=1, color="#FFFFFF")),
                cliponaxis=False,
            )

            x_max = max(1.0, opportunity["overall_share"].max() * 1.25)
            y_max = max(1.0, opportunity["india_share"].max() * 1.20)
            diagonal_end = min(x_max, y_max)
            fig.add_shape(
                type="line",
                x0=0, y0=0,
                x1=diagonal_end, y1=diagonal_end,
                line=dict(color="#A8A9B4", dash="dash", width=1.5),
                layer="below",
            )
            fig.update_xaxes(range=[-0.5, x_max], ticksuffix="%")
            fig.update_yaxes(range=[-1, y_max], ticksuffix="%")
            fig.update_layout(
                title="Relative Skill Demand by Region",
                legend_title_text="",
            )
            fig = style_chart(fig, height=520)
            fig.update_layout(
                margin=dict(l=75, r=40, t=100, b=70),
                legend=dict(
                    orientation="h", yanchor="bottom", y=1.02,
                    xanchor="center", x=0.5,
                ),
            )
            st.plotly_chart(fig, use_container_width=True, theme=None)
            st.caption(
                "Bubble size represents total skill mentions. "
                "Colours indicate whether India-eligible demand is higher, "
                "lower or within two percentage points of overall demand. "
                "Results are descriptive and based on the collected sample."
            )
        else:
            st.info("No skills match the selected threshold.")
    else:
        st.info("Insufficient regional data.")

    # ----------------------------------
    # Skill co-occurrence heatmap
    # ----------------------------------

    st.divider()
    st.subheader("Skill Co-occurrence Analysis")

    matrix_size = st.slider(
        "Skills included in heatmap",
        min_value=5,
        max_value=15,
        value=10,
    )

    selected = (
        skills.sort_values(
            "total_jobs",
            ascending=False,
        )
        .head(matrix_size)["skill_name"]
        .tolist()
    )

    matrix = pd.DataFrame(
        np.nan,
        index=selected,
        columns=selected,
    )

    for _, row in combinations.iterrows():

        skill_1 = row["skill_1"]
        skill_2 = row["skill_2"]

        if skill_1 in selected and skill_2 in selected:

            count = int(row["jobs_together"])

            matrix.loc[skill_1, skill_2] = count
            matrix.loc[skill_2, skill_1] = count

    for skill in selected:

        count = skills.loc[
            skills["skill_name"] == skill,
            "total_jobs",
        ].iloc[0]

        matrix.loc[skill, skill] = count

    fig = go.Figure(
        go.Heatmap(
            z=matrix.values,
            x=matrix.columns.tolist(),
            y=matrix.index.tolist(),
            colorscale=[
                [0.0, "#F1F5F9"],
                [0.3, "#C5D9E9"],
                [0.6, "#8EB4D1"],
                [1.0, "#527DAA"],
            ],
            texttemplate="%{z:.0f}",
            xgap=2,
            ygap=2,
            hoverongaps=False,
            colorbar=dict(
                title="Listings",
            ),
            hovertemplate=(
                "%{x} + %{y}<br>"
                "Listings: %{z:.0f}"
                "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title="Frequently Paired Technical Skills",
    )

    fig.update_xaxes(
        side="bottom",
        tickangle=-35,
        showgrid=False,
    )

    fig.update_yaxes(
        autorange="reversed",
        showgrid=False,
    )

    st.plotly_chart(
        style_chart(
            fig,
            height=max(480, matrix_size * 40),
        ),
        use_container_width=True,
        theme=None,
    )

    st.caption(
        "Diagonal cells represent individual skill counts. "
        "Other cells represent listings mentioning both skills. "
        "Blank cells indicate pairs occurring fewer than twice "
        "because the materialized view excludes those pairs."
    )

    # ----------------------------------
    # Top skill combinations
    # ----------------------------------

    st.subheader("Most Frequent Skill Combinations")

    if not combinations.empty:

        pairs = combinations[
            [
                "skill_1",
                "skill_2",
                "jobs_together",
            ]
        ].head(15)

        st.dataframe(
            pairs,
            hide_index=True,
            use_container_width=True,
            column_config={
                "skill_1": "First Skill",
                "skill_2": "Second Skill",
                "jobs_together": st.column_config.ProgressColumn(
                    "Listings Together",
                    min_value=0,
                    max_value=int(
                        pairs["jobs_together"].max()
                    ),
                    format="%d",
                ),
            },
        )

    else:
        st.info("No frequent skill combinations found.")

    # ----------------------------------
    # Data engineering skill demand
    # ----------------------------------

    st.divider()
    st.subheader("Data Engineering Skill Demand")

    st.caption(
        "Skills extracted from listings with "
        "data engineering-related job titles."
    )

    if not de_skills.empty:

        de_skills["job_count"] = pd.to_numeric(
            de_skills["job_count"]
        )

        de_skills["demand_percentage"] = pd.to_numeric(
            de_skills["demand_percentage"]
        )

        de_top = (
            de_skills.sort_values(
                "job_count",
                ascending=False,
            )
            .head(15)
            .sort_values("job_count")
        )

        fig = go.Figure()

        for _, row in de_top.iterrows():

            fig.add_trace(
                go.Scatter(
                    x=[0, row["job_count"]],
                    y=[
                        row["skill_name"],
                        row["skill_name"],
                    ],
                    mode="lines",
                    line=dict(
                        color="#D7E5DF",
                        width=3,
                    ),
                    showlegend=False,
                    hoverinfo="skip",
                )
            )

        fig.add_trace(
            go.Scatter(
                x=de_top["job_count"],
                y=de_top["skill_name"],
                mode="markers+text",
                marker=dict(
                    color=PALETTE[2],
                    size=13,
                ),
                text=de_top["job_count"],
                textposition="middle right",
                customdata=de_top["demand_percentage"],
                hovertemplate=(
                    "%{y}<br>"
                    "Listings: %{x}<br>"
                    "Role-specific demand: "
                    "%{customdata:.1f}%"
                    "<extra></extra>"
                ),
                showlegend=False,
            )
        )

        fig.update_layout(
            title="Top Data Engineering Skills",
            xaxis_title="Number of listings",
            yaxis_title=None,
        )

        fig.update_xaxes(
            range=[
                0,
                de_top["job_count"].max() * 1.25,
            ]
        )

        fig.update_yaxes(showgrid=False)

        st.plotly_chart(
            style_chart(fig, height=500),
            use_container_width=True,
            theme=None,
        )

    else:
        st.info(
            "No data engineering-specific skill data available."
        )

    st.divider()

    st.caption(
        "Source: PostgreSQL analytical and materialized views. "
        "Skill detection is rule-based. Results describe "
        "the collected sample rather than the entire job market."
    )