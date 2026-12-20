import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.database import (
    get_salary_statistics,
    get_job_explorer,
)

from dashboard.components.charts import (
    PALETTE,
    style_chart,
)


def render():

    st.header("Salary Analytics")

    st.caption(
        "Annual salary distributions, compensation "
        "patterns and salary transparency."
    )

    jobs = get_job_explorer()
    statistics = get_salary_statistics()

    if jobs.empty:
        st.warning("No job data available.")
        return

    jobs = jobs.copy()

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

    jobs["employment_type"] = (
        jobs["employment_type"]
        .fillna("Not specified")
    )

    salary_jobs = jobs[
        jobs["annual_avg_salary"].notna()
        & jobs["currency"].notna()
        & (jobs["annual_avg_salary"] > 0)
    ].copy()

    if salary_jobs.empty:
        st.warning("No usable salary records available.")
        return

    # ----------------------------------
    # Currency and location filters
    # ----------------------------------

    currency_counts = (
        salary_jobs["currency"]
        .value_counts()
    )

    currencies = currency_counts.index.tolist()

    left, right = st.columns(2)

    with left:

        currency = st.selectbox(
            "Salary currency",
            currencies,
            format_func=lambda value: (
                f"{value} "
                f"({currency_counts[value]} listings)"
            ),
        )

    with right:

        location = st.selectbox(
            "Location eligibility",
            [
                "All listings",
                "India eligible",
                "Worldwide",
            ],
        )

    filtered = salary_jobs[
        salary_jobs["currency"] == currency
    ].copy()

    if location == "India eligible":

        filtered = filtered[
            filtered["india_eligible"] == True
        ]

    elif location == "Worldwide":

        filtered = filtered[
            filtered["is_worldwide"] == True
        ]

    st.caption(
        f"Selected currency: {currency}. "
        "All amounts are annualized. "
        "No exchange-rate conversion is applied."
    )

    if filtered.empty:
        st.info(
            "No salary records match the selected filters."
        )
        return

    values = filtered["annual_avg_salary"]

    sample_size = len(filtered)
    mean_salary = values.mean()
    median_salary = values.median()
    p25 = values.quantile(0.25)
    p75 = values.quantile(0.75)

    def format_salary(value):
        return f"{currency} {value:,.0f}"

    # ----------------------------------
    # KPI metrics
    # ----------------------------------

    columns = st.columns(5)

    columns[0].metric(
        "Salary Records",
        f"{sample_size:,}",
        border=True,
    )

    columns[1].metric(
        "Mean Salary",
        format_salary(mean_salary),
        border=True,
    )

    columns[2].metric(
        "Median Salary",
        format_salary(median_salary),
        border=True,
    )

    columns[3].metric(
        "25th Percentile",
        format_salary(p25),
        border=True,
    )

    columns[4].metric(
        "75th Percentile",
        format_salary(p75),
        border=True,
    )

    if sample_size < 10:

        st.warning(
            "Small sample size. Salary statistics "
            "should be interpreted cautiously."
        )

    st.divider()

    # ----------------------------------
    # Salary distribution
    # ----------------------------------

    st.subheader("Salary Distribution")

    bins = st.slider(
            "Histogram bins",
            min_value=5,
            max_value=30,
            value=15,
    )

    left, right = st.columns([3, 2])

    with left:

        fig = px.histogram(
            filtered,
            x="annual_avg_salary",
            nbins=bins,
            labels={
                "annual_avg_salary": (
                    f"Annual salary ({currency})"
                ),
            },
            color_discrete_sequence=[PALETTE[0]],
        )

        fig.update_traces(
            marker_line_color="#FFFFFF",
            marker_line_width=1,
        )

        fig.add_vline(
            x=median_salary,
            line_dash="dash",
            line_color="#539D91",
            line_width=2,
            annotation_text="Median",
            annotation_position="top left",
        )

        fig.add_vline(
            x=mean_salary,
            line_dash="dot",
            line_color="#D68E8E",
            line_width=2,
            annotation_text="Mean",
            annotation_position="top right",
        )

        fig.update_layout(
            title="Annual Salary Distribution",
            yaxis_title="Job listings",
            bargap=0.04,
        )

        fig.update_xaxes(tickformat=",.0f")

        st.plotly_chart(
            style_chart(fig, height=420),
            use_container_width=True,
            theme=None,
        )

    # ----------------------------------
    # Salary percentile box plot
    # ----------------------------------

    with right:

        fig = go.Figure(
            go.Box(
                y=values,
                name=currency,
                boxpoints="outliers",
                marker_color=PALETTE[2],
                fillcolor="rgba(130,181,165,0.35)",
                line=dict(color="#539D91"),
                boxmean=True,
            )
        )

        fig.update_layout(
            title="Salary Quartiles and Outliers",
            yaxis_title=f"Annual salary ({currency})",
            showlegend=False,
        )

        fig.update_yaxes(tickformat=",.0f")

        st.plotly_chart(
            style_chart(fig, height=420),
            use_container_width=True,
            theme=None,
        )

    st.caption(
        "Salary values use the annualized salary "
        "midpoint where a salary range is available. "
        "Box plot outliers are retained rather than "
        "automatically treated as invalid records."
    )

    # ----------------------------------
    # Salary by employment type
    # ----------------------------------

    st.divider()
    st.subheader("Compensation by Employment Type")

    employment_counts = (
        filtered["employment_type"]
        .value_counts()
    )

    valid_types = employment_counts[
        employment_counts >= 3
    ].index

    employment_salary = filtered[
        filtered["employment_type"].isin(valid_types)
    ]

    if not employment_salary.empty:

        fig = px.box(
            employment_salary,
            x="employment_type",
            y="annual_avg_salary",
            color="employment_type",
            points="all",
            hover_data=["title", "company_name"],
            color_discrete_sequence=PALETTE,
            labels={
                "employment_type": "Employment type",
                "annual_avg_salary": (
                    f"Annual salary ({currency})"
                ),
                "title": "Job title",
                "company_name": "Company",
            },
        )

        fig.update_layout(
            title="Salary Distribution by Employment Type",
            showlegend=False,
        )

        fig.update_yaxes(tickformat=",.0f")

        st.plotly_chart(
            style_chart(fig, height=470),
            use_container_width=True,
            theme=None,
        )

        st.caption(
            "Only employment categories with at least "
            "three salary records are displayed."
        )

    else:

        st.info(
            "Insufficient salary records for "
            "employment-type comparisons."
        )

    # ----------------------------------
    # Salary versus detected skills
    # ----------------------------------

    st.divider()
    st.subheader("Salary and Technical Skill Requirements")

    scatter_data = filtered.dropna(
        subset=["skill_count"]
    ).copy()

    if not scatter_data.empty:

        fig = px.scatter(
            scatter_data,
            x="skill_count",
            y="annual_avg_salary",
            color="employment_type",
            hover_name="title",
            hover_data={
                "company_name": True,
                "skill_count": True,
                "annual_avg_salary": ":,.0f",
            },
            color_discrete_sequence=PALETTE,
            labels={
                "skill_count": "Detected technical skills",
                "annual_avg_salary": (
                    f"Annual salary ({currency})"
                ),
                "employment_type": "Employment type",
                "company_name": "Company",
            },
        )

        fig.update_traces(
            marker=dict(
                size=10,
                opacity=0.75,
                line=dict(
                    color="#FFFFFF",
                    width=1,
                ),
            )
        )

        fig.update_layout(
            title="Annual Salary vs Detected Skill Count",
            legend_title_text="",
        )

        fig.update_xaxes(
            dtick=1,
            rangemode="tozero",
        )

        fig.update_yaxes(tickformat=",.0f")

        st.plotly_chart(
            style_chart(fig, height=480),
            use_container_width=True,
            theme=None,
        )

        if (
            len(scatter_data) >= 3
            and scatter_data["skill_count"].nunique() > 1
            and scatter_data["annual_avg_salary"].nunique() > 1
        ):

            correlation = scatter_data[
                "skill_count"
            ].corr(
                scatter_data["annual_avg_salary"]
            )

            st.metric(
                "Pearson Correlation",
                f"{correlation:.3f}",
            )

        st.caption(
            "Skill counts are based on rule-based "
            "extraction. Zero detected skills does not "
            "necessarily mean a job requires no skills. "
            "Correlation does not establish causation."
        )

    else:

        st.info("No skill-count data available.")

    # ----------------------------------
    # Salary transparency
    # ----------------------------------

    st.divider()
    st.subheader("Salary Transparency")

    st.caption(
        "Salary disclosure across the full collected "
        "dataset, independent of the filters above."
    )

    transparency = jobs.copy()

    transparency["salary_status"] = (
        transparency["salary_disclosed"]
        .fillna(False)
        .map({
            True: "Disclosed",
            False: "Not disclosed",
        })
    )

    disclosure = (
        transparency.groupby(
            [
                "employment_type",
                "salary_status",
            ]
        )
        .size()
        .reset_index(name="job_count")
    )

    disclosure["percentage"] = (
        disclosure["job_count"]
        / disclosure.groupby(
            "employment_type"
        )["job_count"].transform("sum")
        * 100
    )

    fig = px.bar(
        disclosure,
        x="percentage",
        y="employment_type",
        color="salary_status",
        orientation="h",
        text_auto=".1f",
        hover_data={
            "job_count": True,
            "percentage": ":.1f",
        },
        color_discrete_map={
            "Disclosed": PALETTE[2],
            "Not disclosed": "#D8D9DF",
        },
        labels={
            "percentage": "Share of listings (%)",
            "employment_type": "Employment type",
            "salary_status": "Salary availability",
            "job_count": "Job listings",
        },
    )

    fig.update_layout(
        title="Salary Disclosure by Employment Type",
        barmode="stack",
        legend_title_text="",
    )

    fig.update_xaxes(
        range=[0, 100],
        ticksuffix="%",
    )

    fig.update_yaxes(showgrid=False)

    st.plotly_chart(
        style_chart(fig, height=400),
        use_container_width=True,
        theme=None,
    )

    # ----------------------------------
    # SQL salary statistics
    # ----------------------------------

    st.divider()
    st.subheader("Salary Statistics by Currency")

    st.caption(
        "Precomputed PostgreSQL statistics for "
        "each currency across the full dataset."
    )

    if not statistics.empty:

        statistics = statistics.copy()

        salary_columns = [
            "minimum_salary",
            "mean_salary",
            "p25_salary",
            "median_salary",
            "p75_salary",
            "maximum_salary",
        ]

        for column in salary_columns:

            statistics[column] = pd.to_numeric(
                statistics[column],
                errors="coerce",
            ).round(0)

        st.dataframe(
            statistics,
            hide_index=True,
            use_container_width=True,
            column_config={
                "currency": "Currency",
                "sample_size": "Records",
                "minimum_salary": "Minimum",
                "mean_salary": "Mean",
                "p25_salary": "25th Percentile",
                "median_salary": "Median",
                "p75_salary": "75th Percentile",
                "maximum_salary": "Maximum",
            },
        )

    st.divider()

    st.caption(
        "Source: Himalayas API and PostgreSQL analytical "
        "views. Salary figures are annualized estimates "
        "from disclosed compensation data. Results are "
        "subject to sample size, disclosure bias and "
        "differences in job roles and seniority."
    )